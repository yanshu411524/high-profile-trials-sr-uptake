#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总 56 对锁定复核。

用法：
1. 冯磊、姚奎各自填完 冯磊_复核表.xlsx / 姚奎_复核表.xlsx 的「你的最终判定」和「你的依据」。
2. 运行本脚本第一遍：把两人的判定填入 陈利平_裁决表.xlsx，并标出「是否一致=否」的行。
3. 陈利平只填「陈利平最终裁决」和「裁决依据」中「是否一致=否」的行。
4. 再运行本脚本：生成 锁定结果.csv、锁定汇总.txt，并预览锁定后的主比例。

规则：
- 两人都 使用 → 锁定使用；两人都 未使用 → 锁定未使用；两人都 不确定 → 未解决。
- 一人 使用、一人 未使用（或一人不确定）→ 陈利平裁决；裁决为 使用/未使用 → 锁定；不确定 → 未解决。
- 未填全 → 不锁定，汇总里标出。
"""
import csv
import math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path("/Volumes/My PSSD/顶刊随机试验后的冗余荟萃_元研究")
O = ROOT / "03_施引/全文判断"
OUT = ROOT / "BMC Medical Research Methodology/锁定复核"


def read_reviewer(fn):
    wb = load_workbook(OUT / fn, data_only=True)
    ws = wb["56对复核"]
    out = {}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if not row[2]:
            continue
        out[str(row[2])] = {
            "影响": row[1] or "", "试验PMID": str(row[3] or ""), "队列": row[4] or "",
            "现裁决": row[16] or "", "决策": (row[17] or "").strip(),
            "依据": (row[18] or "").strip(),
        }
    return out


def read_lc():
    path = OUT / "陈利平_裁决表.xlsx"
    if not path.exists():
        return {}
    wb = load_workbook(path, data_only=True)
    ws = wb["裁决表"]
    out = {}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if not row[2]:
            continue
        out[str(row[2])] = {
            "冯": (row[10] or "").strip(), "姚": (row[11] or "").strip(),
            "一致": (row[12] or "").strip(), "裁决": (row[13] or "").strip(),
            "依据": (row[14] or "").strip(),
        }
    return out


def populate_lc(feng, yao):
    path = OUT / "陈利平_裁决表.xlsx"
    wb = load_workbook(path)
    ws = wb["裁决表"]
    for row in ws.iter_rows(min_row=4):
        pid = row[2].value
        if not pid:
            continue
        pid = str(pid)
        f = feng.get(pid, {}).get("决策", "")
        y = yao.get(pid, {}).get("决策", "")
        old_f, old_y = row[10].value or "", row[11].value or ""
        old_agree = row[12].value or ""
        old_lc = row[13].value or ""
        row[10].value = f
        row[11].value = y
        if f and y and f != y and (f != old_f or y != old_y):
            # 两人判定变了且仍分歧：清空旧裁决，强制重裁
            row[13].value = ""
            row[14].value = ""
        if f and y:
            agree = "是" if f == y else "否"
            row[12].value = agree
            # 一致行自动预填；从一致变为分歧时清空裁决，强制重裁
            if agree == "是":
                row[13].value = f
            elif old_agree == "是" and old_lc:
                row[13].value = ""
                row[14].value = ""
        else:
            row[12].value = "未填全"
    wb.save(path)


def load_base():
    with open(OUT / "56对_基础表.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_meta_dates():
    out = {}
    for folder in ("题摘筛选/任务一", "题摘筛选_补充/任务一"):
        path = ROOT / "03_施引" / folder / "题摘筛选表.csv"
        if not path.exists():
            continue
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                out[r["record_id"]] = r.get("first_online_date", "")
    return out


def main():
    feng = read_reviewer("冯磊_复核表.xlsx")
    yao = read_reviewer("姚奎_复核表.xlsx")
    populate_lc(feng, yao)
    lc = read_lc()
    base = load_base()

    results = []
    for r in base:
        pid = r["pair_id"]
        f = feng.get(pid, {}).get("决策", "")
        y = yao.get(pid, {}).get("决策", "")
        c = lc.get(pid, {}).get("裁决", "")
        if not f or not y:
            status, dec = "未填全", ""
        elif f == y and f in ("使用", "未使用"):
            status, dec = "锁定", f
        elif f == y and f == "不确定":
            status, dec = "未解决", "不确定"
        elif f != y:
            if c in ("使用", "未使用"):
                status, dec = "锁定", c
            elif c == "不确定":
                status, dec = "未解决", "不确定"
            else:
                status, dec = "待陈利平裁决", ""
        else:
            status, dec = "未解决", "不确定"
        results.append({
            "序号": r["序号"], "影响": r["影响"], "pair_id": pid,
            "试验PMID": r["试验PMID"], "队列": r["队列"], "现裁决": r["现裁决"],
            "冯磊": f, "姚奎": y, "是否一致": "是" if f and y and f == y else ("否" if f and y else "未填全"),
            "陈利平": c, "锁定状态": status, "锁定判定": dec,
            "冯磊依据": feng.get(pid, {}).get("依据", ""),
            "姚奎依据": yao.get(pid, {}).get("依据", ""),
            "陈利平依据": lc.get(pid, {}).get("依据", ""),
            "record_id": r["record_id"], "pair_day": r["pair_day"], "现篇数": r["现篇数"],
        })

    fields = list(results[0].keys())
    with open(OUT / "锁定结果.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(results)

    counts = Counter(r["锁定状态"] for r in results)
    print("counts", dict(counts))
    print("locked used", sum(1 for r in results if r["锁定状态"] == "锁定" and r["锁定判定"] == "使用"))
    print("locked not used", sum(1 for r in results if r["锁定状态"] == "锁定" and r["锁定判定"] == "未使用"))
    pending = [r for r in results if r["锁定状态"] == "待陈利平裁决"]
    if pending:
        print("pending adjudication:", len(pending))
        for r in pending:
            print("  ", r["pair_id"], r["冯磊"], "/", r["姚奎"])

    # ---- preview the main proportion after the locks ----
    meta = load_meta_dates()
    trials = {r["pmid"]: r for r in csv.DictReader(open(ROOT / "02_筛选/纳入试验.csv", encoding="utf-8-sig"))}
    trial = {r["index_pmid"]: r for r in csv.DictReader(open(O / "分析数据_试验级.csv", encoding="utf-8-sig"))}
    rv = list(csv.DictReader(open(O / "分析数据_综述级.csv", encoding="utf-8-sig")))
    used = defaultdict(set)
    for x in rv:
        used[x["index_pmid"]].add(x["record_id"])
    old_has = {t: 1 if int(trial[t]["n_eligible"]) > 0 else 0 for t in trial}
    changes = []
    for r in results:
        if r["锁定状态"] != "锁定" or r["锁定判定"] == r["现裁决"]:
            continue
        t, rid = r["试验PMID"], r["record_id"]
        if r["现裁决"] == "使用":
            used[t].discard(rid)
            changes.append((r["pair_id"], t, r["队列"], "移除", r["现裁决"], r["锁定判定"]))
        elif r["锁定判定"] == "使用":
            d0 = date.fromisoformat(trials[t]["index_date"][:10])
            ds = meta.get(rid, "")
            ok = False
            if ds:
                try:
                    d1 = date.fromisoformat(ds[:10])
                    ok = 0 <= (d1 - d0).days <= 365
                except Exception:
                    ok = False
            if ok:
                used[t].add(rid)
                changes.append((r["pair_id"], t, r["队列"], "加入", r["现裁决"], r["锁定判定"]))

    rows_out = []
    for co in ("2019", "2024"):
        ids = [t for t in trial if trial[t]["cohort"] == co]
        n = sum(1 for t in ids if used.get(t))
        rows_out.append((co, n, len(ids), n / len(ids)))
    p0, p1 = rows_out[0][3], rows_out[1][3]
    rd = p1 - p0
    se = math.sqrt(p1 * (1 - p1) / rows_out[1][2] + p0 * (1 - p0) / rows_out[0][2])

    lines = ["56 对锁定汇总", "=" * 40, f"总行数: {len(results)}"]
    for k, v in sorted(counts.items()):
        lines.append(f"{k}: {v}")
    lines.append(f"锁定为使用: {sum(1 for r in results if r['锁定状态'] == '锁定' and r['锁定判定'] == '使用')}")
    lines.append(f"锁定为未使用: {sum(1 for r in results if r['锁定状态'] == '锁定' and r['锁定判定'] == '未使用')}")
    lines.append("")
    lines.append("改变使用集合的锁定对:")
    if changes:
        for x in changes:
            lines.append(f"  {x[0]}  试验{x[1]}  队列{x[2]}  {x[3]}  {x[4]} -> {x[5]}")
    else:
        lines.append("  （无）")
    lines.append("")
    lines.append("试验级 enter/leave:")
    any_change = False
    for t in trial:
        new_has = 1 if used.get(t) else 0
        if old_has[t] != new_has:
            any_change = True
            lines.append(f"  {t}  队列{trial[t]['cohort']}  {old_has[t]} -> {new_has}")
    if not any_change:
        lines.append("  （无）")
    lines.append("")
    lines.append("锁定后主比例预览:")
    for co, n, N, p in rows_out:
        lines.append(f"  {co}: {n}/{N} ({100 * p:.1f}%)")
    lines.append(f"  2024 - 2019: {100 * rd:.1f} 个百分点 (Wald {100 * (rd - 1.96 * se):.1f} to {100 * (rd + 1.96 * se):.1f})")
    lines.append("")
    lines.append("对照：10 日 159/342 (46.5%) vs 199/344 (57.8%), RD 11.4 (3.9-18.8)")
    lines.append("对照：12 日主比例 159/342 vs 197/344 (57.3%), RD 10.8 (3.3-18.2)")
    lines.append("")
    if counts.get("待陈利平裁决"):
        lines.append("还有待裁决行：先填 陈利平_裁决表.xlsx 的「陈利平最终裁决」，再运行本脚本。")
    if counts.get("未填全"):
        lines.append("还有未填全的复核行：先让冯磊、姚奎填完 R 列「你的最终判定」。")
    (OUT / "锁定汇总.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()


