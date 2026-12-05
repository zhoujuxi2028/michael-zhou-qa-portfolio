# 缺陷台账（DEF-001 ~ DEF-005）

> ⚠️ 本表为门禁输入：`gate.sh` 门禁 5/5 按表头「严重度」「状态」列解析，状态须为 Fixed / Accepted / Risk Accepted。
> 状态定义见 [测试计划 §7](../test-plan.md)：Open / Fixed / Accepted（基线接受）/ Risk Accepted（豁免）。
> 「测评级别」「问题类别」的判定标准见 [测试计划 §7.1 / §7.2](../test-plan.md)；门禁只读「严重度」「状态」，这两列不参与判定。
> 本项目的缺陷是**刻意保留的演示样本**；DEF-005 是唯一由人工审查发现、且工具未报的缺陷，已修复并以 TC-019 回归。

## 一、活跃台账

| ID | 标题 | 类型 | 严重度 | 测评级别 | 问题类别 | 位置 | 检出方式 | 状态 | 处置说明 |
|----|------|------|:------:|:--------:|:--------:|------|----------|:----:|----------|
| DEF-001 | 有符号 / 无符号比较（`int` 与 `size_t`） | code | P2 | 一般 | 程序 | `gw_parse_severity` 循环条件 | clang `-Wsign-compare` | Accepted | 演示保留，写入基线；建议循环变量改 `size_t` |
| DEF-002 | 浮点字面量隐式截断（`100.5` → `100`） | code | P3 | 建议 | 程序 | `gw_clamp_score` 的 `upper` | clang `-Wliteral-conversion` | Accepted | 演示保留；建议改整数常量或显式转换 |
| DEF-003 | 未使用变量 `legacy_mode` | code | P3 | 建议 | 程序 | `gw_risk_score` | clang `-Wunused-variable` + cppcheck `unreadVariable` | Accepted | 同一缺陷双工具检出；建议删除 |
| DEF-004 | 有符号左移溢出（`1 << 31`） | code | P2 | 一般 | 程序 | `gw_mask_bit` | clang `-Wshift-sign-overflow` + cppcheck `shiftTooManyBitsSigned` | Risk Accepted | 演示保留至 **2027-06-30**，见 `baseline/waivers.txt`；建议改 `1u << 31` |
| DEF-005 | `strlen` 前未检查 `NULL` | code | P1 | 严重 | 程序 | `gw_parse_severity` 首行 | **人工代码审查**（clang 与 cppcheck 均未报） | **Fixed** | 入口加 `if (line == NULL) return -1;`；回归用例 TC-019 |

## 二、DEF-005 归零报告（已修复）

### 2.1 基本信息

| 项 | 内容 |
|----|------|
| 问题 | `gw_parse_severity` 在 `strlen` 前未检查 `NULL` |
| 级别 / 类别 | P1 / 严重 / 程序问题（判定依据见测试计划 §7.1） |
| 检出方式 | 人工代码审查；clang 严格告警与 cppcheck 均未报 |
| 修复提交 | `9639d4a1`（PR #991），2026-12-04 |
| 状态 | Fixed，归零五条全部满足 |

### 2.2 归零五条

| 准则 | 结论 | 证据 |
|------|------|------|
| 定位准确 | 缺陷位于 `gw_parse_severity` 入口：`strlen(line)` 前无 `NULL` 校验；`gw_risk_score` 把 `line` 原样透传，风险沿调用链扩散到第二个公开接口 | 修复前源码：`git show 9639d4a1^:projects/quality/static-analysis-coverage-lab/src/gateway_log.c` |
| 机理清楚 | `strlen(NULL)` 解引用空指针，属未定义行为，macOS / Linux 上表现为 SIGSEGV。工具漏报：编译器告警与 cppcheck 规则集不做跨函数的空指针来源分析。设计成因：同模块对 `out` 做了 `NULL` 校验、对 `line` 没做，防御标准不一致 | 2.3 复现命令；§一 检出方式列 |
| 问题复现 | 修复前版本调用 `gw_parse_severity(NULL)`，进程以 139（SIGSEGV）退出；2026-12-05 复测仍可稳定复现 | 见下方 2.3 复现命令 |
| 措施有效 | 入口加 `if (line == NULL) return -1;`（与"长度不足"同口径）；TC-019 先红后绿；full 覆盖率保持 100%；变异体 L20 `line == NULL` → `!=` 被杀（2026-12-05 修复 `mutate.py` 跳过行尾注释行后才生成，此前误记为已被杀）；`gate.sh` PASS | `bash scripts/cover.sh full`、`python3 scripts/mutate.py`、`bash scripts/gate.sh` |
| 举一反三 | 排查全部公开接口的指针入参（见 2.4）：2 个接口、3 个指针参数均已校验，失败时不写 `*out`。过程侧：退出准则新增第 5 条，由 `gate.sh` 门禁 5/5 自动执行（QUAL-REQ-011） | 2.4 排查表；`build/defect-blockers.txt` |

### 2.3 复现命令

```bash
# 在仓库根目录执行；用修复前源码 + 最小驱动复现崩溃
L=projects/quality/static-analysis-coverage-lab
T=$(mktemp -d)
git show 9639d4a1^:$L/src/gateway_log.c > "$T/old.c"
cp $L/src/gateway_log.h "$T/"
printf '#include "gateway_log.h"\nint main(void){ return gw_parse_severity(0); }\n' > "$T/repro.c"
clang -w -o "$T/repro" "$T/repro.c" "$T/old.c" && "$T/repro"; echo "exit=$?"   # 期望 exit=139
```

### 2.4 举一反三：公开接口指针入参排查（2026-12-05 实测）

| 接口 | 指针参数 | 校验方式 | 实测输入 → 返回 | 回归用例 |
|------|----------|----------|-----------------|----------|
| `gw_parse_severity` | `line` | 入口 `NULL` 校验 | `NULL` → `-1` | TC-019 |
| `gw_risk_score` | `line` | 经 `gw_parse_severity` 间接校验 | `(NULL, &s)` → `-1`，`s` 未被写入 | 无独立用例（与 TC-019 走同一分支） |
| `gw_risk_score` | `out` | 显式 `NULL` 校验 | `("WRN:x", NULL)` → `-2` | TC-017 |
| `gw_risk_score` | `line` + `out` | `line` 先判 | `(NULL, NULL)` → `-1` | 无独立用例 |
| `gw_classify` / `gw_clamp_score` / `gw_mask_bit` | 无 | — | — | — |

> 遗留观察：`gw_risk_score` 的 `line == NULL` 路径依赖下游函数兜底，没有独立用例锁定"`*out` 不被写入"的契约。覆盖率与变异测试都不会因此报警，作为后续用例补充建议，不影响本缺陷归零。

### 2.5 复盘与案例保留

| 项 | 内容 |
|----|------|
| 复盘 | 初版以"仅空指针触发、用例未覆盖"为由保持 Open，且无批准人 / 到期日——触发条件不等于低风险，未测试不等于安全；P1 的治理反而弱于 P2 的 DEF-004 |
| 经验 | 覆盖率 100% 与工具零告警都不能证明没有空指针缺陷；公开接口的入参校验列为代码审查必查项 |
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
| 2026-12-05 | 补充 | 新增「测评级别」「问题类别」两列（QUAL-REQ-013）；DEF-005 详情改写为归零报告，补复现命令与公开接口排查表（QUAL-REQ-014） |
