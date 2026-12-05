#!/usr/bin/env python3
"""Continuous audited paid bounds for the 88→192→256 opaque exact factory."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from rational_275_three_checkpoint import ThreeCheckpointExact275,H,ELL,M,MIN,PIN
from rational_275_escort_32 import fourth_bounds
from binary_alt_independent_audit import bound_interval

OLD=Path(__file__).with_name("RATIONAL_275_PREFIX_PAID_BAND_RECEIPT.json")
OLD_PIN="41e35993223b9589123ae399b72249aa5d44785a4dc0d8250b47fe01957b09b1"


def audit():
    old=OLD.read_bytes()
    if sha256(old).hexdigest()!=OLD_PIN:
        raise ValueError("prior paired baseline bounds differ from certificate")
    x=ThreeCheckpointExact275()
    # Both stage structures lifted to final count. Flooring makes the
    # completion table a lower bound, never a faster hypothetical sampler.
    completed=[int(H*(1-r)+x.sums[1][c]) for c,r in enumerate(x.late_budget)]
    out=[]
    for z in json.loads(old)["cells"]:
        i,j=z["cell_over_200"]
        p0,p1=F(i,200),F(j,200)
        outer,inner=(p0,p1) if p1<=F(1,2) else (1-p1,1-p0)
        _,p_up=fourth_bounds(outer); _,q_up=fourth_bounds(1-outer)
        f,_=fourth_bounds(inner); g,_=fourth_bounds(1-inner)
        a,_=fourth_bounds(outer); b,_=fourth_bounds(1-outer)
        scalar=M*(2+outer*p_up**3+(1-outer)*q_up**3)/(inner**2*f**3+(1-inner)**2*g**3)
        root=(a**(-3)+b**(-3))/(a+b)
        e,_=bound_interval(list(x.sums[0]),H,i,j,200)
        l,_=bound_interval(completed,H,i,j,200)
        p88=inner**MIN+(1-inner)**MIN
        p88hi=outer**MIN+(1-outer)**MIN
        new=256-128*p88-64*e+(1-l)*(scalar+ELL*root+63)
        prev=256-128*p88hi
        assert e+p88>F(1632,10000) and l>F(9778,10000)
        assert new<F(252212,1000) and new<prev
        # The stored older bounds were display floats, not directed values.
        # Subtract a micro-row buffer before reporting comparison ratios.
        prior_direct=F(str(z["direct_paid_lower"]))-F(1,10**6)
        assert new<prior_direct
        out.append({"cell_over_200":[i,j],"checkpoint192_lower":float(e+p88),
                    "checkpoint256_lower":float(l),"complete_paid_upper":float(new),
                    "old_first_possible_paid_lower":float(prev),
                    "direct_verified_paid_lower_conservative":float(prior_direct),
                    "paid_gain_vs_direct_lower":float(1-new/prior_direct)})
    assert out[0]["cell_over_200"]==[85,86] and out[-1]["cell_over_200"]==[114,115]
    return {"interval":[.425,.575],"table_sha256":PIN,"prior_paid_bound_sha256":OLD_PIN,
            "min_delivery_192":min(z["checkpoint192_lower"] for z in out),
            "min_delivery_256":min(z["checkpoint256_lower"] for z in out),
            "max_complete_paid":max(z["complete_paid_upper"] for z in out),
            "min_paid_gain_vs_direct":min(z["paid_gain_vs_direct_lower"] for z in out),
            "cells":out}

if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
