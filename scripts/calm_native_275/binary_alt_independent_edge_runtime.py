"""Exact all-bias extension. One fixed sampler; no bias estimate or routing."""
import hashlib, json
from pathlib import Path
from binary_alt_independent_runtime import construct
from binary_residual_runtime import BinaryResidual

EDGE_SHA = "563d946ba82e68b02bb2ca010336e6d5e155a26499133171b0741bcdf3ac9c52"
TABLE = Path(__file__).with_name("binary_alt_independent_edge_table.json")


def edge_construct():
    fast,a,bcoef,_=construct()
    raw=TABLE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EDGE_SHA:raise ValueError("unverified edge table")
    orig_cols={b for row in fast.rows.values() for b,w in row}
    assert min(fast.rows)==96 and max(fast.rows)==198 and min(orig_cols)==31 and max(orig_cols)==97
    new=json.loads(raw);seen=set()
    for c,b,w in new:
        if (c,b) in seen or not (0<=c<96 and 0<=b<31 and 0<w<=fast.den):
            raise ValueError("edge rectangle violation")
        seen.add((c,b))
        if not (0<=2*c-3*b and 2*c-3*b+len(bcoef)<=len(a)):
            raise ValueError("unsupported edge entry")
        fast.rows[c].append((b,w))
        fast.rows[fast.n-c].append((fast.m-b,w))
    for row in fast.rows.values():
        if sum(w for b,w in row)>fast.den:raise ValueError("overbooked raw count")
    assert fast.rows[0]==[(0,fast.den)] and fast.rows[fast.n]==[(fast.m,fast.den)]
    return fast,a,bcoef


class EdgeCompletedExact(BinaryResidual):
    def __init__(self):
        fast,a,bcoef=edge_construct()
        super().__init__(ell=16,s=0,fast=fast)
        if self.a!=a or self.b!=bcoef:raise AssertionError("polynomial generator mismatch")
        self.audited=True  # digest plus exact coefficient audit for this frozen edge table
