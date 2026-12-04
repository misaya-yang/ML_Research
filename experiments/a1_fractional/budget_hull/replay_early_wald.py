"""Re-evaluate the early gate on the frozen, already-paid Qwen holdout spectra."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import random
from zipfile import ZipFile

import numpy as np

import calm_chunk_rollover  # locate canonical sampler dependencies
from fractional_power import sample_old
from early_stopped_wald import early_wald, full_wald, interleaved_image_wald, lazy_image_wald, prechecked_wald, stop_gate

ARMS = {"early_wald": early_wald, "full_wald": full_wald, "cftp_mendo": sample_old, "prechecked_wald": prechecked_wald, "lazy_image_wald": lazy_image_wald, "interleaved_image_wald": interleaved_image_wald}
CAPS = (64, 128, 256, 512, 4096)
ALPHA = "2.75"


class EndOfTape(Exception):
    pass


class Tape:
    def __init__(self, x):
        self.x, self.i = x, 0

    def draw_one(self):
        if self.i == len(self.x):
            raise EndOfTape
        value = self.x[self.i]
        self.i += 1
        return value


def prove_finite_check():
    from itertools import product
    checks = 0
    # At most s*(r-1)+1 draws are needed for each finite alphabet.
    for s, r in ((2, 2), (3, 2), (2, 3), (3, 3)):
        for stream in product(range(s), repeat=s * (r - 1) + 1):
            for x, rank in product(range(s), range(1, r + 1)):
                a, b = Tape(stream), Tape(stream)
                assert stop_gate(a, x, rank, r, True) == stop_gate(b, x, rank, r, False)
                assert a.i <= b.i
                checks += 1
    return checks


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, nargs="+", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reps", type=int, default=96)
    a = p.parse_args()
    checks = prove_finite_check()
    files = {}
    index = None
    tapes = []
    for pack in sorted(a.archive):
        with ZipFile(pack) as z:
            for n in z.namelist():
                leaf = Path(n).name
                if leaf == "full_sha256.json":
                    if index is not None:
                        raise ValueError("Duplicate frozen index")
                    index = json.loads(z.read(n))
                if leaf.endswith(".npz"):
                    if leaf in files:
                        raise ValueError("Duplicate input")
                    files[leaf] = (pack, n, hashlib.sha256(z.read(n)).hexdigest())
    if index is None:
        raise ValueError("Need the archived frozen index")
    # The upstream index is an array or an object with entries; compare all NPZ digests.
    entries = index if isinstance(index, list) else index["files"]
    assert len(entries) == len(files) == 288
    assert all(files[x["file"]][2] == x["sha256"] for x in entries)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    for i, (leaf, (pack, n, sha)) in enumerate(sorted(files.items())):
        with ZipFile(pack) as z, np.load(io.BytesIO(z.read(n)), allow_pickle=False) as inp:
            if str(inp["split"]) != "holdout":
                continue
            logp = inp["logp"].astype(float)
        probs = np.exp(logp - max(logp))
        probs /= probs.sum()
        data = np.random.default_rng(573198+i).choice(len(probs), size=(a.reps, CAPS[-1]), p=probs)
        result = dict(id=leaf)
        for j, (arm, fn) in enumerate(ARMS.items()):
            costs = []
            for rep, row in enumerate(data.tolist()):
                o= Tape(row)
                rng=random.Random(5039+i*9097+rep*101+(0 if j<2 else 84371))
                try:
                    fn(o, rng, ALPHA)
                    costs.append(o.i)
                except EndOfTape:
                    costs.append(CAPS[-1]+1)
            result[arm] = costs
        tapes.append(result)
    assert len(tapes)==256
    res = {arm:{} for arm in ARMS}
    paired = {}
    boot = np.random.default_rng(5928).integers(0,len(tapes),(4096,len(tapes)))
    def ci(x):
        return [float(np.mean(x)),*map(float,np.quantile(x[boot].mean(1),[.025,.975]))]
    for batch in (32,128):
        measured = {}
        for arm in ARMS:
            raw=np.asarray([x[arm] for x in tapes])
            rounded = ((raw+batch-1)//batch)*batch
            measured[arm] = rounded
            res[arm][str(batch)] = dict(restricted_paid=float(np.minimum(rounded,4096).mean()),
                delivery={str(k):float((rounded<=k).mean()) for k in CAPS if k%batch==0})
        for lhs,other in (("early_wald","full_wald"),("early_wald","cftp_mendo"),("prechecked_wald","full_wald"),("prechecked_wald","early_wald"),("lazy_image_wald","full_wald"),("lazy_image_wald","prechecked_wald"),("interleaved_image_wald","early_wald"),("interleaved_image_wald","prechecked_wald")):
            e=measured[lhs]; b=measured[other]
            paired[f"{batch}:{lhs}:{other}"]=dict(paid_delta_ci95=ci((np.minimum(e,4096)-np.minimum(b,4096)).mean(1)),
                delivery_delta_ci95={str(k):ci(((e<=k).astype(int)-(b<=k)).mean(1)) for k in CAPS if k%batch==0})
    obj=dict(n=len(tapes),reps=a.reps,alpha=ALPHA,scope="frozen Qwen static contexts, not CALM, not sequence or latency",
        finite_checks=checks,arms=res,paired=paired,raw=tapes)
    a.out.write_text(json.dumps(obj)+"\n")
    obj.pop("raw")
    print(json.dumps(obj))


if __name__=="__main__":
    main()
