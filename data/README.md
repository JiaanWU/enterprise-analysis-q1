# data/ 说明（不含数据）

本目录只保留这份说明，**七份原表不进仓库、不进提交压缩包**（见 `.gitignore` 与课程提交要求）。

## 需要放回的七份原表

把课程提供的下列文件原样复制到本目录（文件名与大小写须一致）：

| 文件名 | 说明 |
|---|---|
| `financial_batch_1.csv` | 第一批财报（GB18030、分号分隔） |
| `financial_batch_2.xlsx` | 第二批财报（`data` 工作表） |
| `entity_crosswalk.csv` | 企业代码对照（UTF-8、逗号分隔） |
| `enterprise_registry.csv` | 企业登记（GB18030、分号分隔） |
| `enterprise_profile_history.xlsx` | 企业属性历史（`data` 工作表） |
| `key_enterprise_history.xlsx` | 重点企业名录历史（`data` 工作表） |
| `financial_indicators.csv` | 财务指标（GB18030、分号分隔） |

## 放回后的校验

1. 七个文件名齐全，`ls data/` 应看到 7 个数据文件 + 本说明。
2. 运行 `第一题-企业经营分析.ipynb` 的第 1 个代码格，其断言会检查七个文件是否存在，缺失时直接报出缺哪个。
3. 顺序运行后，`outputs/` 应生成合格企业年度表与各汇总表；`logs/run-baseline.log` 末尾无 Traceback。

> 原始数据文件只读：本项目的任何代码都不写 `data/`。
