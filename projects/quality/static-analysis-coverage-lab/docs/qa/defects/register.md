# 缺陷台账（DEF-001 ~ DEF-005）

> ⚠️ 本表为门禁输入：`gate.sh` 门禁 5/5 按表头「严重度」「状态」列解析，状态须为 Fixed / Accepted / Risk Accepted。
> 状态定义见 [测试计划 §7](../test-plan.md)：Open / Fixed / Accepted（基线接受）/ Risk Accepted（豁免）。
> 本项目的缺陷是**刻意保留的演示样本**；DEF-005 是唯一由人工审查发现、且工具未报的缺陷，已修复并以 TC-019 回归。

## 一、活跃台账

| ID | 标题 | 类型 | 严重度 | 位置 | 检出方式 | 状态 | 处置说明 |
|----|------|------|:------:|------|----------|:----:|----------|
| DEF-001 | 有符号 / 无符号比较（`int` 与 `size_t`） | code | P2 | `gw_parse_severity` 循环条件 | clang `-Wsign-compare` | Accepted | 演示保留，写入基线；建议循环变量改 `size_t` |
| DEF-002 | 浮点字面量隐式截断（`100.5` → `100`） | code | P3 | `gw_clamp_score` 的 `upper` | clang `-Wliteral-conversion` | Accepted | 演示保留；建议改整数常量或显式转换 |
| DEF-003 | 未使用变量 `legacy_mode` | code | P3 | `gw_risk_score` | clang `-Wunused-variable` + cppcheck `unreadVariable` | Accepted | 同一缺陷双工具检出；建议删除 |
| DEF-004 | 有符号左移溢出（`1 << 31`） | code | P2 | `gw_mask_bit` | clang `-Wshift-sign-overflow` + cppcheck `shiftTooManyBitsSigned` | Risk Accepted | 演示保留至 **2027-06-30**，见 `baseline/waivers.txt`；建议改 `1u << 31` |
| DEF-005 | `strlen` 前未检查 `NULL` | code | P1 | `gw_parse_severity` 首行 | **人工代码审查**（clang 与 cppcheck 均未报） | **Fixed** | 入口加 `if (line == NULL) return -1;`；回归用例 TC-019 |

## 二、DEF-005 详情（已修复）

| 项 | 内容 |
|----|------|
| 现象 | `gw_parse_severity(NULL)` 在 `strlen` 处崩溃（未定义行为） |
| 影响面 | `gw_parse_severity` 为公开接口，`gw_risk_score` 原样透传 `line` 且不校验 → 风险沿调用链扩散；同函数却校验了 `out == NULL`，防御标准不一致 |
| 工具为何漏报 | 编译器与 cppcheck 的规则集都不做跨函数的空指针来源分析；这是静态分析的典型盲区 |
| 修复 | 入口校验 `NULL` 并返回 `-1`（与"长度不足"同口径）；头文件注释同步 |
| 回归 | TC-019 先红（Segmentation fault）后绿；full 覆盖率保持 100%；变异测试保护：L20 `line == NULL` → `!=` 被杀（2026-12-05 修复 `mutate.py` 跳过行尾注释行后才生成；此前此处误记为已被杀，实际该变异体从未生成） |
| 复盘 | 初版以"仅空指针触发、用例未覆盖"为由保持 Open，且无批准人/到期日——触发条件不等于低风险，未测试不等于安全；P1 治理反而弱于 P2 的 DEF-004。退出准则因此新增第 5 条，并由 `gate.sh` 门禁 5/5 自动执行（QUAL-REQ-011）：本台账出现未处置缺陷即 GATE FAIL |
| 案例保留 | 检出方式仍记为人工审查：工具漏报的结论不随修复消失 |
| 关闭条件 | NULL 检查合入 + TC-019 通过 + `scripts/gate.sh` PASS ✅ |

## 三、处置统计

| 状态 | 数量 | 说明 |
|------|:----:|------|
| Open | 0 | — |
| Fixed | 1 | DEF-005（TC-019 回归） |
| Accepted（基线） | 3 | DEF-001 / 002 / 003 |
| Risk Accepted（豁免） | 1 | DEF-004（到期 2027-06-30） |

## 四、变更日志

| 日期 | 操作 | 内容 |
|------|------|------|
| 2026-12-03 | 初始化 | 登记 DEF-001~005；DEF-004 转 Risk Accepted；DEF-005 人工审查发现，状态 Open |
| 2026-12-04 | 修复 | DEF-005 Open → Fixed：入口 NULL 校验 + TC-019；复盘原"本期不修"理由不成立 |
| 2026-12-05 | 更正 | 「回归」一行的变异测试记录与事实不符（变异体当时未生成），已按实测结果更正 |
