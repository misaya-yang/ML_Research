#!/usr/bin/env python3
"""Plot the analytic contract costs and fixed-panel revision forecasts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    out = cli.parse_args().out
    here = Path(__file__).resolve().parent
    read = lambda n: json.loads((here/n).read_text())
    adaptive = read("adaptive_approx_275/verified.json")
    joint = read("adaptive_approx_275/joint90_verified.json")
    rev = read("ORAL_CAUSAL_REVISION_DEV48_RECEIPT.json")
    common = sorted(set(adaptive["cost_example"]) & set(joint["cost_rows_by_p"]), key=float)
    p = np.array(list(map(float, common)))
    a = np.array([adaptive["cost_example"][x] for x in common])
    j = np.array([joint["cost_rows_by_p"][x] for x in common])
    plt.rcParams.update({"font.size":10, "svg.hashsalt":"contract-stability-v1", "svg.fonttype":"none"})
    fig,(left,right) = plt.subplots(1,2,figsize=(9.15,3.25),layout="constrained")
    left.plot(p,a[:,0],"o--",color="#737d89",label="Prior hybrid (6j)")
    left.plot(p,j[:,1],"o-",color="#2563a5",label="Adaptive first + exact final")
    left.plot(p,a[:,1],"o-",color="#b2653b",label="Adaptive first only")
    left.set(xlabel="Specified source probability",ylabel="Mean first paid labels",
             title="A  Certified source domain")
    left.legend(loc="lower center",frameon=False,fontsize=8.4)
    iv = rev["simultaneous_source_95pct_enclosure"]
    mid = rev["fixed_p_hat_certified"]
    candidates = [
        ("independent_change", "Independent count and order"),
        ("opt_change", "Causal optimal"),
    ]
    if "monotone_change" in mid:
        candidates.insert(1,("monotone_change", "Common-quantile count"))
    xx = np.arange(len(candidates))[::-1]
    for i,(key,lab) in zip(xx,candidates):
        lo,hi = iv[key]
        pt = sum(mid[key])/2
        color="#2563a5" if key=="opt_change" else "#737d89"
        right.errorbar(pt*100,i,xerr=[[100*(pt-lo)],[100*(hi-pt)]],
                      marker="o",capsize=3,color=color)
    right.set(yticks=xx,yticklabels=[n for _,n in candidates],xlabel="Word-label revision probability (%)",
              title="B  Same 48 old source laws", ylim=(-.7,len(xx)-.3))
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
    out.parent.mkdir(parents=True,exist_ok=True)
    label = "Date" if out.suffix == ".svg" else "CreationDate"
    fig.savefig(out, metadata={label:None,"Title":"Adaptive first and stable exact final"})
    if out.suffix == ".svg":
        out.write_text("\n".join(s.rstrip() for s in out.read_text().splitlines())+"\n")


if __name__=="__main__":
    main()
