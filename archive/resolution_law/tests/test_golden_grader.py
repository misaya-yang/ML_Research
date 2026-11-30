"""Offline gold fixtures for answer extraction, mathematical equivalence and strict Countdown."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from grading import countdown_grade, grader_hash, math_grade


MATH = [
    ("", "1", False), ("answer 1", "1", False), (r"\boxed{}", "1", False),
    (r"\boxed{1", "1", False), (r"\boxed{ 1 }", "1", True),
    (r"\boxed{2} then \boxed{3}", "3", True), (r"\boxed{3} then \boxed{2}", "3", False),
    (r"\boxed{1} final \boxed{", "1", False), (r"\boxed{\frac{1}{2}}", "0.5", True),
    (r"\boxed{0.25}", r"\frac{1}{4}", True), (r"\boxed{2+3}", "5", True),
    (r"\boxed{\sqrt{9}}", "3", True), (r"\boxed{2^{3}}", "8", True),
    (r"\boxed{-1}", "1", False), (r"\boxed{3.14}", r"\pi", False),
    (r"\boxed{\frac{2}{3}}", r"\frac{3}{2}", False),
    (r"\boxed{12}", "12", True), (r"\boxed{x+x}", "2x", True),
    (r"\boxed{4} extra words", "4", True), (r"\boxed{\sqrt{2}}", r"\sqrt{2}", True),
    (r"\boxed{0}", "1", False), (r"\boxed{1.50}", r"\frac{3}{2}", True),
    (r"\boxed{\{1,2\}}", r"\{1,2\}", True),
]
THINK = [
    (r"<think>\boxed{8}</think> done \boxed{9}", "9", False, True),
    (r"<think>\boxed{8}</think> done \boxed{9}", "8", False, False),
    (r"<think>\boxed{8}", "8", True, False), (r"<think>\boxed{8}", "8", False, False),
    (r"<think></think>\boxed{8}", "8", True, False),
    (r"<think>\boxed{8}</think> 8", "8", False, False),
    (r"reasoning</think>\boxed{\frac{1}{2}}", "0.5", False, True),
]
COUNTDOWN = [
    ("43+57-11", [57,43,11], 89, True), ("19*8-11 = 141", [19,8,11], 141, True),
    ("43+46", [57,43,11], 89, False), ("(43+57)/(11-11)", [57,43,11], 89, False),
    ("(8+4)/3", [4,8,3], 4, True), ("3+3+2", [3,2,4], 8, False),
    ("2**3", [2,3], 8, False), ("2+3=7", [2,3], 5, False),
    ("answer: 2+3", [2,3], 5, False), ("3*(7-2)", [2,3,7], 15, True),
]


def observations():
    for idx, (text, gold, expected) in enumerate(MATH):
        yield dict(fixture=f"math/{idx}", observed=math_grade(text, gold)[1], expected=expected)
    for idx, (text, gold, truncated, expected) in enumerate(THINK):
        yield dict(fixture=f"think/{idx}", observed=math_grade(text, gold, True, truncated)[1], expected=expected)
    for idx, (text, numbers, target, expected) in enumerate(COUNTDOWN):
        yield dict(fixture=f"countdown/{idx}", observed=countdown_grade(text, numbers, target)[1], expected=expected)


def test_golden_grader():
    assert grader_hash()
    for r in observations():
        assert r["observed"] == r["expected"], r


if __name__ == "__main__":
    import os
    rows = list(observations())
    digest = grader_hash()
    if os.environ.get("RL_RUN_DIR"):
        p = Path(os.environ["RL_RUN_DIR"]) / "rows.jsonl"
        p.write_text("".join(json.dumps(dict(r, grader_hash=digest)) + "\n" for r in rows))
    bad = [r["fixture"] for r in rows if r["observed"] != r["expected"]]
    print(json.dumps(dict(fixtures=len(rows), failed=bad, grader_hash=digest)))
    sys.exit(bool(bad))
