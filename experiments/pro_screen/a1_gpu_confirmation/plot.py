"""Plot the independent native-token panels from the final receipts."""

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter


OUT = Path(__file__).resolve().parents[3] / "results/pro_screen/a1_gpu_confirmation"
STYLES = {"routed": ("Repeat rule", "#006D73", "o"),
          "fixed_3p2q": ("Fixed 3 GPT-2 / 2 Qwen", "#596679", "s"),
          "calibrated": ("Development-fitted rule", "#B65421", "^")}


def main():
    panels = json.loads((OUT/"summary.json").read_text())["panels"]["native"]
    with (OUT/"deadline_curves.csv").open() as file:
        curve = {(r["method"], int(r["budget"])): float(r["completion"]) for r in csv.DictReader(file)
                 if r["panel"] == "pooled_unseen"}
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4, 3.8), gridspec_kw={"width_ratios":[1.04,1]})
    names = ["bridge", "unseen_validation", "unseen_train256"]
    labels = [f"Original {panels[names[0]]['n']}", f"New validation {panels[names[1]]['n']}",
              f"New train-split {panels[names[2]]['n']}"]
    for y, panel in enumerate(names):
        data = panels[panel]
        for delta, (key, (_, color, marker)) in zip((-.20,0,.20), STYLES.items()):
            value = 100*(1-data["means"][key]/data["means"]["paired"])
            left.scatter(value, y+delta, marker=marker, color=color, s=38, zorder=3)
            if key == "routed":
                lo, hi = (100*x for x in data["article_bootstrap_95"]["savings_vs_pair"])
                left.plot([lo,hi],[y+delta,y+delta], color=color, linewidth=1.5, zorder=2)
                left.plot([lo,hi],[y+delta,y+delta], linestyle="none", marker="|", color=color, markersize=7)
    left.axvline(0, color="#858585", linewidth=.8)
    left.set_yticks(range(3), labels)
    left.set_ylim(2.55,-.55)
    left.set_title("Mean savings per exact output", loc="left", fontsize=12)
    left.set_xlabel("Reduction in total source queries (%)", fontsize=9)
    left.grid(axis="x", color="#E2E4E6", linewidth=.6)
    budgets = sorted(b for m,b in curve if m=="paired")
    for key, (_, color, marker) in STYLES.items():
        values = [100*(curve[key,b]-curve["paired",b]) for b in budgets]
        right.plot(budgets, values, color=color, marker=marker, markersize=4, linewidth=1.6)
    right.set_xscale("log", base=2)
    right.set_xticks([8,32,128,512,4096], ["8","32","128","512","4,096"])
    right.axhline(0,color="#858585",linewidth=.8)
    right.set_title("Finishing within budget", loc="left", fontsize=12)
    right.set_xlabel("Total queries allowed per article", fontsize=9)
    right.set_ylabel("Completion gain over pairs (pp)", fontsize=9)
    right.yaxis.set_major_formatter(FuncFormatter(lambda x,_: f"{x:g}"))
    right.grid(axis="y",color="#E2E4E6",linewidth=.6)
    for axis in (left,right):
        axis.set_axisbelow(True)
        axis.spines[["top","right"]].set_visible(False)
        axis.spines[["bottom","left"]].set_color("#A3A8AD")
        axis.tick_params(labelsize=9, color="#A3A8AD")
    handles=[Line2D([],[],color=color,marker=marker,linestyle="none",label=label) for label,color,marker in STYLES.values()]
    fig.legend(handles=handles,loc="lower center",ncol=3,frameon=False,fontsize=9)
    fig.subplots_adjust(left=.14,right=.985,top=.90,bottom=.25,wspace=.40)
    fig.savefig(OUT/"replication.png",dpi=170,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
