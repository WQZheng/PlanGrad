"""Redraw Fig. 6(b) from episodes_primary_200.csv.

Three paired differences (Stage 2 minus Stage 1b) in maximum cross-track
excursion: the three-dimensional distance, and its lateral and vertical
components.  Bars are 95% paired-t intervals.

Usage:  python analysis/plot_fig6b.py [out.pdf]
"""
from __future__ import annotations
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from stats import paired_t  # noqa: E402

C_PT = "#0072B2"
ROWS = [("xt3_m", "3-D cross-track"), ("dy_m", "lateral"), ("dz_m", "vertical")]


def load():
    with open(os.path.join(ROOT, "data", "episodes_primary_200.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        if r["config"] in ("Stage 2", "Stage 1b"):
            by.setdefault(r["config"], {})[int(r["episode_id"])] = r
    return by


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fig6b_xtrack_split.pdf")
    by = load()
    ids = sorted(by["Stage 2"])
    stats = []
    for col, lab in ROWS:
        a = [float(by["Stage 2"][i][col]) for i in ids]
        b = [float(by["Stage 1b"][i][col]) for i in ids]
        m, lo, hi = paired_t(a, b)
        stats.append((lab, m, lo, hi))

    fig, ax = plt.subplots(figsize=(3.6, 1.7))
    ys = list(range(len(stats)))[::-1]
    for y, (lab, m, lo, hi) in zip(ys, stats):
        ax.plot([lo, hi], [y, y], color=C_PT, lw=1.5, solid_capstyle="butt", zorder=3)
        for xx in (lo, hi):
            ax.plot([xx, xx], [y - 0.16, y + 0.16], color=C_PT, lw=1.5, zorder=3)
        ax.plot([m], [y], "o", ms=5.4, color=C_PT, mec="white", mew=0.8, zorder=4)
        ax.text(hi + 0.25, y, "%+.2f [%+.2f, %+.2f]" % (m, lo, hi),
                va="center", ha="left", fontsize=6.5, color="#222222")
    ax.axvline(0, color="#8A8A8A", lw=0.9, ls=(0, (3, 2)), zorder=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([s[0] for s in stats], fontsize=7.5)
    ax.set_xlabel("Stage 2 $-$ Stage 1b  (m, 95% CI)", fontsize=7.5)
    ax.tick_params(axis="x", labelsize=7)
    ax.set_xlim(-3.2, 5.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    fig.tight_layout(pad=0.2)
    fig.savefig(out, bbox_inches="tight", pad_inches=0.02)
    png = os.path.splitext(out)[0] + ".png"
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.02)
    print("saved", out, "and", png)
    for lab, m, lo, hi in stats:
        print("  %-16s %+6.2f  [%+6.2f, %+6.2f]" % (lab, m, lo, hi))


if __name__ == "__main__":
    main()
