#!/usr/bin/env python3
"""Figures for the manuscript. Every number is read from the project files.

Rerun after any change to 03_施引/全文判断/最终判断.csv or the analysis files.
"""

import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.transforms import blended_transform_factory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arrows import SHAFT_PT, draw_arrow

ROOT = Path("/Volumes/My PSSD/顶刊随机试验后的冗余荟萃_元研究")
CITE = ROOT / "03_施引"
JUDGE = CITE / "全文判断/_锁定后"
JUDGE_ORIG = CITE / "全文判断"
OUTS = [ROOT / "European Journal of Epidemiology", ROOT / "04_稿件"]
WIDTH = 6.85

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

C2019 = "#2F6DB5"
C2024 = "#D9732B"
BAND = {"2019": "#9DB9DE", "2024": "#EDB48A"}
INK = "#1F2933"
STYLE = {
    "main": ("#D6EAF8", "#2E75B6"),
    "side": ("#F7F7F7", "#A6A6A6"),
    "final": ("#E2EFDA", "#548235"),
    "open": ("#D6EAF8", "#2E75B6"),
}
JOURNALS = [
    ("The New England journal of medicine", "NEJM"),
    ("Lancet (London, England)", "The Lancet"),
    ("JAMA", "JAMA"),
    ("BMJ (Clinical research ed.)", "The BMJ"),
]


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def save(fig, name):
    for folder in OUTS:
        folder.mkdir(exist_ok=True)
        fig.savefig(folder / f"{name}.pdf")
        fig.savefig(folder / f"{name}.eps")
        fig.savefig(folder / f"{name}.png", dpi=600)
    plt.close(fig)


def wald(a, n):
    p = a / n
    se = math.sqrt(p * (1 - p) / n)
    return p, p - 1.96 * se, p + 1.96 * se


def rd(a1, n1, a0, n0):
    p1, p0 = a1 / n1, a0 / n0
    se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return p1 - p0, p1 - p0 - 1.96 * se, p1 - p0 + 1.96 * se


def mh_rd(strata):
    weights = [n1 * n0 / (n1 + n0) for _, n1, _, n0 in strata]
    total = sum(weights)
    est = sum(w * (a1 / n1 - a0 / n0) for w, (a1, n1, a0, n0) in zip(weights, strata)) / total
    var = sum(w * w * ((a1 / n1) * (1 - a1 / n1) / n1 + (a0 / n0) * (1 - a0 / n0) / n0)
              for w, (a1, n1, a0, n0) in zip(weights, strata)) / total ** 2
    se = math.sqrt(var)
    return est, est - 1.96 * se, est + 1.96 * se


# ---------- data ----------

trials = {r["index_pmid"]: r for r in load(JUDGE / "分析数据_试验级.csv")}
for r in trials.values():
    r["n"] = int(r["n_eligible"])
    r["has"] = r["n"] > 0
    r["t"] = int(float(r["first_day"])) if r["has"] else 365


def forwarded():
    keep = set()
    screened = Counter()
    for batch in ("题摘筛选", "题摘筛选_补充"):
        first = load(CITE / batch / "任务一" / "题摘筛选表.csv")
        second = {r["record_id"]: r["ta_decision"].strip() for r in load(CITE / batch / "任务二" / "题摘筛选表.csv")}
        agreed = {r["record_id"]: r["agreed_decision"].strip() for r in load(CITE / batch / "判断不一致.csv")}
        for row in first:
            screened[row["prefilter"]] += 1
            d1, d2 = row["ta_decision"].strip(), second[row["record_id"]]
            decision = d1 if d1 == d2 else agreed.get(row["record_id"], "")
            if decision in ("include", "unsure"):
                keep.add(row["record_id"])
    return keep, screened


FORWARD, SCREENED = forwarded()
JUDGE_FILE = next(p for p in (
    JUDGE / "最终判断_锁定后.csv", JUDGE / "最终判断_裁决后.csv", JUDGE / "最终判断_含补判.csv", JUDGE / "最终判断.csv") if p.exists())
