# 第一题　企业经营分析

课程期末考核第一题（50 分）。用 2019—2024 年企业合成教学数据，把七份原表整理成一张企业年度表，计算四项经营指标，并比较不同资料截止日对样本范围与分析结论的影响。

## 数据来源

课程提供的七份**合成教学数据**（非真实企业数据），仅留在本地 `data/`，不入仓库、不入提交压缩包。七个文件与字段含义见 `data/README.md` 与 Notebook 文末《列名速查》。

| 文件 | 内容 |
|---|---|
| `financial_batch_1.csv`、`financial_batch_2.xlsx` | 两批财报来源副本，2019—2024 年度 |
| `entity_crosswalk.csv` | 企业代码与统一企业编号的有效期对照 |
| `enterprise_registry.csv` | 企业登记记录版本 |
| `enterprise_profile_history.xlsx` | 带有效期的行业、区县、企业类型 |
| `key_enterprise_history.xlsx` | 重点企业名录年度记录 |
| `financial_indicators.csv` | 已公布财务指标，含计算 ROE 所引用的前档报告编号 |

## 环境

| 项 | 版本 |
|---|---|
| Python | 3.14.6（`D:\Anaconda\python.exe`） |
| pandas | 3.0.3 |
| numpy | 2.4.6 |
| openpyxl | 3.1.5 |
| matplotlib | 3.11.0 |
| Jupyter | notebook/ipykernel 6.31.0、nbconvert 7.17.1 |

## 运行入口

在本目录（与 `data/` 同级）启动，Notebook 使用相对路径读 `data/`：

```bash
# 方式一：交互式
jupyter lab 第一题-企业经营分析.ipynb

# 方式二：无界面执行并保留全部输出
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=1800 第一题-企业经营分析.ipynb
```

## 复现步骤

1. 把课程提供的七份原表放进 `data/`（文件名见 `data/README.md`），确认共 7 个数据文件。
2. 在本目录执行上面的运行入口命令，从头顺序运行。
3. 核对五个锚点：财表**原始业务行 6992**（3325 + 3667）；按题面顺序处理后**业务行 6980**（剔除失衡 12 条）；会计恒等式三项非空 **6980**；同号副本组 **1758**（尾差等价 1718、实质冲突 **40**）；`supersedes` 修订 **161** 条。
   > 口径提示：若先判恒等式、再处理负值，会得到「三项非空 6986、超限 18」。题面的顺序是先把负值记为缺失、再判「三项均有值」，因此本项目的数是 6980 / 12；两组数字在 Notebook 第 2 小题并列打印，差异来源也写明。
4. 检查 `outputs/` 生成合格企业年度表、11 张统计汇总表（`sum_*.csv`）、两张对比简表（`tab_q8_*.csv`）、案例表与 5 张统计图；`reports/report.html` 可用浏览器直接打开，图资源在 `reports/assets/`；`logs/run-baseline.log` 末尾无 Traceback。
5. 运行 `python scripts/check_consistency.py`，退出码应为 0（校验面板指标、`outputs/` 产物齐全、HTML 报告数值与汇总表一致）。
6. 运行 `python scripts/spot_check.py`，按输出对照 `notes/review-log.md` 的第 8、13、17、22 项填写抽查结论。

## 目录

| 路径 | 内容 |
|---|---|
| `第一题-企业经营分析.ipynb` | 全部代码与实际运行输出（第 1—8 小题） |
| `CODEBUDDY.md` | 项目规则（三部分十三项，按课程模板） |
| `notes/` | 任务说明书、执行计划、AI 交互记录、人工核对记录、迭代经验 |
| `notes/task-brief.md` | 第 2 小题五栏任务说明书 |
| `outputs/` | 合格企业年度表、统计汇总表、指定案例表、统计图（仅此四类） |
| `reports/report.html` | 第 8 小题独立中文分析报告（含自身样式与本地图资源） |
| `scripts/check_consistency.py` | 只读校验脚本 |
| `scripts/spot_check.py` | 人工抽查辅助（第 8、13、17、22 项打印原表证据，只读） |
| `logs/` | 运行日志 |

## 本人与 AI 的分工

- **AI**：清洗与连接代码、指标计算、统计表与图、作答文字初稿、HTML 报告生成、提交。
- **本人**：确定口径取舍；判定 AI 是否读懂项目规则（`notes/ai-log.md`）；预记并核对验证栏数字；回查原表核对关键数值（`notes/review-log.md`）；重启内核复跑；核对 HTML 报告与 Notebook 一致。

> 本项目的结论仅适用于这套合成教学数据，不用于解释真实企业经营状况，也不构成因果判断。
