#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用两份人工重判和分歧裁决表生成分析用判断。

双方决定相同：采用该决定。
一边为「使用」、另一边不是：采用分歧裁决表的最终判断。
其余不一致（两边都不是「使用」）：不记为使用；任一边为「窗口外」则记窗口外。

不改 最终判断.csv 和 最终判断_含补判.csv。
"""
import csv, json, os, shutil, datetime as dt
from collections import Counter, defaultdict
from openpyxl import load_workbook

B = os.path.dirname(os.path.abspath(__file__)) + "/"
O = B + "全文判断/"
D = lambda s: dt.date.fromisoformat(str(s)[:10])


def sheet(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    head = rows[0]
    return [{head[i]: r[i] for i in range(len(head))} for r in rows[1:] if r[1] or r[2] or r[3]]


def clean(v):
    return ("" if v is None else str(v)).strip()


def as_date(v):
    s = clean(v)[:10]
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


a = {r["pair_id"]: r for r in sheet(O + "人工重判/任务一/人工重判_任务一.xlsx")}
b = {r["pair_id"]: r for r in sheet(O + "人工重判/任务二/人工重判_任务二.xlsx")}
adj = {r["pair_id"]: r for r in sheet(O + "人工重判/分歧裁决/分歧裁决.xlsx")}
base = list(csv.DictReader(open(O + "最终判断_含补判.csv", encoding="utf-8-sig")))
verified = json.load(open(O + "补判_核实日期.json")) if os.path.exists(O + "补判_核实日期.json") else {}

out = []
problems = []
for r in base:
    pid = r["pair_id"]
    d1, d2 = clean(a[pid]["是否使用索引试验数据"]), clean(b[pid]["是否使用索引试验数据"])
    if d1 == d2:
        decision, how = d1, "双方一致"
    elif pid in adj and "使用" in (d1, d2):
        decision, how = clean(adj[pid]["最终判断"]), "分歧裁决"
        if decision not in ("使用", "未使用", "不确定"):
            problems.append((pid, decision))
    elif "窗口外" in (d1, d2):
        decision, how = "窗口外", "双方均非使用"
    else:
        decision, how = "未使用", "双方均非使用"
    note = r["notes"]
    if how == "分歧裁决":
        note = clean(adj[pid]["裁决依据(表或图的编号、页码、原文标签)"])
    out.append(dict(pair_id=pid, record_id=r["record_id"], citing_pmid=r["citing_pmid"],
                    index_pmid=r["index_pmid"], decision=decision, loc=how, notes=note, source=how))

with open(O + "最终判断_裁决后.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print("裁决后", len(out), Counter(r["decision"] for r in out), Counter(r["source"] for r in out))
print("非法裁决", problems)

# 试验级。日期：重判表核实日期若落在 0–365 天则优先，其次补判核实日期，再次题录日期。
# 已知日期落在窗口外的「使用」不计入。
meta = {}
for folder in ("题摘筛选/任务一", "题摘筛选_补充/任务一"):
    for row in csv.DictReader(open(B + folder + "/题摘筛选表.csv", encoding="utf-8-sig")):
        meta[row["record_id"]] = row
trials = {r["pmid"]: r for r in csv.DictReader(open(B + "../02_筛选/纳入试验.csv", encoding="utf-8-sig"))}
old_rv = {}
rv_path = O + "分析数据_综述级.csv"
if os.path.exists(rv_path):
    for row in csv.DictReader(open(rv_path, encoding="utf-8-sig")):
        old_rv.setdefault(row["record_id"], row)

outside_used = []
missing_date = []
by_trial = defaultdict(list)
per_review = []
seen = {}
for r in out:
    if r["decision"] != "使用":
        continue
    pid = r["pair_id"]
    rid, pmid = r["record_id"], r["index_pmid"]
    index_date = D(trials[pmid]["index_date"])
    candidates = []
    for sheet_row in (a[pid], b[pid]):
        got = as_date(sheet_row.get("核实的综述首次在线日期(YYYY-MM-DD)"))
        if got:
            candidates.append(got)
    if rid in verified:
        got = as_date(verified[rid])
        if got:
            candidates.append(got)
    meta_date = as_date((meta.get(rid) or {}).get("first_online_date"))
    if meta_date:
        candidates.append(meta_date)
    in_window = [d for d in candidates if 0 <= (d - index_date).days <= 365]
    if candidates and not in_window:
        outside_used.append((pid, candidates[0].isoformat()))
        continue
    if not in_window:
        missing_date.append(pid)
        continue
    day = min((d - index_date).days for d in in_window)
    fod = min(in_window).isoformat()
    by_trial[pmid].append((rid, day, fod))
    if rid not in seen:
        old = old_rv.get(rid, {})
        mm = meta.get(rid, {})
        seen[rid] = dict(
            citing_pmid=r["citing_pmid"], journal=old.get("journal") or mm.get("journal", ""),
            first_online_date=fod, doi=old.get("doi") or mm.get("doi", ""),
            nma=old.get("nma", ""), ipd=old.get("ipd", ""), update=old.get("update", ""),
            registry=old.get("registry", ""), title=(old.get("title") or mm.get("title") or "")[:200],
        )
    per_review.append(dict(seen[rid], record_id=rid, index_pmid=pmid, loc=r["loc"]))

trial_rows = []
for pmid, t in trials.items():
    items = by_trial.get(pmid, [])
    days = [day for _, day, _ in items]
    trial_rows.append(dict(
        index_pmid=pmid, cohort=t["cohort"], journal=t["journal"], index_date=t["index_date"],
        n_eligible=len({rid for rid, _, _ in items}),
        first_day=min(days) if days else "", censored=0 if days else 365))

backup = O + "_裁决前/"
os.makedirs(backup, exist_ok=True)
for name, rows, fields in (
    ("分析数据_试验级.csv", trial_rows, list(trial_rows[0])),
    ("分析数据_综述级.csv", per_review, list(per_review[0])),
):
    dest = O + name
    if os.path.exists(dest) and not os.path.exists(backup + name):
        shutil.copy2(dest, backup + name)
    with open(dest, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

print("使用但对日期在窗口外", len(outside_used), "无日期", len(missing_date))
print("计入的使用对", sum(r["n_eligible"] for r in trial_rows), "独立综述", len(seen))
for co in ("2019", "2024"):
    sub = [r for r in trial_rows if r["cohort"] == co]
    hit = sum(r["n_eligible"] > 0 for r in sub)
    reviews = sum(r["n_eligible"] for r in sub)
    print(co, f"{hit}/{len(sub)}", f"reviews {reviews}", f"mean {reviews/len(sub):.2f}")
