"""Terminal graders used identically on fresh samples, bases, and continuations."""
from functools import lru_cache
import hashlib
from importlib.metadata import version
from pathlib import Path

from countdown_grade import grade as countdown_grade


def last_box(text):
    start = text.rfind(r"\boxed{")
    if start < 0:
        return None
    body = start + len(r"\boxed{")
    depth = 1
    for i in range(body, len(text)):
        if text[i] == "{" and text[i-1] != "\\":
            depth += 1
        elif text[i] == "}" and text[i-1] != "\\":
            depth -= 1
            if not depth:
                return text[body:i].strip() or None
    return None


@lru_cache(maxsize=8192)
def as_latex(s):
    from math_verify import LatexExtractionConfig, parse
    return parse("$" + s.strip().strip("$") + "$", extraction_config=[LatexExtractionConfig()],
                 fallback_mode="no_fallback")


@lru_cache(maxsize=8192)
def equivalent(gold, answer):
    from math_verify import verify
    if gold.strip() == answer.strip():
        return True
    reference, prediction = as_latex(gold), as_latex(answer)
    return bool(reference and prediction and verify(reference, prediction))


def math_grade(text, gold, thinking=False, truncated=False):
    if thinking:
        if truncated or "</think>" not in text:
            return False, False, None
        text = text.rsplit("</think>", 1)[1]
    answer = last_box(text)
    if answer is None:
        return False, False, None
    return True, equivalent(gold, answer), answer


@lru_cache(maxsize=1)
def grader_hash():
    assert version("math-verify") == "0.9.0"
    h = hashlib.sha256()
    here = Path(__file__).parent
    for p in (Path(__file__), here / "countdown_grade.py"):
        h.update(p.read_bytes())
    for package in ("math-verify", "latex2sympy2-extended", "sympy", "antlr4-python3-runtime"):
        h.update(f"{package}={version(package)}\n".encode())
    return h.hexdigest()