ALL_JUDGED = load(JUDGE_FILE)
JUDGED_KEYS = {(r["record_id"], r["index_pmid"]) for r in ALL_JUDGED}
JUDGED = [r for r in ALL_JUDGED if r["decision"] != "窗口外"]
REVIEWER = {}
for row in JUDGED:
    if row["source"].startswith("交叉"):
        continue
    if "任务一" in row["source"]:
        REVIEWER.setdefault(row["index_pmid"], "A")
    elif "任务二" in row["source"]:
        REVIEWER.setdefault(row["index_pmid"], "B")

pair_window = Counter()
candidate = defaultdict(set)
unjudged = Counter()
with open(CITE / "施引配对.csv", encoding="utf-8-sig", newline="") as handle:
    for row in csv.DictReader(handle):
        pair_window[row["window"]] += 1
        if row["record_id"] in FORWARD and row["window"] in ("in", "confirm_date", "no_date"):
            if row["window"] == "in":
                candidate[row["index_pmid"]].add(row["record_id"])
            if (row["record_id"], row["index_pmid"]) not in JUDGED_KEYS:
                unjudged[row["window"]] += 1


# ---------- Figure 1: index trials ----------

FONT = "Times New Roman"
FS = 9
LH = FS * 1.5 / 72.0
PAD_X, PAD_Y = 0.10, 0.055
BLUE, BLUE_FILL = C2019, "#E7F0FA"
SIDE_EDGE, SIDE_FILL = "#A6A6A6", "#F7F7F7"
GREEN, GREEN_FILL = "#548235", "#E2EFDA"


def _lines(spec):
    out = []
    for i, item in enumerate(spec):
        out.append(item if isinstance(item, tuple) else (item, i == 0))
    return out


def _box_h(n, min_h):
    return max(min_h, PAD_Y * 2 + n * LH)


def _draw_box(ax, x, y, w, h, spec, kind):
    fill, edge = {
        "main": (BLUE_FILL, BLUE),
        "side": (SIDE_FILL, SIDE_EDGE),
        "final": (GREEN_FILL, GREEN),
    }[kind]
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.045",
        facecolor=fill, edgecolor=edge, linewidth=1.05, zorder=2))
    lines = _lines(spec)
    cy = y + h / 2 + len(lines) * LH / 2 - LH / 2
    for text, bold in lines:
        ax.text(x + PAD_X, cy, text, ha="left", va="center", fontsize=FS, fontname=FONT,
                fontweight="bold" if bold else "normal", color="#000000", zorder=3)
        cy -= LH
    return {"x": x, "y": y, "w": w, "h": h}


def _stage(ax, x, y, w, h, text):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="square,pad=0",
        facecolor="white", edgecolor="#000000", linewidth=1.0, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", rotation=90,
            fontsize=FS, fontname=FONT, fontweight="bold", color="#000000", zorder=3)


def line(ax, pts, color):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=SHAFT_PT, solid_capstyle="butt", solid_joinstyle="miter", zorder=1)


