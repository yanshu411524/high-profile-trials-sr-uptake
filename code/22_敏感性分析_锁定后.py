#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""22_敏感性分析.py：生成方案9.4的可行敏感性分析数据集
S0 不确定改判为使用（上界）；S1 每试验每综述族只算1篇（题名规范化聚类）；
S2 全文不可得但摘要提示纳入的记录计入；S5 仅OpenAlex来源记录。
输出 分析数据_试验级_S*.csv 供 18b_敏感性统计.R 使用。"""
import csv, os, re, json, collections, datetime as dt, openpyxl
B = os.path.dirname(os.path.abspath(__file__)) + "/"
O = B + "全文判断/_锁定后/"
D = lambda s: dt.date.fromisoformat(str(s)[:10])
tr = {r["pmid"]: r for r in csv.DictReader(open(B + "../02_筛选/纳入试验.csv", encoding="utf-8-sig"))}
meta = {}
for p in ["题摘筛选/任务一", "题摘筛选_补充/任务一"]:
    for r in csv.DictReader(open(B + p + "/题摘筛选表.csv", encoding="utf-8-sig")):
        meta[r["record_id"]] = r
_JF = O + next(n for n in ("最终判断_锁定后.csv", "最终判断_裁决后.csv", "最终判断_含补判.csv", "最终判断.csv") if os.path.exists(O + n))
_VD = json.load(open(O + "补判_核实日期.json")) if os.path.exists(O + "补判_核实日期.json") else {}
for _rid, _d in _VD.items():
    if _rid in meta:
        meta[_rid] = dict(meta[_rid], first_online_date=_d)
judg = list(csv.DictReader(open(_JF, encoding="utf-8-sig")))
src = {r["record_id"]: r["sources"] for r in csv.DictReader(open(B + "施引记录.csv", encoding="utf-8-sig"))}
info = json.load(open(O + "_索引试验信息.json"))

def window_pairs(rid):
    """返回该记录在窗口内的 index_pmid 列表"""
    mm = meta.get(rid)
    if not mm: return []
    fod = mm.get("first_online_date", "")
    if not fod: return []
    out = []
    for p in re.split(r"[;|]", mm["index_pmids"]):
        p = p.strip()
        if p in tr and 0 <= (D(fod) - D(tr[p]["index_date"])).days <= 365:
            out.append(p)
    return out

def trial_table(pairs):
    """pairs: list of (index_pmid, record_id, first_online_date)"""
    by = collections.defaultdict(list)
    for p, rid, fod in pairs:
        by[p].append((rid, fod))
    rows = []
    for p, t in tr.items():
        its = by.get(p, [])
        fam = {}
        for rid, fod in its:
            title = (meta.get(rid, {}).get("title") or "").lower()
            key = re.sub(r"[^a-z0-9]+", "", re.sub(r"\b(updat\w*|revis\w*|second|new)\b", " ", title))[:50]
            if key not in fam or (fod and fod < fam[key][1]):
                fam[key] = (rid, fod)
        days = [(D(fod) - D(t["index_date"])).days for _, fod in fam.values() if fod]
        rows.append(dict(index_pmid=p, cohort=t["cohort"], journal=t["journal"],
                         index_date=t["index_date"], n_eligible=len(fam),
                         first_day=min(days) if days else "", censored=365 if not days else 0))
    return rows

def dump(rows, name):
    with open(O + name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(name, len(rows))

# 基础合格对（使用）
base = [(r["index_pmid"], r["record_id"], (meta.get(r["record_id"], {}).get("first_online_date") or ""))
        for r in judg if r["decision"] == "使用"]
dump(trial_table(base), "分析数据_试验级_S1.csv")  # 注意：S1其实是去重版；主分析用未去重

# S0: 不确定也算使用
s0 = base + [(r["index_pmid"], r["record_id"], (meta.get(r["record_id"], {}).get("first_online_date") or ""))
             for r in judg if r["decision"] == "不确定"]
dump(trial_table(s0), "分析数据_试验级_S0.csv")

# S5: 仅 openalex 来源
s5 = [(p, rid, fod) for p, rid, fod in base if "openalex" in src.get(rid, "")]
dump(trial_table(s5), "分析数据_试验级_S5.csv")

# S2: 全文不可得记录，摘要含试验姓+年份 -> 计入
ws = openpyxl.load_workbook(B + "题摘筛选/全文获取清单_双方纳入.xlsx").active
unf = [str(r[1]) for r in ws.iter_rows(min_row=2, values_only=True) if r[9] == "未获取"]
s2extra = []
for rid in unf:
    mm = meta.get(rid)
    if not mm: continue
    abst = (mm.get("abstract") or "").lower()
    if len(abst) < 50: continue
    for p in window_pairs(rid):
        sur = (info.get(p, {}).get("surname") or "").lower()
        yr = str(tr[p]["index_date"])[:4]
        if len(sur) >= 3 and re.search(r"\b" + re.escape(sur) + r"\b", abst) and yr in abst:
            s2extra.append((p, rid, mm.get("first_online_date", "")))
print("S2 摘要提示纳入的不可得记录对", len(s2extra))
dump(trial_table(base + s2extra), "分析数据_试验级_S2.csv")
