#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 55 对锁定结果重建分析数据集。

输入：
- 03_施引/全文判断/最终判断_裁决后.csv
- BMC Medical Research Methodology/锁定复核/锁定结果.csv
- 02_筛选/纳入试验.csv
- 03_施引/题摘筛选/任务一/题摘筛选表.csv
- 03_施引/题摘筛选_补充/任务一/题摘筛选表.csv
- 03_施引/全文判断/分析数据_综述级.csv（旧元数据）
- 03_施引/全文判断/协变量_试验级.csv

输出到 03_施引/全文判断/_锁定后/：
- 最终判断_锁定后.csv
- 分析数据_试验级.csv
- 分析数据_综述级.csv
- 协变量_试验级.csv（复制）
"""
import csv
import datetime as dt
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path("/Volumes/My PSSD/顶刊随机试验后的冗余荟萃_元研究")
O = ROOT / "03_施引/全文判断"
OUT = O / "_锁定后"
OUT.mkdir(exist_ok=True)
LOCK = ROOT / "BMC Medical Research Methodology/锁定复核/锁定结果.csv"


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


judg = load_csv(O / "最终判断_裁决后.csv")
lock = {r["pair_id"]: r for r in load_csv(LOCK)}
trials = {r["pmid"]: r for r in load_csv(ROOT / "02_筛选/纳入试验.csv")}
rv_old = {(r["record_id"], r["index_pmid"]): r for r in load_csv(O / "分析数据_综述级.csv")}
meta = {}
for folder in ("题摘筛选/任务一", "题摘筛选_补充/任务一"):
    path = ROOT / "03_施引" / folder / "题摘筛选表.csv"
    if not path.exists():
        continue
    for r in load_csv(path):
        meta.setdefault(r["record_id"], r)

new_judg = []
for r in judg:
    d = r["decision"]
    if r["pair_id"] in lock:
        lr = lock[r["pair_id"]]
        if lr["锁定状态"] == "锁定":
            d = lr["锁定判定"]
        elif lr["锁定状态"] == "未解决":
            d = "不确定"
    x = dict(r)
    x["decision"] = d
    new_judg.append(x)

with open(OUT / "最终判断_锁定后.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(new_judg[0]))
    w.writeheader()
    w.writerows(new_judg)

# Start from the old used-pair table and apply only the lock changes.
leaves = {(r["record_id"], r["试验PMID"]) for r in lock.values()
          if r["锁定状态"] == "锁定" and r["现裁决"] == "使用" and r["锁定判定"] == "未使用"}
enters = [r for r in lock.values()
          if r["锁定状态"] == "锁定" and r["现裁决"] != "使用" and r["锁定判定"] == "使用"]
for r in lock.values():
    if r["锁定状态"] == "未解决" and r["现裁决"] == "使用":
        leaves.add((r["record_id"], r["试验PMID"]))

rv = []
for r in load_csv(O / "分析数据_综述级.csv"):
    if (r["record_id"], r["index_pmid"]) in leaves:
        continue
    rv.append(dict(r))

missing_date = []
for r in enters:
    rid, t = r["record_id"], r["试验PMID"]
    m = meta.get(rid, {})
    old = rv_old.get((rid, t), {})
    ds = (m.get("first_online_date") or old.get("first_online_date") or "").strip()
    if not ds:
        missing_date.append(r["pair_id"])
        continue
    rv.append({
        "citing_pmid": old.get("citing_pmid", ""),
        "journal": old.get("journal") or m.get("journal", ""),
        "first_online_date": ds,
        "doi": old.get("doi") or m.get("doi", ""),
        "nma": old.get("nma", ""), "ipd": old.get("ipd", ""),
        "update": old.get("update", ""), "registry": old.get("registry", ""),
        "title": (old.get("title") or m.get("title") or "")[:200],
        "record_id": rid, "index_pmid": t, "loc": "锁定后",
    })

used = defaultdict(dict)
for r in rv:
    t, rid = r["index_pmid"], r["record_id"]
    if t not in trials or not r.get("first_online_date"):
        continue
    d0 = dt.date.fromisoformat(trials[t]["index_date"][:10])
    d1 = dt.date.fromisoformat(r["first_online_date"][:10])
    day = (d1 - d0).days
    if 0 <= day <= 365:
        used[t][rid] = day


trial_rows = []
for pmid, t in trials.items():
    days = used.get(pmid, {})
    trial_rows.append({
        "index_pmid": pmid, "cohort": t["cohort"], "journal": t["journal"],
        "index_date": t["index_date"], "n_eligible": len(days),
        "first_day": min(days.values()) if days else "",
        "censored": 0 if days else 365,
    })

with open(OUT / "分析数据_试验级.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(trial_rows[0]))
    w.writeheader()
    w.writerows(trial_rows)
with open(OUT / "分析数据_综述级.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rv[0]))
    w.writeheader()
    w.writerows(rv)
shutil.copy2(O / "协变量_试验级.csv", OUT / "协变量_试验级.csv")

print("used pairs", len(rv), "distinct reviews", len({r["record_id"] for r in rv}))
print("missing date", len(missing_date), missing_date[:10])
for co in ("2019", "2024"):
    sub = [r for r in trial_rows if r["cohort"] == co]
    n = sum(1 for r in sub if int(r["n_eligible"]) > 0)
    print(co, f"{n}/{len(sub)}", f"{100*n/len(sub):.1f}%")

