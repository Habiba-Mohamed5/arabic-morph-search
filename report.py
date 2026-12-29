"""The two figures in the README, drawn from reports/metrics.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
REPORTS = ROOT / "reports"

INK = "#12100e"
MUTED = "#6b6357"
LINE = "#e2dbd0"
COLORS = {"as written": "#12100e", "with و": "#0f766e", "with بال": "#b45309", "with ها": "#7c3aed"}
# Latin labels in the figures: matplotlib has no Arabic shaping without extra
# fonts, and a figure full of disconnected letters looks like a mistake.
LABELS = {"as written": "as written", "with و": "+ wa-", "with بال": "+ bi-al-", "with ها": "+ -ha"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": LINE,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def ladder(metrics: dict) -> None:
    levels = sorted(int(k) for k in metrics["levels"])
    names = [metrics["levels"][str(l)]["name"] for l in levels]
    fig, ax = plt.subplots(figsize=(7.6, 4.3), dpi=200)
    for kind, color in COLORS.items():
        values = [metrics["levels"][str(l)]["by_query"].get(kind, {}).get("recall", 0) * 100 for l in levels]
        ax.plot(range(len(levels)), values, marker="o", linewidth=2, markersize=5, color=color, label=LABELS[kind])
        ax.annotate(f"{values[-1]:.0f}%", (len(levels) - 1, values[-1]), textcoords="offset points",
                    xytext=(6, -3), fontsize=8, color=color)
    ax.set_xticks(range(len(levels)))
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylabel("right verse in the top 10 (%)")
    ax.set_ylim(-3, 78)
    ax.set_title("Each rung finds what the one before it could not", fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center")
    ax.grid(axis="y", color=LINE, linewidth=0.6)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(REPORTS / "ladder.png")
    plt.close(fig)


def ranking_gap(metrics: dict) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    labels, found, top10 = [], [], []
    for level, kinds in (("2", ("with بال", "with و")), ("3", ("with ها",))):
        for kind in kinds:
            bucket = metrics["levels"][level]["by_query"][kind]
            labels.append(f"{LABELS[kind]}\n({metrics['levels'][level]['name']})")
            found.append(bucket["found"] * 100)
            top10.append(bucket["recall"] * 100)
    x = range(len(labels))
    width = 0.36
    b1 = ax.bar([i - width / 2 for i in x], found, width, color="#c9c1b4", label="found at all")
    b2 = ax.bar([i + width / 2 for i in x], top10, width, color="#0f766e", label="in the top 10")
    for bars in (b1, b2):
        for bar in bars:
            ax.annotate(f"{bar.get_height():.0f}%", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        textcoords="offset points", xytext=(0, 4), ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("% of queries")
    ax.set_ylim(0, 95)
    ax.set_title("Stripping finds the verse, then buries it", fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(REPORTS / "ranking_gap.png")
    plt.close(fig)


def main() -> None:
    metrics = json.loads((REPORTS / "metrics.json").read_text())
    ladder(metrics)
    ranking_gap(metrics)
    print("wrote reports/ladder.png and reports/ranking_gap.png")


if __name__ == "__main__":
    main()