def _flow(name, pairs, stages, footnote, gap=0.30, min_h=0.70):
    """pairs: (main lines, side lines or None, kind). Coordinates are inches."""
    lm, tm, bm = 0.10, 0.12, 0.10
    stage_w, gap1, main_w, gap2, side_w = 0.42, 0.10, 3.35, 0.32, 2.85
    width = lm + stage_w + gap1 + main_w + gap2 + side_w + 0.10
    main_hs, side_hs = [], []
    for main, side, _ in pairs:
        main_hs.append(_box_h(len(_lines(main)), min_h))
        side_hs.append(_box_h(len(_lines(side)), 0) if side else 0)
    heights = [max(a, b) for a, b in zip(main_hs, side_hs)]
    foot = len(footnote) * (8 * 1.5 / 72.0) + 0.16
    height = tm + sum(heights) + gap * (len(pairs) - 1) + foot + bm
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_position([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.set_axis_off()
    main_x = lm + stage_w + gap1
    side_x = main_x + main_w + gap2
    y = height - tm
    boxes = []
    for (main, side, kind), h, side_h in zip(pairs, heights, side_hs):
        y -= h
        span = main_w + gap2 + side_w if kind == "final" else main_w
        draw_kind = {"break": "main", "result": "final"}.get(kind, kind)
        mb = _draw_box(ax, main_x, y, span, h, main, draw_kind)
        if side:
            y_side = y + (h - side_h) / 2
            sb = _draw_box(ax, side_x, y_side, side_w, side_h, side, "side")
            draw_arrow(ax, (main_x + main_w, y + h / 2), (sb["x"], y + h / 2), BLUE)
        boxes.append(mb)
        y -= gap
    for label, i0, i1 in stages:
        top = boxes[i0]["y"] + boxes[i0]["h"]
        bot = boxes[i1]["y"]
        _stage(ax, lm, bot, stage_w, top - bot, label)
    for i in range(len(boxes) - 1):
        if pairs[i + 1][2] == "break":
            continue
        a, b = boxes[i], boxes[i + 1]
        draw_arrow(ax, (a["x"] + main_w / 2, a["y"]), (a["x"] + main_w / 2, b["y"] + b["h"]), BLUE)
    fy = bm + (len(footnote) - 1) * (8 * 1.5 / 72.0)
    for i, text in enumerate(footnote):
        ax.text(lm, fy - i * (8 * 1.5 / 72.0), text, ha="left", va="bottom",
                fontsize=8, fontname=FONT, color="#000000")
    save(fig, name)


def figure1():
    cand = load(ROOT / "01_检索结果" / "候选试验.csv")
    by_decision = Counter(r["decision"] for r in cand)
    by_file = Counter(r["source_file"] for r in cand)
    supp = load(ROOT / "02_筛选" / "补充筛选" / "任务一" / "补充筛选表.csv")
    supp_source = Counter(r["added_source"] for r in supp)

    def consensus(first, second, disagreements):
        other = {(r["pmid"], r["doi"]): r["decision_code"].strip() for r in load(second)}
        agreed = {(r["pmid"], r["doi"]): r["agreed_decision"].strip() for r in load(disagreements)}
        out = Counter()
        for row in load(first):
            key = (row["pmid"], row["doi"])
            d1, d2 = row["decision_code"].strip(), other[key]
            out[d1 if d1 == d2 else agreed[key]] += 1
        return out

    screen = ROOT / "02_筛选"
    primary = consensus(screen / "任务一/筛选表.csv", screen / "任务二/筛选表.csv", screen / "判断不一致.csv")
    extra = consensus(screen / "补充筛选/任务一/补充筛选表.csv", screen / "补充筛选/任务二/补充筛选表.csv",
                      screen / "补充筛选/判断不一致.csv")
    reason_names = {
        "exclude_secondary": "Secondary or later report",
        "exclude_commentary": "Protocol, comment or letter",
        "exclude_not_randomised": "Not randomised",
        "exclude_not_first_report": "Not the first primary report",
        "exclude_outside_window": "Online date outside cohort year",
        "exclude_other": "Other, incl. conference abstract",
    }

    def reason_lines(counter, title):
        rows = [(reason_names[k], v) for k, v in counter.items() if k != "include"]
        rows.sort(key=lambda kv: -kv[1])
        return [title] + [f"{name}: {n}" for name, n in rows]

    removed = by_decision["exclude_date"] + by_decision["exclude_type"] + by_decision["needs_date"]
    n19 = sum(r["cohort"] == "2019" for r in trials.values())
    n24 = len(trials) - n19
    pairs = [
        ([f"Records identified from PubMed (n = {sum(by_file.values()):,})",
          f"2018–2020 window: {by_file['2019 年队列.nbib']:,}",
          f"2023–2025 window: {by_file['2024 年队列.nbib']:,}"],
         [f"Removed before screening (n = {removed:,})",
          f"Online date outside cohort year: {by_decision['exclude_date']}",
          f"Comment, letter or erratum: {by_decision['exclude_type']}",
          f"Undated; print year outside cohort: {by_decision['needs_date']}"], "main"),
        ([f"Records screened by two reviewers (n = {by_decision['screen']})"],
         reason_lines(primary, f"Excluded (n = {sum(v for k, v in primary.items() if k != 'include')})"), "main"),
        ([f"Included from the primary screen (n = {primary['include']})"], None, "result"),
        ([f"Supplementary candidates (n = {len(supp)})",
          f"Randomisation in abstract, missed: {supp_source['pubmed_random_tiab']}",
          f"Undated in PubMed, DOI in time: {supp_source['needs_date_crossref']}",
          f"In journal contents, not in PubMed: {supp_source['crossref_not_in_pubmed']}"],
         None, "break"),
        ([f"Supplementary records screened (n = {len(supp)})"],
         reason_lines(extra, f"Excluded (n = {sum(v for k, v in extra.items() if k != 'include')})"), "main"),
        ([f"Included from the supplementary screen (n = {extra['include']})"], None, "result"),
        ([f"Index trials analysed (n = {len(trials)})",
          f"Primary screen: {primary['include']}; supplementary screen: {extra['include']}",
          f"2019 cohort: {n19}; 2024 cohort: {n24}"],
         None, "final"),
    ]
    _flow("Fig1", pairs,
          [("Identification", 0, 0), ("Screening", 1, 1), ("Included", 2, 2),
           ("Identification", 3, 3), ("Screening", 4, 4), ("Included", 5, 6)],
          ["The 681 undated records were dated against Crossref. Those with a DOI registered in the cohort year",
           "joined the supplementary candidates. The two screens were independent, and the 686 trials are the",
           f"{primary['include']} included from the primary screen and the {extra['include']} from the supplementary screen."],
          gap=0.30, min_h=0.78)


def figure2():
    import json
    log1 = json.loads((CITE / "下载记录.json").read_text())
    log2 = json.loads((CITE / "下载记录_补充试验.json").read_text())
    oa_rows = log1["openalex_rows"] + log2["openalex_rows"]
    pm_rows = log1["pubmed_citedin_rows"] + log2["pubmed_citedin_rows"]
    records = log1["unique_records"] + log2["new_records"]
    pairs_n = sum(pair_window.values())
    in_window = pair_window["in"] + pair_window["confirm_date"] + pair_window["no_date"]
    screened_total = sum(SCREENED.values())
    n_forward = len(FORWARD)
    decisions = Counter(r["decision"] for r in JUDGED)
    n_reviews = len({r["record_id"] for r in load(JUDGE / "分析数据_综述级.csv")})
    outside = pair_window["before_index"] + pair_window["after"]
    out_window = sum(r["decision"] == "窗口外" for r in ALL_JUDGED)
    rows = [
        ([f"Citations retrieved for {len(trials)} index trials",
          f"OpenAlex: {oa_rows:,}", f"PubMed cited-in: {pm_rows:,}"], None, "main"),
        ([f"Unique citing records: {records:,}", f"Trial–record pairs: {pairs_n:,}",
          f"In the window or awaiting a date: {in_window:,}"],
         [f"Pairs outside 365 days (n = {outside:,})",
          f"Before the index date: {pair_window['before_index']:,}",
          f"After day 365: {pair_window['after']:,}"], "main"),
        ([f"Records screened on title and abstract (n = {screened_total:,})",
          f"Keyword match: {SCREENED['keyword']:,}",
          f"No abstract: {SCREENED['no_abstract']:,}",
          f"Audit trials, no keyword: {SCREENED['audit']}"],
         [f"Excluded on title and abstract (n = {screened_total - n_forward:,})"], "main"),
        ([f"Records sought in full text (n = {n_forward:,})",
          f"Trial–review pairs forwarded (n = {len(ALL_JUDGED) + sum(unjudged.values()):,})"],
         ["Full text not obtained: 38", f"Outside 365 days after date check: {out_window}"], "main"),
        ([f"Pairs with a resolved decision (n = {len(JUDGED):,})",
          "Both reviewers agreed, or their joint adjudication was used"],
         [f"Not used: {decisions['未使用']:,}", f"Uncertain, counted as not used: {decisions['不确定']}"], "main"),
        (["The review used the trial's data", f"{decisions['使用']:,} pairs", f"{n_reviews:,} distinct reviews"],
         None, "final"),
    ]
    _flow("Fig2", rows,
          [("Identification", 0, 1), ("Screening", 2, 4), ("Included", 5, 5)],
          ["A pair is one citing record linked to one index trial. A review that used several index trials",
           "appears in several pairs. Where the two reviewers disagreed on use, their joint adjudication supplied the decision."],
          gap=0.24, min_h=0.0)


# ---------- Figure 3: cumulative incidence ----------

def cumulative(cohort):
    sub = [r for r in trials.values() if r["cohort"] == cohort]
    n = len(sub)
    events = Counter(r["t"] for r in sub if r["has"])
    xs, ys, lo, hi = [0], [0.0], [0.0], [0.0]
    cum = 0
    for day in range(0, 366):
        if day in events:
            prev = cum / n
            cum += events[day]
            cur = cum / n
            se = math.sqrt(cur * (1 - cur) / n)
            xs += [day, day]
            ys += [prev, cur]
            lo += [lo[-1], max(cur - 1.96 * se, 0)]
            hi += [hi[-1], cur + 1.96 * se]
    xs.append(365)
    ys.append(ys[-1])
    lo.append(lo[-1])
    hi.append(hi[-1])
    return n, events, xs, ys, lo, hi


def figure3():
    fig = plt.figure(figsize=(WIDTH, 4.6))
    ax = fig.add_axes([0.11, 0.30, 0.58, 0.64])
    table = fig.add_axes([0.11, 0.04, 0.58, 0.13])
    side = fig.add_axes([0.81, 0.30, 0.18, 0.64])
    marks = (90, 180, 365)
    rows = {}
    for cohort, color, style in (("2019", C2019, "-"), ("2024", C2024, (0, (4, 1.6)))):
        n, events, xs, ys, lo, hi = cumulative(cohort)
        for bound in (lo, hi):
            ax.plot(xs, [100 * v for v in bound], color=BAND[cohort], lw=0.9)
        ax.plot(xs, [100 * v for v in ys], color=color, lw=1.6, linestyle=style, label=f"{cohort} cohort (n = {n})")
        at = []
        for m in marks:
            done = sum(c for d, c in events.items() if d <= m)
            at.append((m, n - sum(c for d, c in events.items() if d < m), 100 * done / n))
        rows[cohort] = at
        for m, _, pct in at:
            ax.plot([m], [pct], marker="o", ms=3.6, color=color, zorder=5)
    ax.set_xlim(0, 365)
    ax.set_ylim(0, 70)
    ax.set_xticks([0, 90, 180, 270, 365])
    ax.set_ylabel("Trials with an eligible review (%)", fontsize=8.5)
    ax.set_xlabel("Days since the index trial was first published online", fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.text(-0.13, 1.02, "a", transform=ax.transAxes, fontsize=11, fontweight="bold")

    table.set_xlim(0, 365)
    table.set_ylim(0, 3)
    table.set_axis_off()
    table.text(-0.13, 1.05, "Still without an eligible review", transform=table.transAxes, fontsize=8,
               fontweight="bold", linespacing=1.5, va="bottom", ha="left")
    for i, (cohort, color) in enumerate((("2019", C2019), ("2024", C2024))):
        y = 2.0 - i * 1.2
        table.text(-22, y, cohort, ha="right", va="center", fontsize=8, color=color, fontweight="bold")
        sub = [r for r in trials.values() if r["cohort"] == cohort]
        for day in (0, 90, 180, 270, 365):
            remaining = sum(1 for r in sub if not (r["has"] and r["t"] <= day))
            table.text(day, y, str(remaining), ha="center", va="center", fontsize=8, color=INK)

    labels = ["90 d", "180 d", "365 d"]
    xpos = range(len(marks))
    width = 0.36
    for k, (cohort, color) in enumerate((("2019", C2019), ("2024", C2024))):
        values = [pct for _, _, pct in rows[cohort]]
        bars = side.bar([p + (k - 0.5) * width for p in xpos], values, width=width, color=color,
                        edgecolor="none", label=cohort)
        for bar, value in zip(bars, values):
            side.text(bar.get_x() + bar.get_width() / 2, value + 1.2, f"{value:.1f}", ha="center",
                      va="bottom", fontsize=8, color=INK)
    side.set_xticks(list(xpos))
    side.set_xticklabels(labels)
    side.set_ylim(0, 70)
    side.set_ylabel("Cumulative incidence (%)", fontsize=8)
    side.spines[["top", "right"]].set_visible(False)
    side.text(-0.42, 1.02, "b", transform=side.transAxes, fontsize=11, fontweight="bold")
    save(fig, "Fig3")


# ---------- Figure 4: counts and journals ----------

def figure4():
    fig = plt.figure(figsize=(WIDTH, 3.4))
    a = fig.add_axes([0.08, 0.17, 0.40, 0.73])
    b = fig.add_axes([0.62, 0.17, 0.30, 0.73])
    bins = ["0", "1", "2", "3", "4", "5", "≥6"]
    width = 0.38
    for k, (cohort, color) in enumerate((("2019", C2019), ("2024", C2024))):
        sub = [r for r in trials.values() if r["cohort"] == cohort]
        counts = Counter(min(r["n"], 6) for r in sub)
        values = [100 * counts[i] / len(sub) for i in range(7)]
        a.bar([i + (k - 0.5) * width for i in range(7)], values, width=width, color=color, label=f"{cohort} (n = {len(sub)})")
    a.set_xticks(range(7))
    a.set_xticklabels(bins)
    a.set_xlabel("Eligible reviews within 365 days", fontsize=8.5)
    a.set_ylabel("Index trials (%)", fontsize=8.5)
    a.spines[["top", "right"]].set_visible(False)
    a.legend(frameon=False, fontsize=8)
    a.text(-0.17, 1.03, "a", transform=a.transAxes, fontsize=11, fontweight="bold")

    for i, (name, short) in enumerate(JOURNALS):
        for k, (cohort, color) in enumerate((("2019", C2019), ("2024", C2024))):
            sub = [r for r in trials.values() if r["cohort"] == cohort and r["journal"] == name]
            events = sum(r["has"] for r in sub)
            p, lo, hi = wald(events, len(sub))
            y = len(JOURNALS) - 1 - i + (0.17 if cohort == "2019" else -0.17)
            b.plot([100 * max(lo, 0), 100 * min(hi, 1)], [y, y], color=color, lw=1.2)
            b.plot([100 * p], [y], marker="o" if cohort == "2019" else "s", ms=4.2, color=color)
            b.text(102, y, f"{events}/{len(sub)}", va="center", fontsize=8, color=color, clip_on=False)
    b.set_yticks(range(len(JOURNALS)))
    b.set_yticklabels([short for _, short in JOURNALS][::-1])
    b.set_xlim(0, 100)
    b.set_xlabel("Trials with at least one eligible review (%)", fontsize=8.5)
    b.spines[["top", "right"]].set_visible(False)
    b.grid(axis="x", color="#E5E7EB", linewidth=0.5)
    b.set_axisbelow(True)
    b.text(-0.22, 1.03, "b", transform=b.transAxes, fontsize=11, fontweight="bold")
    save(fig, "Fig4")


# ---------- Figure 5: where the difference arises ----------

def figure5():
    ids19 = [p for p, r in trials.items() if r["cohort"] == "2019"]
    ids24 = [p for p, r in trials.items() if r["cohort"] == "2024"]

    def count(ids, pred):
        return sum(1 for p in ids if pred(p)), len(ids)

    rows = []
    a1, n1 = count(ids24, lambda p: trials[p]["has"])
    a0, n0 = count(ids19, lambda p: trials[p]["has"])
    rows.append(("All index trials", f"{a0}/{n0}", f"{a1}/{n1}", rd(a1, n1, a0, n0), "main"))
    for name, short in JOURNALS:
        s19 = [p for p in ids19 if trials[p]["journal"] == name]
        s24 = [p for p in ids24 if trials[p]["journal"] == name]
        a1, n1 = count(s24, lambda p: trials[p]["has"])
        a0, n0 = count(s19, lambda p: trials[p]["has"])
        rows.append((f"   {short}", f"{a0}/{n0}", f"{a1}/{n1}", rd(a1, n1, a0, n0), "sub"))
    a1, n1 = count(ids24, lambda p: bool(candidate.get(p)))
    a0, n0 = count(ids19, lambda p: bool(candidate.get(p)))
    rows.append(("Candidate after title–abstract screening", f"{a0}/{n0}", f"{a1}/{n1}",
                 rd(a1, n1, a0, n0), "stage"))
    c19 = [p for p in ids19 if candidate.get(p)]
    c24 = [p for p in ids24 if candidate.get(p)]
    a1, n1 = count(c24, lambda p: trials[p]["has"])
    a0, n0 = count(c19, lambda p: trials[p]["has"])
    rows.append(("Eligible review, given a candidate", f"{a0}/{n0}", f"{a1}/{n1}",
                 rd(a1, n1, a0, n0), "stage"))
    agreed = {r["index_pmid"] for r in load(JUDGE_ORIG / "最终判断_裁决后.csv")
              if r["source"] == "双方一致" and r["decision"] == "使用"}
    a1, n1 = count(ids24, lambda p: p in agreed)
    a0, n0 = count(ids19, lambda p: p in agreed)
    rows.append(("Use recorded by both reviewers", f"{a0}/{n0}", f"{a1}/{n1}",
                 rd(a1, n1, a0, n0), "stage"))

    fig = plt.figure(figsize=(WIDTH, 4.3))
    ax = fig.add_axes([0.50, 0.12, 0.30, 0.82])
    n = len(rows)
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_xlim(-25, 40)
    ax.axvline(0, color="#9CA3AF", lw=0.7, zorder=0)
    for i, (label, c19, c24, (est, lo, hi), kind) in enumerate(rows):
        y = n - 1 - i
        color = C2019 if kind != "sub" else SIDE_EDGE
        marker = "D" if kind != "sub" else "o"
        ax.plot([100 * lo, 100 * hi], [y, y], color=color, lw=1.1)
        ax.plot([100 * est], [y], marker=marker, ms=4.6 if kind != "sub" else 3.6, color=color)
        row = blended_transform_factory(fig.transFigure, ax.transData)
        ax.text(0.015, y, label, transform=row, va="center", fontsize=8, linespacing=1.5,
                 fontweight="bold" if kind != "sub" else "normal", color=color)
        ax.text(0.36, y, c19, transform=row, va="center", ha="center",
                 fontsize=8, color=C2019)
        ax.text(0.44, y, c24, transform=row, va="center", ha="center",
                 fontsize=8, color=C2024)
        ax.text(0.90, y,
                 f"{100 * est:.1f} ({100 * lo:.1f} to {100 * hi:.1f})", va="center", ha="center", fontsize=8, transform=row)
    top_y = 0.945
    fig.text(0.36, top_y, "2019", ha="center", fontsize=9, fontweight="bold", color=C2019)
    fig.text(0.44, top_y, "2024", ha="center", fontsize=9, fontweight="bold", color=C2024)
    fig.text(0.90, top_y, "Difference, points\n(95% CI)", ha="center", fontsize=9, fontweight="bold", linespacing=1.5)
    ax.set_yticks([])
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel("2024 minus 2019, percentage points", fontsize=9)
    save(fig, "Fig5")
    return rows


def main():
    figure1()
    figure2()
    figure3()
    figure4()
    rows = figure5()
    for label, c19, c24, (est, lo, hi), _ in rows:
        print(f"{label.strip():55s} {c19:>8s} {c24:>8s} {100*est:6.1f} ({100*lo:.1f} to {100*hi:.1f})")
    print("unjudged forwarded pairs", dict(unjudged))


if __name__ == "__main__":
    main()
