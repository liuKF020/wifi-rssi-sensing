"""Plot pooled out-of-fold predictions and accuracy by feature subset."""
import csv
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .windows import ROOT

out = ROOT / "results"


def selected(name):
    with (out / name).open(encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["protocol"] == "blocked"
                and r["task"] == "activity" and r["model"] == "RF"]


scores = {r["features"]: float(r["accuracy"]) for r in selected("metrics.csv")}
counts = Counter((r["scene"], r["predicted"]) for r in selected("predictions.csv")
                 if r["features"] == "all")
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
fig.suptitle("Activity classification  /  Buffered five-fold validation", fontsize=16, weight="bold")
ax.set_title("Accuracy by feature set", pad=16)
bars = ax.barh(["All 12", "Mean only", "No mean", "Variation only", "Spectrum only"],
               [100*scores[k] for k in ("all","mean","without_mean","variation","spectrum")],
               color=["#136b70","#258987","#6a7d97","#6a7d97","#6a7d97"], height=.62)
ax.invert_yaxis()
ax.bar_label(bars, fmt="%.1f%%", padding=5)
ax.set_xlim(0, 95)
ax.set_xticks([])
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
matrix = [[counts[s, c] for c in ("empty","sit","walk")]
          for s in ("empty","1sit","1sit_far","1walk","2walk")]
bx.set_title("Predictions per recording  /  52 windows each", pad=16)
bx.imshow(matrix, cmap="Blues", aspect="auto", vmin=0, vmax=52)
bx.set_xticks(range(3), ["Empty","Sitting","Walking"])
bx.set_yticks(range(5), ["Empty","Sitting on path","Sitting off path","One walking","Two walking"])
bx.tick_params(length=0)
bx.spines[:].set_visible(False)
for i, row in enumerate(matrix):
    for j, v in enumerate(row):
        bx.text(j,i,str(v),ha="center",va="center",color="white" if v>27 else "#123454")
fig.savefig(out / "activity.png", dpi=140)
