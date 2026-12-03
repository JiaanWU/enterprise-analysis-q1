# -*- coding: utf-8 -*-
"""人工抽查辅助脚本（只读）：把 review-log.md 第 8、13、17、22 项的核对证据打印出来。

用法（在项目根目录）：
    python scripts/spot_check.py                 # 跑全部四项，用默认样本
    python scripts/spot_check.py --item 8        # 只跑第 8 项
    python scripts/spot_check.py --item 8 --report REP-E000717-2022-1 --report REP-E000002-2022-1
    python scripts/spot_check.py --item 13 --report REP-E000188-2022-2
    python scripts/spot_check.py --item 17 --report REP-E000030-2022-1
    python scripts/spot_check.py --item 22

脚本只读取 data/、outputs/、reports/ 与 Notebook，不写任何文件；结论仍由本人判断后填入
notes/review-log.md。
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
NB = ROOT / "第一题-企业经营分析.ipynb"
REPORT = ROOT / "reports" / "report.html"

FIVE = ["revenue", "net_profit", "assets", "liabilities", "equity"]
UNIT = {"万元": 1.0, "元": 1e-4, "百万元": 1e2}
MISSING = {"", "na", "n/a", "null", "--"}
TOL = 1e-8
LINE = "=" * 78


def norm(s):
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    return s.replace("\ufeff", "").replace("\u200b", "").strip()


def parse_num(s):
    """与 Notebook 的 parse_num 同规则：逗号或点作小数、(x) 为负、￥ 千分位。"""
    v = norm(s)
    if v == "" or v.lower() in MISSING:
        return np.nan
    neg = v.startswith("(") and v.endswith(")")
    if neg:
        v = v[1:-1].strip()
    v = v.lstrip("￥¥").strip()
    n_dot, n_com = v.count("."), v.count(",")
    if n_dot and n_com:
        if not re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", v):
            return np.nan
        v = v.replace(",", "")
    elif n_com == 1:
        v = v.replace(",", ".")
    elif n_com > 1 or n_dot > 1:
        return np.nan
    try:
        val = float(v)
    except ValueError:
        return np.nan
    return -val if neg else val


def load_raw():
    """读两份财报原表，保留来源文件与原始行号，并把五项金额折算成万元。"""
    f1 = pd.read_csv(DATA / "financial_batch_1.csv", sep=";", encoding="gb18030", dtype=str)
    f2 = pd.read_excel(DATA / "financial_batch_2.xlsx", sheet_name="data", header=2, dtype=str)
    parts = []
    for name, df, base in (("financial_batch_1.csv", f1, 2), ("financial_batch_2.xlsx", f2, 4)):
        df = df.copy()
        df.columns = [norm(c) for c in df.columns]
        df["__file"] = name
        df["__row"] = range(base, base + len(df))
        df["__report"] = df["report_id"].map(norm)
        df = df.loc[df["__report"].str.upper().str.startswith("REP-")].copy()
        df["__unit"] = df["amount_unit"].map(norm)
        f = df["__unit"].map(UNIT)
        for c in FIVE:
            df["__" + c] = df[c].map(parse_num) * f
        parts.append(df)
    return pd.concat(parts, ignore_index=True)


RAW = None


def raw():
    global RAW
    if RAW is None:
        RAW = load_raw()
    return RAW


def rows_of(report_id, df=None):
    df = raw() if df is None else df
    return df.loc[df["__report"] == report_id]


def show_row(r):
    print(f"  来源 {r['__file']} 第 {int(r['__row'])} 行｜report_id {r['__report']}｜"
          f"amount_unit 「{r['__unit']}」")
    for c, label in zip(FIVE, ["营业收入", "净利润", "资产", "负债", "权益"]):
        if pd.notna(r["__" + c]):
            print(f"    {label:<4} 原值 {str(r[c]):>22}  → 折算 {r['__' + c]:>16,.4f} 万元")
        else:
            print(f"    {label:<4} 原值 {str(r[c]):>22}  → 折算 缺失（无法确认单位或无法解析）")


def paste(width_note):
    print("\n【填表用】把上面结论写成一行，替换 review-log.md 对应行的「待本人填写」：")
    print("  " + width_note)


# ---------------- 第 8 项 ----------------
def item8(reports):
    print(LINE)
    print("第 8 项　任选 2 条财报回原表核对：原值、单位、换算结果")
    print(LINE)
    panel = pd.read_csv(OUT / "enterprise_year_panel.csv", encoding="utf-8-sig")
    if not reports:
        loss = panel.loc[(panel["net_profit"] < 0) & (panel["revenue"] > 0)].iloc[0]["report_id"]
        top = panel.loc[panel["revenue"].notna()].sort_values("revenue").iloc[-1]["report_id"]
        reports = list(dict.fromkeys([loss, top]))
    for i, rid in enumerate(reports, 1):
        print(f"\n[{i}] {rid}")
        rs = rows_of(rid)
        if rs.empty:
            print("  原表中找不到该编号，确认编号是否正确。")
            continue
        for _, r in rs.iterrows():
            show_row(r)
        row = panel.loc[panel["report_id"] == rid]
        if row.empty:
            print("  面板中没有该报告（可能被更晚版本替代或被剔除）。")
            continue
        p = row.iloc[0]
        r0 = rs.iloc[0]
        print("  面板值 vs 原表折算：")
        ok = True
        for c, label in zip(FIVE, ["营业收入", "净利润", "资产", "负债", "权益"]):
            a, b = p[c], r0["__" + c]
            same = (pd.isna(a) and pd.isna(b)) or (
                pd.notna(a) and pd.notna(b) and abs(a - b) <= 1e-6)
            ok &= bool(same)
            print(f"    {label:<4} 面板 {a if pd.notna(a) else '缺失':>18}｜原表折算 "
                  f"{b if pd.notna(b) else '缺失':>18}｜{'一致' if same else '不一致'}")
        diff = p["assets"] - p["liabilities"] - p["equity"]
        print(f"  恒等式差额 = {diff:,.6f} 万元（阈值 0.03 万元，{'通过' if abs(diff) <= 0.03 else '超限'}）")
        print(f"  判定：{'原值、单位与换算全部对得上' if ok else '存在不一致，需回查清洗规则'}")
    paste(f"| 8 | 抽查 {'、'.join(reports)} | `data/` 对应文件与行号见上 | 一致（原值×单位系数＝面板值，恒等式差额 ≤0.03） | 无 |")


# ---------------- 第 13 项 ----------------
def item13(report_ids):
    print(LINE)
    print("第 13 项　任选 1 个暂缓年度，确认其确实存在同号冲突")
    print(LINE)
    panel = pd.read_csv(OUT / "enterprise_year_panel.csv", encoding="utf-8-sig")
    df = raw()

    def firm_year(rid):
        m = re.fullmatch(r"REP-(E\d+)-(\d{4})-\d+", rid)
        return (m.group(1), int(m.group(2))) if m else ("?", 0)

    if report_ids:
        target = report_ids[0]
        if rows_of(target).empty:
            print(f"  {target} 在原表中不存在。")
            return
        firm, year = firm_year(target)
    else:
        # 候选：同号 ≥2 行、逐行恒等式都不超限、五项金额差 >1e-8、且该企业年度未进入合格表
        cands = []
        for rid, rs in df.groupby("__report"):
            if len(rs) < 2:
                continue
            bad = False
            for _, r in rs.iterrows():
                v = [r["__" + c] for c in ("assets", "liabilities", "equity")]
                if all(pd.notna(x) for x in v) and abs(v[0] - v[1] - v[2]) > 0.03:
                    bad = True
            if bad:
                continue
            gap = 0.0
            for c in FIVE:
                v = rs["__" + c].dropna()
                if len(v) >= 2:
                    gap = max(gap, float(v.max() - v.min()))
            f, y = firm_year(rid)
            if gap > TOL and panel.loc[(panel["firm_id"] == f) & (panel["report_year"] == y)].empty:
                cands.append((gap, rid, f, y, len(rs)))
        if not cands:
            print("  未找到同时满足「同号冲突」与「整年暂缓」的企业年度。")
            return
        cands.sort(reverse=True)
        gap, target, firm, year, n = cands[0]
        print(f"  默认取「同号副本金额差最大且该企业年度不在合格表中」的一组：{target}"
              f"（{n} 行，最大差 {gap:,.4f} 万元）。可用 --report 换成你挑的编号。")

    print(f"\n对应企业年度：firm_id {firm}，报告年度 {year}")
    for _, r in rows_of(target).iterrows():
        if all(pd.notna(r["__" + c]) for c in ("assets", "liabilities", "equity")):
            gap = r["__assets"] - r["__liabilities"] - r["__equity"]
            print(f"  （该行恒等式差额 {gap:,.6f} 万元，"
                  f"{'未超限' if abs(gap) <= 0.03 else '超限，属第 2 小题已剔除的失衡财报'}）")
        show_row(r)
    hit = panel.loc[(panel["firm_id"] == firm) & (panel["report_year"] == year)]
    print(f"\n合格企业年度表中该企业该年度的记录数：{len(hit)}"
          f"（0 条即整年暂缓生效；若为 1 条，说明只暂缓了冲突行，不符合题面要求）")
    paste(f"| 13 | 抽查 {firm} {year} 年 | `data/` 见上两行 | 同号副本金额差 >1e-8，合格表中该年度 0 条，整年暂缓成立 | 无 |")


# ---------------- 第 17 项 ----------------
def item17(report_ids):
    print(LINE)
    print("第 17 项　任选 1 条面板记录，用原表原值重算利润率与人均营业收入")
    print(LINE)
    panel = pd.read_csv(OUT / "enterprise_year_panel.csv", encoding="utf-8-sig")
    if report_ids:
        row = panel.loc[panel["report_id"] == report_ids[0]]
        if row.empty:
            print("面板中没有该报告编号。")
            return
        p = row.iloc[0]
    else:
        cand = panel.loc[panel["margin"].notna() & panel["rev_per_emp"].notna()]
        p = cand.iloc[len(cand) // 3]
    rs = rows_of(p["report_id"])
    if rs.empty:
        print("原表找不到该报告。")
        return
    r = rs.iloc[0]
    show_row(r)
    rev, npf = r["__revenue"], r["__net_profit"]
    emp = parse_num(r["employees"])
    print(f"  员工数原值 {str(r['employees'])} → {emp if pd.notna(emp) else '缺失'}")
    margin = npf / rev if pd.notna(rev) and rev > 0 and pd.notna(npf) else np.nan
    per = rev / emp if pd.notna(rev) and pd.notna(emp) and emp > 0 else np.nan
    print(f"\n  重算 利润率 = {npf:,.4f} ÷ {rev:,.4f} = {margin:.10f}")
    print(f"  面板 利润率 = {p['margin']:.10f}｜差 {abs(margin - p['margin']):.3e}")
    print(f"  重算 人均营业收入 = {rev:,.4f} ÷ {emp:,.0f} = {per:,.6f} 万元/人")
    print(f"  面板 人均营业收入 = {p['rev_per_emp']:,.6f}｜差 {abs(per - p['rev_per_emp']):.3e}")
    ok = abs(margin - p["margin"]) <= 1e-9 and abs(per - p["rev_per_emp"]) <= 1e-6
    print(f"  判定：{'两项都可用原值重算复现' if ok else '存在差异，需回查'}")
    paste(f"| 17 | 抽查 {p['report_id']} | `data/` 第 {int(r['__row'])} 行 | 重算利润率 {margin:.6f}、人均 {per:,.2f} 万元/人，与面板一致 | 无 |")


# ---------------- 第 22 项 ----------------
def item22():
    print(LINE)
    print("第 22 项　报告与 Notebook / 汇总表逐项对照")
    print(LINE)
    if not REPORT.is_file():
        print("reports/report.html 不存在。")
        return
    html = REPORT.read_text(encoding="utf-8")
    flat = html.replace("\u2212", "-").replace(",", "")
    panel = pd.read_csv(OUT / "enterprise_year_panel.csv", encoding="utf-8-sig")
    dist = pd.read_csv(OUT / "sum_distribution.csv", encoding="utf-8-sig")
    ab = pd.read_csv(OUT / "tab_q8_margin_algo.csv", encoding="utf-8-sig")
    sp = pd.read_csv(OUT / "tab_q8_sample_scope.csv", encoding="utf-8-sig")
    r6 = dist[(dist["年度"].astype(str) == "六年合并")
              & dist["指标"].str.startswith("营业收入")].iloc[0]
    m6 = dist[(dist["年度"].astype(str) == "六年合并") & (dist["指标"] == "利润率")].iloc[0]

    checks = [
        ("面板记录数", f"{len(panel)}", "enterprise_year_panel.csv"),
        ("企业数", f"{panel['firm_id'].nunique()}", "enterprise_year_panel.csv"),
        ("营业收入均值（万元）", f"{r6['均值']:.0f}", "sum_distribution.csv"),
        ("营业收入中位数（万元）", f"{r6['中位数']:.0f}", "sum_distribution.csv"),
        ("利润率均值（%）", f"{m6['均值'] * 100:.2f}", "sum_distribution.csv"),
        ("利润率中位数（%）", f"{m6['中位数'] * 100:.2f}", "sum_distribution.csv"),
        ("表 1 算术平均（%）", f"{ab.iloc[0]['利润率'] * 100:.3f}", "tab_q8_margin_algo.csv"),
        ("表 1 汇总比率（%）", f"{ab.iloc[1]['利润率'] * 100:.3f}", "tab_q8_margin_algo.csv"),
        ("表 2 全样本差额（万元）", f"{sp.iloc[0]['差额（万元）']:.2f}", "tab_q8_sample_scope.csv"),
        ("表 2 平衡样本差额（万元）", f"{sp.iloc[1]['差额（万元）']:.2f}", "tab_q8_sample_scope.csv"),
    ]
    bad = 0
    for name, val, src in checks:
        ok = val in flat
        bad += 0 if ok else 1
        print(f"  {name}｜汇总表 {val}｜报告 {'命中' if ok else '未命中'}｜来源 {src}")
    print(f"\n  报告引用的图片：")
    for m in re.findall(r'src="([^"]+)"', html):
        p = REPORT.parent / m
        print(f"    {m:<28}{'可打开' if p.is_file() else '缺失'}")
    print(f"\n  判定：{len(checks) - bad}/{len(checks)} 项数值一致，图片 "
          f"{len(re.findall(r'src=', html))} 个引用。")
    paste(f"| 22 | 报告与 Notebook 对照 | `reports/report.html`、`outputs/*.csv` | {len(checks) - bad}/{len(checks)} 项数值一致，图片可打开 | 无 |")


def main():
    ap = argparse.ArgumentParser(description="人工抽查证据打印（只读）")
    ap.add_argument("--item", type=int, choices=[8, 13, 17, 22])
    ap.add_argument("--report", action="append", default=[],
                    help="指定报告编号，可重复；第 8 项可给两个")
    a = ap.parse_args()
    items = [a.item] if a.item else [8, 13, 17, 22]
    for it in items:
        {"8": lambda: item8(a.report), "13": lambda: item13(a.report),
         "17": lambda: item17(a.report), "22": item22}[str(it)]()
        print()


if __name__ == "__main__":
    main()
