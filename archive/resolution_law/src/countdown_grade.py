"""Exact grader copied from experiments/prefix_sampling/e1p/countdown_control.py; source SHA-256 6a4c5e0b3e4a9bfd6635e8e57649467355c3a9bbad6cd4a214676f1ca02be1f6."""
import ast
from collections import Counter
from fractions import Fraction
import re


def grade(s,numbers,target):
    line=s.strip().splitlines()[0].strip().strip('`$`.') if s.strip() else ''
    m=re.fullmatch(r'([0-9+*/() \-]+)(?:\s*=\s*([+-]?\d+))?',line)
    if not m:return False,False,line
    used=Counter()
    def evaluate(t):
        if isinstance(t,ast.Constant) and type(t.value)==int:
            used[t.value]+=1;return Fraction(t.value)
        if isinstance(t,ast.BinOp) and type(t.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div):
            a,b=evaluate(t.left),evaluate(t.right)
            if isinstance(t.op,ast.Add):return a+b
            if isinstance(t.op,ast.Sub):return a-b
            if isinstance(t.op,ast.Mult):return a*b
            return a/b
        raise ValueError("not arithmetic")
    try:val=evaluate(ast.parse(m[1].strip(),mode="eval").body)
    except (SyntaxError,ValueError,ZeroDivisionError,RecursionError):return False,False,line
    return True,used==Counter(numbers) and val==target and (m[2] is None or int(m[2])==target),line
