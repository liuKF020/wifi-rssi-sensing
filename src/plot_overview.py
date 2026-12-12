"""Render the recordings and the validation comparison using archived results."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .windows import ROOT, SCENES, WARMUP, load

OUT = ROOT / "results"
LABELS = ["Empty", "Sitting on path", "Sitting off path", "One walking", "Two walking"]


def plot_recordings():
    fig, axes = plt.subplots(5, 1, figsize=(9, 7), sharex=True, sharey=True,
                             layout="constrained")
    fig.suptitle("WiFi signal strength across five recordings", weight="bold")
    for ax, scene, label in zip(axes, SCENES, LABELS):
        bins = load(scene)
        t = [second for second, values in bins.items() for _ in values]
        rssi = [value for values in bins.values() for value in values]
        ax.scatter(t, rssi, s=7, alpha=.46, color="#136b70", linewidths=0)
        ax.axvspan(0, WARMUP, color="#d6dce4", alpha=.65)
        ax.set_title(label, loc="left", fontsize=10)
        ax.set_yticks([-60, -55, -50])
        ax.grid(axis="y", alpha=.2)
    axes[-1].set_xlabel("Seconds from first logged timestamp")
    fig.supylabel("RSSI (dBm)")
    fig.savefig(OUT / "recordings.png", dpi=140)
    plt.close(fig)


def plot_validation():
    with (OUT / "metrics.csv").open(encoding="utf-8") as f:
        rows = {(r["task"], r["protocol"]): r for r in csv.DictReader(f)
                if r["model"] == "RF" and r["features"] == "all"}
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    x = np.arange(3)
    protocols = ["random", "disjoint", "blocked"]
    for offset, task, color in [(-.18, "occupancy", "#136b70"), (.18, "activity", "#526f9a")]:
        values = [100 * float(rows[task, p]["macro_f1"]) for p in protocols]
        bars = ax.bar(x + offset, values, width=.32, label=task.title(), color=color)
        ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set_xticks(x, ["Random, overlapping\n260 windows",
                     "Random, disjoint\n90 windows", "Buffered blocks\n260 windows"])
    ax.set_ylabel("Macro F1 (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Random forest performance by validation protocol", weight="bold")
    ax.legend(loc="upper center", ncols=2, frameon=False)
    fig.savefig(OUT / "validation.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    plot_recordings()
    plot_validation()
