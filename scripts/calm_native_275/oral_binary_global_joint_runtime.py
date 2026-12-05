"""Pinned globally robust joint exact binary factory, including input payloads."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom

from binary_exact_fast_runtime import BinaryFast
from binary_residual_runtime import BinaryResidual, powered_bit, _bit
from binary_alt_independent_runtime import PaidRows64

TABLE = Path(__file__).with_name("oral_binary_global_joint_table.json")
PIN = "2ded71657d3c8569f7f303dde8b946ec81732401299a81b658bdef9bcc74b077"


class JointTable(BinaryFast):
    def __init__(self, path=TABLE, require_pin=True):
        raw = Path(path).read_bytes()
        self.sha = sha256(raw).hexdigest()
        if require_pin and self.sha != PIN:
            raise ValueError("unrecognized table: certify and pin before execution")
        d = json.loads(raw)
        self.n, self.m, self.den, self.ell = d["n"], d["m"], d["h"], d["ell"]
        if (self.n not in (294, 306, 320)
                or (self.m, self.den, self.ell) != (128, 1 << 40, 16)):
            raise ValueError("invalid table schema")
        self.rows = defaultdict(list)
        seen = set()
        for c,b,w in d["rows"]:
            if not (all(type(v) is int for v in (c,b,w))
                    and 0 <= c <= self.n and 0 <= b <= self.m and 0 < w <= self.den
                    and 2*c >= 3*b and 2*(self.n-c) >= 3*(self.m-b)
                    and (c,b) not in seen):
                raise ValueError("invalid row or sample-only occupancy constraint")
            seen.add((c,b))
            self.rows[c].append((b,w))
        if any(sum(w for _,w in row) > self.den for row in self.rows.values()):
            raise ValueError("row probability exceeds one")
        if self.rows[0] != [(0,self.den)] or self.rows[self.n] != [(self.m,self.den)]:
            raise ValueError("endpoint anchoring missing")


class GlobalJointExact(BinaryResidual):
    """Ordered exact powered word (or 128 distinct original marked payloads)."""
    def __init__(self, path=TABLE):
        fast = JointTable(path)
        super().__init__(ell=fast.ell, s=0, fast=fast)
        self.audited = True

    def run(self, sample_bit, rng=None, counters=None):
        if not self.audited:
            raise ValueError("uncertified joint table")
        rng = rng if rng is not None else SystemRandom()
        frames = []
        raw = total_ones = 0
        def draw():
            nonlocal raw,total_ones
            v = _bit(sample_bit)
            raw += 1
            total_ones += v
            return v
        while True:
            past_ones = total_ones
            word = self.fast.run(draw,rng)
            if word is not None:
                b = sum(word)
                break
            # Keep the conditional failed count. The next prefix is independent.
            frames.append(total_ones-past_ones)
        depth = len(frames)
        while frames:
            c = frames.pop()
            u = sum(powered_bit(draw,rng,0) for _ in range(self.ell))
            weights = self.weights(2*c+3*b+u)
            total = sum(weights)
            if total<=0 or min(weights)<0:
                raise AssertionError("impossible residual state")
            coin = rng.randrange(total)
            for b, w in enumerate(weights):
                if coin < w:
                    break
                coin -= w
        if depth:
            word = [1]*b+[0]*(self.fast.m-b)
            rng.shuffle(word)
            word = tuple(word)
        if counters is not None:
            counters.update(raw=raw, route="residual" if depth else "fast", repair_depth=depth)
        return word

    def run_paid(self, block64, label=None, rng=None, counters=None):
        supplier = PaidRows64(block64)
        counters = {} if counters is None else counters
        if label is None:
            value = self.run(supplier,rng,counters)
        else:
            value = self.run_marked(supplier,label,rng,counters)
        counters.update(physical_paid=supplier.physical)
        return value
