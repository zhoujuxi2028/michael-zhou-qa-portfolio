# 用例索引（TC-001 ~ TC-021）

> 对应脚本：`tests/driver.c`（每条断言前有 `TC-0xx` 注释）
> 执行方式：`bash scripts/cover.sh full`（全量） / `bash scripts/cover.sh partial`（缺口演示）

## 一、功能与边界（TC-001 ~ TC-010）

| TC | 被测函数 | 输入 | 期望 | 覆盖点 | 关联需求 |
|----|----------|------|:----:|--------|----------|
| TC-001 | `gw_parse_severity` | `"CRI:malware"` | 5 | `CRI` 分支 + 遇 `:` 提前退出循环 | QUAL-REQ-002 |
| TC-002 | `gw_parse_severity` | `"WRN:url"` | 3 | `WRN` 分支 | QUAL-REQ-002 |
| TC-003 | `gw_parse_severity` | `"INF:info"` | 1 | `INF` 分支 | QUAL-REQ-002 |
| TC-004 | `gw_parse_severity` | `"DBG:x"` | 0 | 四种前缀均不命中的兜底 | QUAL-REQ-002 |
| TC-005 | `gw_parse_severity` | `"CR"` | -1 | `len < 3` 入参校验 | QUAL-REQ-002 |
| TC-006 | `gw_parse_severity` | `"INF"`（无冒号） | 1 | 循环走到 `scanned == len` 才结束 | QUAL-REQ-002 |
| TC-007 | `gw_clamp_score` | `42` | 42 | 正常区间 | QUAL-REQ-002 |
| TC-008 | `gw_clamp_score` | `-5` | 0 | 下界分支 | QUAL-REQ-002 |
| TC-009 | `gw_clamp_score` | `150` | 100 | 上界分支（同时暴露 DEF-002 截断） | QUAL-REQ-002 |
| TC-010 | `gw_mask_bit` | 无 | 符号位为 1 | 记录 DEF-004 的实现定义行为 | QUAL-REQ-003 |

## 二、结构覆盖（MC-DC，TC-011 ~ TC-014）

判定：`is_malware > 0 && is_url_blocked > 0 && is_dlp > 0`

| TC | C1 | C2 | C3 | 期望 | 独立性证据 |
|----|:--:|:--:|:--:|:----:|------------|
| TC-011 | T | T | T | 拦截 | 基线（其余三对都引用它） |
| TC-012 | F | T | T | 放行 | 只翻 C1 即改变结果 → C1 独立 |
| TC-013 | T | F | T | 放行 | 只翻 C2 即改变结果 → C2 独立 |
| TC-014 | T | T | F | 放行 | 只翻 C3 即改变结果 → C3 独立 |

三条件纯 `&&` 判定，MC-DC 最少 4 条（n+1）；穷举需要 8 条，属于组合覆盖，不是 MC-DC。

## 三、风险计分与异常入参（TC-015 ~ TC-021）

| TC | 被测函数 | 输入 | 期望 | 覆盖点 |
|----|----------|------|:----:|--------|
| TC-015 | `gw_risk_score` | `"WRN:x"` + 有效指针 | 0 | 正常路径 |
| TC-016 | `gw_risk_score` | 同 TC-015 | 输出值 60 | 级别 3 × 20 |
| TC-017 | `gw_risk_score` | `"WRN:x"` + `NULL` | -2 | 空输出指针保护 |
| TC-018 | `gw_risk_score` | `"CR"`（长度不足） | -1 | 非法行传播 |
| TC-019 | `gw_parse_severity` | `NULL` | -1 | 空输入指针保护（DEF-005 回归） |
| TC-020 | `gw_risk_score` | `"DBG:x"`（未知前缀）+ 有效指针 | 0 | 边界值 severity = 0（变异测试发现：L80 `<` → `<=` 曾存活） |
| TC-021 | `gw_risk_score` | 同 TC-020 | 输出值 0 | 级别 0 × 20 |

## 四、partial 模式说明

`--partial` 只执行 **TC-001 / 002 / 007 / 008 / 009 / 010 / 011**，故意缺 14 条：

- 缺 TC-003~006：级别解析的 INF / 未知 / 短行 / 无分隔符分支未覆盖
- 缺 TC-012~014：三对 MC-DC 独立性证据全部缺失 → MC-DC 0%
- 缺 TC-015~018：`gw_risk_score` 整个函数未调用
- 缺 TC-019：`NULL` 入口分支未覆盖
- 缺 TC-020~021：未知前缀经 `gw_risk_score` 的边界值（不影响覆盖率，影响变异杀伤率）

结果：行覆盖 62.71%、分支 53.57%、MC-DC 0%、函数覆盖 80%。缺口全部是**用例缺失**，不是代码不可达。
