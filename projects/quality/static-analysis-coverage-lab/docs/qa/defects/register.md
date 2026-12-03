# 缺陷台账（DEF-001 ~ DEF-005）

> 状态定义见 [测试计划 §7](../test-plan.md)：Open / Fixed / Accepted（基线接受）/ Risk Accepted（豁免）。
> 本项目的缺陷是**刻意保留的演示样本**；DEF-005 是唯一由人工审查发现、且工具未报的缺陷。

## 一、活跃台账

| ID | 标题 | 类型 | 严重度 | 位置 | 检出方式 | 状态 | 处置说明 |
|----|------|------|:------:|------|----------|:----:|----------|
| DEF-001 | 有符号 / 无符号比较（`int` 与 `size_t`） | code | P2 | `gw_parse_severity` 循环条件 | clang `-Wsign-compare` | Accepted | 演示保留，写入基线；建议循环变量改 `size_t` |
| DEF-002 | 浮点字面量隐式截断（`100.5` → `100`） | code | P3 | `gw_clamp_score` 的 `upper` | clang `-Wliteral-conversion` | Accepted | 演示保留；建议改整数常量或显式转换 |
| DEF-003 | 未使用变量 `legacy_mode` | code | P3 | `gw_risk_score` | clang `-Wunused-variable` + cppcheck `unreadVariable` | Accepted | 同一缺陷双工具检出；建议删除 |
| DEF-004 | 有符号左移溢出（`1 << 31`） | code | P2 | `gw_mask_bit` | clang `-Wshift-sign-overflow` + cppcheck `shiftTooManyBitsSigned` | Risk Accepted | 演示保留至 **2027-06-30**，见 `baseline/waivers.txt`；建议改 `1u << 31` |
| DEF-005 | `strlen` 前未检查 `NULL` | code | P1 | `gw_parse_severity` 首行 | **人工代码审查**（clang 与 cppcheck 均未报） | **Open** | 传入 `NULL` 直接崩溃；建议入口加 `if (line == NULL) return -1;`，修复后补一条 NULL 入参用例 |

## 二、DEF-005 详情（本期不修）

| 项 | 内容 |
|----|------|
| 现象 | `gw_parse_severity(NULL)` 在 `strlen` 处崩溃（未定义行为） |
| 影响面 | 仅当调用方传入空指针时触发；当前用例不覆盖该路径 |
| 工具为何漏报 | 编译器与 cppcheck 的规则集都不做跨函数的空指针来源分析；这是静态分析的典型盲区 |
| 建议修复 | 入口校验 `NULL` 并返回 `-1`，同时补 TC-019（NULL 入参）与回归 |
| 为何本期不动 | 保留"工具漏报、人工审查补位"这一结论；修复会改变行数与覆盖数字，留待下一轮统一处理 |
| 关闭条件 | NULL 检查合入 + 新增 NULL 入参用例通过 + `scripts/gate.sh` 仍 PASS |

## 三、处置统计

| 状态 | 数量 | 说明 |
|------|:----:|------|
| Open | 1 | DEF-005 |
| Fixed | 0 | — |
| Accepted（基线） | 3 | DEF-001 / 002 / 003 |
| Risk Accepted（豁免） | 1 | DEF-004（到期 2027-06-30） |

## 四、变更日志

| 日期 | 操作 | 内容 |
|------|------|------|
| 2026-12-03 | 初始化 | 登记 DEF-001~005；DEF-004 转 Risk Accepted；DEF-005 人工审查发现，状态 Open |
