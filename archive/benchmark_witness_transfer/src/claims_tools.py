"""Register and independently recheck evidence displayed in a report."""

from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, ROUND_HALF_EVEN, localcontext
from hashlib import sha256
import json
import math
from pathlib import Path

from study import REPO, write


_VALUE_KINDS = {int: "integer", Decimal: "decimal", str: "text", bool: "boolean", type(None): "null"}


def _repo_path(path):
    absolute = (REPO / Path(path)).resolve()
    try:
        relative = absolute.relative_to(REPO).as_posix()
    except ValueError as exc:
        raise ValueError(f"Path outside the repository: {path}") from exc
    return absolute, relative


def _stored_path(relative):
    absolute, canonical = _repo_path(relative)
    if relative != canonical:
        raise ValueError(f"Expected a canonical repository-relative path: {relative}")
    return absolute


def _unique_object(pairs):
    mapping = dict(pairs)
    if len(mapping) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return mapping


def _invalid_constant(token):
    raise ValueError(f"Nonfinite JSON value: {token}")


def _read_json(raw, *, exact_numbers=False):
    return json.loads(raw, parse_float=Decimal if exact_numbers else float,
                      parse_constant=_invalid_constant, object_pairs_hook=_unique_object)


def _read_source(path):
    raw = path.read_bytes()
    return sha256(raw).hexdigest(), _read_json(raw, exact_numbers=True)


def _at(value, keys):
    if not isinstance(keys, list):
        raise ValueError("Claim keys must be a list")
    for key in keys:
        if isinstance(key, str) and isinstance(value, dict):
            value = value[key]
        elif type(key) is int and isinstance(value, list):
            value = value[key]
        else:
            raise ValueError(f"Key {key!r} does not match its JSON container")
    return value


def _display(value, format_spec, multiplier):
    if not isinstance(format_spec, str):
        raise ValueError("A Python format specifier or 'raw' is required")
    if type(multiplier) not in (int, float) or (type(multiplier) is float and not math.isfinite(multiplier)):
        raise ValueError("The multiplier must be a finite number")

    def render(number):
        return str(number) if format_spec == "raw" else format(number, format_spec)

    if type(value) not in (int, Decimal):
        if multiplier != 1:
            raise ValueError("Only numeric claims can be scaled")
        if format_spec == "raw" and (value is None or isinstance(value, bool)):
            return json.dumps(value)
        return render(value)
    if type(value) is int and (type(multiplier) is int or multiplier == 1):
        return render(value if multiplier == 1 else value * multiplier)

    number, factor = Decimal(value), Decimal(str(multiplier))
    precision = len(number.as_tuple().digits) + len(factor.as_tuple().digits)
    context = Context(prec=precision, rounding=ROUND_HALF_EVEN, Emax=MAX_EMAX, Emin=MIN_EMIN)
    with localcontext(context):
        return render(number if multiplier == 1 else number * factor)


def _entry(source, digest, document, keys, format_spec, multiplier):
    value = _at(document, keys)
    kind = _VALUE_KINDS.get(type(value))
    if kind is None:
        raise ValueError("Claim evidence must be a JSON scalar")
    display = _display(value, format_spec, multiplier)
    if not display:
        raise ValueError("A claim must have a nonempty display string")
    # A typed decimal string stores every significant source digit in standard JSON.
    exact = str(value) if kind == "decimal" else value
    return dict(source=source, source_sha256=digest, keys=keys.copy(), value=exact,
                value_kind=kind, format_spec=format_spec, multiplier=multiplier, display=display)


def _check_display(report, ids, claims):
    if not isinstance(ids, list) or any(not isinstance(claim_id, str) for claim_id in ids):
        raise ValueError("Report bindings must list string claim IDs")
    for claim_id in ids:
        if claim_id not in claims:
            raise ValueError(f"Unknown or invalid bound claim {claim_id!r}")
        if claims[claim_id]["display"] not in report:
            raise ValueError(f"Display missing for bound claim {claim_id!r}")


def verify(path: Path) -> dict:
    """Check a saved claims JSON, its source JSONs and each report's own bindings."""
    errors = []
    result = dict(passed=False, checked_claims=0, checked_reports=0, errors=errors)
    invalid = (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError)
    try:
        registry, _ = _repo_path(path)
        records = _read_json(registry.read_bytes())
        if not isinstance(records, dict) or type(records.get("version")) is not int or records["version"] != 1:
            raise ValueError("Unsupported claim registry version")
        claims, reports = records["claims"], records["reports"]
        if not isinstance(claims, dict) or not isinstance(reports, dict):
            raise ValueError("Claim and report registries must be JSON objects")
    except invalid as exc:
        errors.append(f"Registry {path}: {exc}")
        return result

    sources, valid_claims = {}, {}
    for claim_id, recorded in claims.items():
        result["checked_claims"] += 1
        try:
            if not claim_id or not isinstance(recorded, dict):
                raise ValueError("Malformed claim entry")
            source = recorded["source"]
            if source not in sources:
                sources[source] = _read_source(_stored_path(source))
            digest, document = sources[source]
            fresh = _entry(source, digest, document, recorded["keys"],
                           recorded["format_spec"], recorded["multiplier"])
            for field in ("source_sha256", "value_kind", "value", "display"):
                if type(recorded[field]) is not type(fresh[field]) or recorded[field] != fresh[field]:
                    raise ValueError(f"Recomputed {field} differs")
            valid_claims[claim_id] = fresh
        except invalid as exc:
            errors.append(f"Claim {claim_id!r}: {exc}")

    for report, binding in reports.items():
        result["checked_reports"] += 1
        try:
            raw = _stored_path(report).read_bytes()
            if sha256(raw).hexdigest() != binding["sha256"]:
                raise ValueError("Report SHA-256 differs")
            _check_display(raw.decode("utf-8"), binding["ids"], valid_claims)
        except invalid as exc:
            errors.append(f"Report {report!r}: {exc}")
    result["passed"] = not errors
    return result


class ClaimBook:
    """Build a registry using absolute or repository-relative paths."""

    def __init__(self):
        self._claims = {}
        self._reports = {}

    def add(self, id: str, source: Path, keys: list[str | int],
            format_spec: str = "raw", multiplier=1) -> str:
        if not isinstance(id, str) or not id:
            raise ValueError("A claim ID must be a nonempty string")
        absolute, relative = _repo_path(source)
        digest, data = _read_source(absolute)
        entry = _entry(relative, digest, data, keys, format_spec, multiplier)
        if id in self._claims and self._claims[id] != entry:
            raise ValueError(f"Conflicting claim ID {id!r}")
        self._claims[id] = entry
        return entry["display"]

    def bind(self, report: Path, ids):
        """Bind only the given IDs to an already written UTF-8 report."""
        if isinstance(ids, str):
            raise ValueError("Pass an iterable of claim IDs, such as a list")
        absolute, relative = _repo_path(report)
        raw = absolute.read_bytes()
        ids = list(ids)
        _check_display(raw.decode("utf-8"), ids, self._claims)
        self._reports[relative] = dict(sha256=sha256(raw).hexdigest(), ids=ids)

    def save(self, path: Path):
        """Write the registry once, allowing an identical retry."""
        target, _ = _repo_path(path)
        write(target, dict(version=1, claims=self._claims, reports=self._reports), immutable=True)

    verify = staticmethod(verify)
