#!/usr/bin/env python3
"""Supplementary figure: distribution of publishing journals of the 1,107
distinct eligible reviews, split by cohort.

Reads the locked review-level data. One bar per journal (top 20 by total)
plus a single "Other" bar for the remaining journals. Numbers are read from
the project files, not hard-coded.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/Volumes/My PSSD/顶刊随机试验后的冗余荟萃_元研究")
CITE = ROOT / "03_施引"
JUDGE = CITE / "全文判断/_锁定后"

C2019 = "#2F6DB5"
C2024 = "#D9732B"
INK = "#1F2933"
MUTED = "#5C6B7A"

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def clean_name(name):
    name = name.strip()
    # OpenAlex appends a ": including ..." qualifier and a "(City, State.)"
    # parenthetical; drop both for a readable label.
    for sep in (" : ", " ("):
        if sep in name:
            name = name.split(sep)[0]
    return name


def main():
    rows = list(csv.DictReader(open(JUDGE / "分析数据_综述级.csv", encoding="utf-8-sig")))
    trials = {r["index_pmid"]: r["cohort"]
              for r in csv.DictReader(open(JUDGE / "分析数据_试验级.csv", encoding="utf-8-sig"))}

    journal = {}
    cohort = {}
    for r in rows:
        rid = r["record_id"]
        journal[rid] = r["journal"].strip()
        cohort[rid] = trials.get(r["index_pmid"], "?")

    n_reviews = len(journal)
    jc = defaultdict(lambda: Counter())
    for rid, j in journal.items():
        jc[clean_name(j)][cohort[rid]] += 1

    totals = {j: sum(c.values()) for j, c in jc.items()}
    top = sorted(totals.items(), key=lambda x: -x[1])[:20]
    other_total = sum(t for j, t in totals.items() if j not in dict(top))
    other_journals = len(totals) - len(top)

    labels = [j for j, _ in top] + [f"Other ({other_journals} journals)"]
    v2019 = [jc[j]["2019"] for j, _ in top] + [sum(c["2019"] for j, c in jc.items() if j not in dict(top))]
    v2024 = [jc[j]["2024"] for j, _ in top] + [sum(c["2024"] for j, c in jc.items() if j not in dict(top))]

    # sort ascending for horizontal bars (largest at top)
    order = sorted(range(len(labels)), key=lambda i: -(v2019[i] + v2024[i]))
    labels = [labels[i] for i in order]
    v2019 = [v2019[i] for i in order]
    v2024 = [v2024[i] for i in order]

    fig, ax = plt.subplots(figsize=(6.85, 7.0))
    y = range(len(labels))
    ax.barh(list(y), v2019, color=C2019, label="2019 cohort")
    ax.barh(list(y), v2024, left=v2019, color=C2024, label="2024 cohort")
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.set_xlabel("Number of distinct eligible reviews")
    ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.invert_yaxis()
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#E6E8EB", linewidth=0.5)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(frameon=False, loc="lower right")

    # total label at the right of each bar
    for yi, (a, b) in enumerate(zip(v2019, v2024)):
        total = a + b
        ax.text(total + 0.3, yi, str(total), va="center", ha="left",
                fontsize=7, color=INK)

    fig.tight_layout()
    out_pdf = ROOT / "04_稿件" / "FigS1.pdf"
    out_png = ROOT / "04_稿件" / "FigS1.png"
    fig.savefig(out_pdf)
    fig.savefig(out_png, dpi=300)
    plt.close(fig)
    print("reviews", n_reviews, "journals", len(totals),
          "other_total", other_total, "other_journals", other_journals)
    print("wrote", out_pdf, out_png)


if __name__ == "__main__":
    main()
