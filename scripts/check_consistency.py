# -*- coding: utf-8 -*-
"""只读一致性校验：用 outputs/ 里的合格面板重算指标，与表中存的值比对。

用法（在项目根目录）：python scripts/check_consistency.py
退出码 0 = 全部通过；1 = 有不一致。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "outputs" / "enterprise_year_panel.csv"
CASE = ROOT / "outputs" / "case_roe_dual_version.csv"
TOL = 1e-9

fails = []


def check(name, ok, detail=""):
    print(("  [通过] " if ok else "  [失败] ") + name + (f" —— {detail}" if detail else ""))
    if not ok:
        fails.append(name)


print(f"读取 {PANEL.name}")
if not PANEL.is_file():
    print("  文件不存在，先运行 Notebook 生成 outputs/")
    sys.exit(1)
df = pd.read_csv(PANEL, encoding="utf-8-sig")

print(f"面板：{len(df)} 行 × {df.shape[1]} 列，企业 {df['firm_id'].nunique()} 家")

check("企业年度键唯一", not df.duplicated(["firm_id", "report_year"]).any())
check("报告年度范围 2019–2024", set(df["report_year"].unique()) == set(range(2019, 2025)),
      str(sorted(df["report_year"].unique())))

# 利润率
rec = np.where(df["revenue"] > 0, df["net_profit"] / df["revenue"], np.nan)
check("利润率 = 净利润 ÷ 营业收入", np.allclose(df["margin"], rec, rtol=0, atol=TOL, equal_nan=True))

# 资产负债率
rec = np.where(df["assets"] > 0, df["liabilities"] / df["assets"], np.nan)
check("资产负债率 = 负债 ÷ 资产", np.allclose(df["debt_ratio"], rec, rtol=0, atol=TOL, equal_nan=True))

# 人均营业收入
rec = np.where(df["employees"] > 0, df["revenue"] / df["employees"], np.nan)
check("人均营业收入 = 营业收入 ÷ 员工数",
      np.allclose(df["rev_per_emp"], rec, rtol=0, atol=TOL, equal_nan=True))

# 同比增长率：题面顺序是「先算指标、再统一剔除」，故同比按剔除前的面板计算。
# 这里校验两件事：①与表中 prev_revenue 内部一致；②若相邻上一年度记录仍在面板中，prev_revenue 等于其营业收入。
rec = np.where(df["prev_revenue"] > 0, df["revenue"] / df["prev_revenue"] - 1, np.nan)
check("营业收入同比 = 本年 ÷ prev_revenue − 1",
      np.allclose(df["yoy"], rec, rtol=0, atol=TOL, equal_nan=True))

prev_map = df.set_index(["firm_id", "report_year"])["revenue"]
missing_prev = 0
bad_prev = 0
for _, r in df.iterrows():
    key = (r["firm_id"], r["report_year"] - 1)
    if key not in prev_map.index:
        missing_prev += 1
        continue
    v = prev_map.loc[key]
    if pd.isna(v) and pd.isna(r["prev_revenue"]):
        continue          # 上年记录存在但营业收入缺失，prev_revenue 合理为缺失
    if pd.isna(v) or pd.isna(r["prev_revenue"]) or abs(r["prev_revenue"] - v) > TOL:
        bad_prev += 1
check("相邻上一年度仍在面板时，prev_revenue 取其营业收入", bad_prev == 0, f"不一致 {bad_prev} 条")
print(f"  [说明] 有 {missing_prev} 条记录的相邻上一年度记录不在面板中（含被剔除的 3 条），"
      f"其同比仍按剔除前口径保留，未重算。")

# 面板上不应留下被剔除的记录：资产负债率与原表不一致的必须已剔除
both = df["debt_ratio"].notna() & df["asset_liability_ratio"].notna()
over = (df.loc[both, "debt_ratio"] - df.loc[both, "asset_liability_ratio"]).abs() > 1e-8
check("面板内无资产负债率超 1e-8 的记录", not over.any(), f"命中 {int(over.sum())} 条")

# 重点身份取值
check("重点身份取值只含 是/否/未知", set(df["is_key"].dropna().unique()) <= {"是", "否", "未知"},
      str(sorted(df["is_key"].dropna().unique())))

# 案例表
print(f"读取 {CASE.name}")
if CASE.is_file():
    case = pd.read_csv(CASE, encoding="utf-8-sig")
    check("案例表含 11 个字段", len(case) == 11, f"{len(case)} 行")
    need = {"本年报告", "重算值一 = 净利润 ÷ 平均权益", "重算值二 = 净利润 ÷ 平均权益", "差额（值二 − 值一）"}
    check("案例表字段齐全", need <= set(case["项"]))
else:
    check("案例表存在", False)

print()
if fails:
    print(f"共 {len(fails)} 项未通过：" + "、".join(fails))
    sys.exit(1)
print("全部检查通过。")
sys.exit(0)
