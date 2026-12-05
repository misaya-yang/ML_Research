#!/usr/bin/env python3
"""Run the unchanged CALM evidence scripts from their historical layout."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
QUALITY = Path("Claude_worksapce/A_STAR_Long/calm_quality")
SIGNED = (
    "NATIVE_EXACT_WALL_SHA256SUMS",
    "NATIVE_BINARY_ALPHA275_SHA256SUMS",
    "NATIVE_BINARY_ALPHA275_THREE_SHA256SUMS",
    "NATIVE_BINARY_ALPHA275_HYBRID_SHA256SUMS",
)
RUNNER = {
    "three": "native_binary_275_three_wall_trial.py",
    "hybrid": "native_binary_275_hybrid_wall_trial.py",
}
CHECK = """
from pathlib import Path
import sys
from native_binary_calm_provider import from_backend
from native_binary_275_three_wall_trial import engines
from native_binary_275_hybrid_wall_trial import prepare_factories
backend = from_backend()
assert Path(backend.__file__).resolve() == Path(sys.argv[1]).resolve()
assert not any(name in sys.modules for name in ('torch', 'transformers'))
engines()
prepare_factories()
print("Four manifests, staged CALM backend and both frozen runtime factories: OK")
"""


def verify(snapshot):
    for name in SIGNED:
        for row in (snapshot / "colab_pipeline" / name).read_text().splitlines():
            digest, rel = row.split(maxsplit=1)
            if sha256((snapshot / rel.lstrip("*")).read_bytes()).hexdigest() != digest:
                raise RuntimeError(f"{name}: unexpected bytes for {rel}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", *RUNNER))
    parser.add_argument("runner_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.mode == "check" and args.runner_args:
        parser.error("check takes no runner arguments")
    with TemporaryDirectory(prefix="calm-native-275-") as tmp:
        root = Path(tmp).resolve()
        snapshot = root / "experiments/a1_fractional/budget_hull"
        shutil.copytree(HERE, snapshot, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        verify(snapshot)
        quality = root / QUALITY
        quality.mkdir(parents=True)
        for name in ("backend.py", "protocol.py", "dataset.py"):
            shutil.copy2(HERE.parents[1] / QUALITY / name, quality / name)
        if args.mode == "check":
            command = [sys.executable, "-B", "-c", CHECK, str(quality / "backend.py")]
            return subprocess.call(command, cwd=snapshot)
        # Keep the caller's working directory so --out / --panel / --summary
        # arguments continue to point outside the temporary code snapshot.
        return subprocess.call(
            [sys.executable, "-B", str(snapshot / RUNNER[args.mode]), *args.runner_args]
        )


if __name__ == "__main__":
    sys.exit(main())
