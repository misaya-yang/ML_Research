"""Answer labels as in ICLR'27 App F.1: last \\boxed{} after light normalisation; string equality.

Normalisation (their F.1, as we read it): Unicode NFKC; drop whitespace, spacing commands and \\left/\\right;
integers, decimals and simple fractions become reduced fractions. Generations with no boxed answer, or cut off
at the token limit, share one label NONE.
"""
import re
import unicodedata
from fractions import Fraction

NONE = "<none>"
_SPACING = [r"\left", r"\right", r"\!", r"\,", r"\;", r"\:", r"\quad", r"\qquad", r"\ ", "~"]
_FRAC = re.compile(r"^(-?)\\[dt]?frac\{(-?\d+)\}\{(-?\d+)\}$")
_FRAC2 = re.compile(r"^(-?)\\[dt]?frac(\d)(\d)$")
_SLASH = re.compile(r"^(-?\d+)/(-?\d+)$")
_NUM = re.compile(r"^-?(\d+(\.\d*)?|\.\d+)$")


def last_boxed(text):
    """Content of the last \\boxed{...} or \\fbox{...} (brace matched), else None."""
    best = None
    for tag in (r"\boxed", r"\fbox"):
        i = text.rfind(tag)
        if i > (best[0] if best else -1):
            best = (i, tag)
    if not best:
        return None
    j = best[0] + len(best[1])
    while j < len(text) and text[j] == " ":
        j += 1
    if j >= len(text):
        return None
    if text[j] != "{":  # "\boxed 5" form
        m = re.match(r"[^\s$]+", text[j:])
        return m.group(0) if m else None
    depth, k = 0, j
    while k < len(text):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[j + 1:k]
        k += 1
    return None  # unbalanced (typically truncated)


def normalize(ans):
    s = unicodedata.normalize("NFKC", ans)
    for t in _SPACING:
        s = s.replace(t, "")
    s = re.sub(r"\s+", "", s)
    s = s.strip("$")
    if s.startswith(r"\text{") and s.endswith("}"):
        s = s[6:-1]
    try:
        m = _FRAC.match(s) or _FRAC2.match(s)
        if m:
            v = Fraction(int(m.group(2)), int(m.group(3)))
            return _fmt(-v if m.group(1) else v)
        m = _SLASH.match(s)
        if m:
            return _fmt(Fraction(int(m.group(1)), int(m.group(2))))
        if _NUM.match(s):
            return _fmt(Fraction(s))
    except (ValueError, ZeroDivisionError):
        pass
    return s


def _fmt(v):
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def label(text, finish_reason):
    if finish_reason == "length":
        return NONE
    b = last_boxed(text)
    if b is None or not b.strip():
        return NONE
    return normalize(b)


_LETTER = re.compile(r"^\(?([A-Da-d])\)?\.?$")


def label_mc(text, finish_reason):
    """Multiple choice (GPQA): the boxed content reduced to one letter A-D when it is one; any other boxed
    content keeps its normalised string (it is still an answer label), no box -> NONE."""
    lab = label(text, finish_reason)
    if lab == NONE:
        return NONE
    s = lab
    for pre in (r"\textbf{", r"\mathrm{", r"\text{"):
        if s.startswith(pre) and s.endswith("}"):
            s = s[len(pre):-1]
    m = _LETTER.match(s)
    return m.group(1).upper() if m else s


if __name__ == "__main__":
    tests = [(r"so \boxed{\dfrac{2}{4}}", "1/2"), (r"\boxed{ 0.50 }", "1/2"), (r"\boxed{\left( 3, 4 \right)}", "(3,4)"),
             (r"x \boxed{10} y \boxed{12}", "12"), (r"\boxed{\frac{\sqrt{3}}{2}}", r"\frac{\sqrt{3}}{2}"),
             ("no box", NONE), (r"\boxed{-\frac{3}{6}}", "-1/2"), (r"\boxed{\frac12}", "1/2"),
             (r"\boxed{\text{(C)}}", "(C)")]
    for t, want in tests:
        got = label(t, "stop")
        assert got == want, (t, got, want)
    assert label(r"\boxed{5}", "length") == NONE
    for t, want in [(r"\boxed{C}", "C"), (r"\boxed{\text{(b)}}", "B"), (r"\boxed{(D)}", "D"), (r"\boxed{\textbf{A}}", "A"),
                    (r"\boxed{42}", "42"), ("none", NONE)]:
        assert label_mc(t, "stop") == want, (t, label_mc(t, "stop"), want)
    print("answer_label self-test ok")
