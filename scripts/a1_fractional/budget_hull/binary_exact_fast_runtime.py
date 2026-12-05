"""Sample-only runtime for the certified binary fast branch.

A return from this branch is a subprobability sample, not a conditionally
exact one. An abstention needs the separate exact residual factory for an
eventually exact implementation. Do not rerun this branch on abstention.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom

TABLE = Path(__file__).with_name("ORAL_BINARY_W4_WIDTH6_TABLE.json")
TABLE_SHA256 = "897e05634cb99d98dda6a0edf97d03255382c65ead77114850b9c83c01003154"

class BinaryFast:
    def __init__(self, table=TABLE):
        raw = Path(table).read_bytes()
        if sha256(raw).hexdigest() != TABLE_SHA256:
            raise ValueError("unverified WIDTH6 fast table")
        spec = json.loads(raw)
        self.n, self.m, self.den = spec["n"], spec["M"], spec["H"]
        if (self.n, self.m, spec["alpha"], self.den) != (294,128,"3/2",1 << 40):
            raise ValueError("unexpected certificate schema")
        self.rows = defaultdict(list)
        for c,b,w in spec["fast_rows"]:
            self.rows[c].append((b,w))

    def run(self, sample_bit, rng=None):
        """Consume exactly n IID binary responses, return order or None."""
        rng = rng if rng is not None else SystemRandom()
        ones = 0
        for _ in range(self.n):
            x = sample_bit()
            if x not in (0,1):
                raise ValueError("nonbinary response violates the oracle contract")
            ones += x
        u = rng.randrange(self.den)
        for b,w in self.rows.get(ones,()):
            if u < w:
                seq = [1]*b + [0]*(self.m-b)
                rng.shuffle(seq)
                return tuple(seq)
            u -= w
        return None


def smoke():
    f = BinaryFast()
    class Rng:
        def __init__(self,k):
            self.k=k
        def randrange(self,n):
            assert 0<=self.k<n
            return self.k
        def shuffle(self,xs):
            xs.reverse()
    cases=0
    for c in range(f.n+1):
        boundaries=0
        for b,w in f.rows.get(c,()):
            bits=iter([1]*c+[0]*(f.n-c))
            y=f.run(lambda:next(bits),Rng(boundaries+w-1))
            assert len(y)==f.m and sum(y)==b and next(bits,None) is None
            boundaries+=w
            cases+=1
        if boundaries<f.den:
            bits=iter([1]*c+[0]*(f.n-c))
            assert f.run(lambda:next(bits),Rng(boundaries)) is None
            assert next(bits,None) is None
            cases+=1
    print(f"{cases} exact fast/abstention boundaries passed; every call used 294 raw rows")


if __name__=="__main__":
    smoke()
