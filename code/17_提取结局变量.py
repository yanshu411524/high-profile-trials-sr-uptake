#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""17_提取结局变量.py：由 最终判断.csv 生成分析数据集
- 试验级：每个 index_pmid 的 cohort、journal、index_date、是否有合格综述、首篇天数、篇数
- 综述级(合格=使用)：journal、first_online_date、NMA/IPD、update、注册(PROSPERO等)、所在位置
自动提取项：NMA/IPD/update 用题名+摘要关键词；注册信息在全文里正则查；
无法自动提取的（纳入试验数、引用的既往综述及其试验、ICD-11、随机化人数、基金来源）留空待人工。"""
import csv, os, re, json, subprocess, datetime as dt, collections
import openpyxl, urllib.request, urllib.parse, time
B = os.path.dirname(os.path.abspath(__file__)) + "/"
O = B + "全文判断/"
F = B + "全文/"
D = lambda s: dt.date.fromisoformat(str(s)[:10])

tr = {r["pmid"]: r for r in csv.DictReader(open(B + "../02_筛选/纳入试验.csv", encoding="utf-8-sig"))}
meta = {}
for p in ["题摘筛选/任务一", "题摘筛选_补充/任务一"]:
    for r in csv.DictReader(open(B + p + "/题摘筛选表.csv", encoding="utf-8-sig")):
        meta[r["record_id"]] = r
_JF = O + next(n for n in ("最终判断_裁决后.csv", "最终判断_含补判.csv", "最终判断.csv") if os.path.exists(O + n))
_VD = json.load(open(O + "补判_核实日期.json")) if os.path.exists(O + "补判_核实日期.json") else {}
for _rid, _d in _VD.items():
    if _rid in meta:
        meta[_rid] = dict(meta[_rid], first_online_date=_d)
judg = list(csv.DictReader(open(_JF, encoding="utf-8-sig")))
savefn = {}
_ws = openpyxl.load_workbook(B + "题摘筛选/全文获取清单_双方纳入.xlsx").active
for _r in _ws.iter_rows(min_row=2, values_only=True):
    if _r[1]:
        import os as _os
        savefn[str(_r[1])] = _os.path.splitext(_os.path.basename(str(_r[10] or (_r[2] or _r[1]))))[0]
elig = [r for r in judg if r["decision"] == "使用"]

def fulltext(fn):
    for ext in (".pdf", ".xml"):
        p = F + fn + ext
        if os.path.exists(p): return p, ext
    p = F + "articles/" + fn + ".xml"
    return (p, ".xml") if os.path.exists(p) else (None, None)

def gettext(path, ext):
    if ext == ".pdf":
        return subprocess.run(["/opt/homebrew/bin/pdftotext", path, "-"], capture_output=True, text=True).stdout
    t = open(path, encoding="utf-8", errors="ignore").read()
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)

REG = re.compile(r"(PROSPERO|INPLASY|OSF|ISRCTN|CRD\s?\d{8,}|ChiCTR|DRKS|UMIN|ANZCTR|clinicaltrials\.gov|ChiLS|NL-OMON|Umin|JPRN|jRCT|ACTRN|ISRCTN)", re.I)
def registry(text):
    m = re.findall(r"PROSPERO[^.]{0,40}?(CRD\d{9,})|(CRD\d{9,})", text, re.I)
    flat = [x for tup in m for x in tup if x]
    if flat: return "PROSPERO:" + flat[0]
    for k in ("INPLASY", "OSF", "ChiCTR", "DRKS", "UMIN", "ANZCTR", "ACTRN", "JPRN", "jRCT", "ISRCTN"):
        if re.search(r"\b" + k + r"\b", text): return k
    return ""

cache = {}
per_review = []
for r in elig:
    rid = r["record_id"]
    if rid not in cache:
        mm = meta.get(rid, {})
        title = mm.get("title", "") or ""
        abst = mm.get("abstract", "") or ""
        tl = (title + " " + abst).lower()
        fn = savefn.get(rid, str(r["citing_pmid"] or rid))
        path, ext = fulltext(fn)
        reg = ""
        if path:
            reg = registry(gettext(path, ext)[:400000])
        cache[rid] = dict(
            citing_pmid=r["citing_pmid"], journal=mm.get("journal", ""),
            first_online_date=mm.get("first_online_date", ""), doi=mm.get("doi", ""),
            nma=int(bool(re.search(r"network meta", tl))),
            ipd=int(bool(re.search(r"individual (participant|patient) data", tl))),
            update=int(bool(re.search(r"\b(updat(ed|e)|revis(ed|ion)|Cochrane)\b", tl))),
            registry=reg, title=title[:200])
    d = dict(cache[rid]); d.update(record_id=rid, index_pmid=r["index_pmid"], loc=r["loc"])
    per_review.append(d)

# 试验级
tby = collections.defaultdict(list)
for r in elig:
    tby[r["index_pmid"]].append(r["record_id"])
trial_rows = []
for p, t in tr.items():
    ids = set(tby.get(p, []))
    days = []
    for rid in ids:
        fod = cache.get(rid, {}).get("first_online_date") or meta.get(rid, {}).get("first_online_date", "")
        if fod: days.append((D(fod) - D(t["index_date"])).days)
    trial_rows.append(dict(index_pmid=p, cohort=t["cohort"], journal=t["journal"],
                           index_date=t["index_date"], n_eligible=len(ids),
                           first_day=min(days) if days else "", censored=365 if not days else 0))

with open(O + "分析数据_试验级.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(trial_rows[0].keys())); w.writeheader(); w.writerows(trial_rows)
with open(O + "分析数据_综述级.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(per_review[0].keys()) if per_review else ["record_id"]); w.writeheader(); w.writerows(per_review)
print("合格对", len(elig), "合格综述行", len(per_review), "独立综述", len(cache), "试验", len(trial_rows))
print("有合格综述的试验", sum(1 for r in trial_rows if r["n_eligible"] > 0))
print(collections.Counter(r["registry"] != "" for r in per_review))
