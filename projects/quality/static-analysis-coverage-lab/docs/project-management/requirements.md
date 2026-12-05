# 阶段 1：需求 + 可行性（静态分析与覆盖率实验室）

> 状态：阶段 1–3 合并执行（范围收敛为最小骨架，已经用户确认）；阶段 4 自测已通过；阶段 5 收尾待办。
> 日期：2026-12-03 ｜ 分支：`feature/static-analysis-coverage-lab` ｜ 载体 Issue： [#984](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/984) ｜ 需求台账： [QUAL-REQ](../requirements/req-register.md)

## 一、背景与目标

安全关键软件的第三方测评通常以行业标准体系与 Testbed、Klocwork 等工具为基本要求，本人无实操。本实验室的目标不是"假装用过工具"，而是把**代码级质量验证的完整链路**做成可运行、可复核的工程证据：文档审查以外的那一半——静态分析、结构覆盖率、缺陷处置、门禁。

| 目标 | 可验证标准 |
|------|------------|
| 讲清静态分析闭环 | 规则集 → 基线 → 新增拦截 → 误报豁免 → 报告，一条命令可复现 |
| 讲清结构覆盖率 | 语句 / 分支 / MC/DC 可分别量化，缺口可解释 |
| 讲清判断而非按钮 | 每个静态问题都有定级与处置结论，豁免必须写理由 |
| 保持口径诚实 | README 与报告显式声明"等价工具演练，非 Testbed/Klocwork 实操" |

## 二、受众与使用场景

| 场景 | 用法 |
|------|------|
| 快速浏览 | 评审者打开仓库 README，30 秒看到能力与边界 |
| 现场复现 | 本地 `bash scripts/gate.sh` 一条命令出结论，比截图可信 |
| 深入追问 | 报告里的缺陷处置表、未覆盖分析、工具映射表可直接对照说明 |

## 三、In scope（本次最小骨架）

| 交付 | 说明 |
|------|------|
| `src/` | 1 个被测 C 模块（网关日志解析与判定），含 4 处工具可检缺陷 + 1 处人工审查缺陷 |
| `tests/` | 1 个用例驱动，支持 `full` / `partial` 两种模式（后者用于演示覆盖率缺口） |
| `scripts/analyze.sh` | 编译器严格告警 + cppcheck（可选），输出归一化 findings |
| `scripts/cover.sh` | clang source-based coverage，输出语句 / 分支 / MC/DC 报告 |
| `scripts/gate.sh` | 分级门禁（`--level A/B/C/D`）+ 基线/豁免治理，非 0 退出 |
| `scripts/report.sh` | 从产物生成报告事实区块，`--check` 检测报告漂移 |
| `scripts/inject-defect.sh` | 缺陷注入演练：注入 → 拦截 → 恢复 |
| `scripts/lib/facts.py` | 门禁与报告共用的事实计算（覆盖率/基线/豁免/新增） |
| `quality-gates.json` | A/B/C/D 四级阈值定义 |
| `baseline/` | 已评审基线 + 豁免记录（理由 / 批准角色 / 到期日；过期或批准角色不合规即失败） |
| `docs/qa/test-plan.md` | 测试计划：范围、环境、进入/退出准则、缺陷处置 |
| `docs/qa/test-cases/README.md` | 用例索引 TC-001~021（功能 / MC-DC / 异常） |
| `docs/qa/defects/register.md` | 缺陷台账 DEF-001~005（状态、影响、关闭条件） |
| `docs/qa/rtm.md` | 项目内需求追溯矩阵 |
| `docs/qa/reports/` | 报告：静态分析结果、覆盖率、未覆盖分析、工具映射、限制 |

## 四、Out of scope（明确不做）

| 不做 | 原因 |
|------|------|
| Testbed / Klocwork 真机与报告模板 | 商业授权，个人无法合法获取；不做盗版演示 |
| 测评机构文档模板（标准规定的全套文档格式） | 属对方体系文件，公开复刻既不合规也不准确 |
| 声称安全关键软件项目或测评交付经验 | 事实不符，经不起追问 |
| 真实客户 / 公司名 / 产品名 | 公开仓库的合规要求 |
| CI workflow、根 README 注册、label | 属阶段 5 收尾，本次不做 |
| 多模块、多语言、GUI 报告 | 超出最小骨架，等有反馈再加 |

## 五、可行性（已在目标机验证）

| 项 | 结论 | 证据 |
|----|------|------|
| MC/DC 可量化 | ✅ | Apple clang 21 + `llvm-cov --show-mcdc-summary` 输出条件级结果 |
| 覆盖率工具链无需安装 | ✅ | `llvm-cov` / `llvm-profdata` 随 Xcode CLT 提供 |
| 静态分析无需商业工具 | ✅ | clang 严格告警已覆盖 4/4 注入缺陷 |
| cppcheck 增强 | ⚠️ 可选 | 本机未安装；脚本缺失时降级并提示，CI 镜像预装 |
| Linux CI 可行性 | ✅（待验证） | Debian/Ubuntu 的 clang + llvm 提供同等参数；阶段 5 验证 |
| Windows | ❌ 不支持 | `-fcoverage-mcdc` 与脚本依赖 POSIX shell，暂不覆盖 |

## 六、验收标准

| # | 标准 | 实测 |
|---|------|------|
| 1 | `scripts/gate.sh` 在干净状态下退出码 0 | ✅ GATE PASS |
| 2 | full 模式行覆盖 100%、MC/DC 100% | ✅ 55/55 行，3/3 条件 |
| 3 | partial 模式出现可解释缺口 | ✅ 行 62.71%、MC/DC 0%，差异定位到缺失用例 |
| 4 | 新增静态问题被拦截 | ✅ 注入 `char narrow = 300` 后报 2 条新增并 GATE FAIL |
| 5 | 覆盖率低于阈值被拦截 | ✅ `LINE_MIN=101` 时 GATE FAIL |
| 6 | 报告含缺陷定级、处置、豁免理由 | ✅ 见 `docs/qa/reports/static-coverage-report.md` |
| 7 | README 声明工具边界 | ✅ 见 README「口径与边界」 |
| 8 | 跨平台一致（macOS clang 21 / Linux clang 18） | ✅ 两套环境均 GATE PASS，覆盖率同为 100% |
| 9 | 分级门禁生效 | ✅ `--level A` 在 partial 产物下报行/分支/MC-DC 不达标 |
| 10 | 豁免治理生效 | ✅ 缺理由或到期日过期时 GATE FAIL |
| 11 | 报告与产物同源 | ✅ 篡改区块数字后 `report.sh --check` 退出 1 |
| 12 | 缺陷演练可复现 | ✅ `inject-defect.sh` 输出 INJECTION DRILL: PASS |
| 13 | 交付物链条完整 | ✅ 计划、用例、台账、RTM、报告齐备并互相引用 |

## 七、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 基线标识含消息文本，编译器升级后漂移 | 门禁误报 | 基线文件注明"版本变更需重新评审刷新"；CI 固定镜像版本 |
| cppcheck 本机缺失，与 CI 结论不一致 | 本地通过、CI 报红 | 基线为并集；CI 固定安装 cppcheck 2.13 |
| 报告数字手写导致漂移 | 报告与实测不符 | 数字由 `report.sh` 生成，CI 跑 `--check` |
| 豁免长期不复核 | 风险累积 | 豁免必须写到期日，过期由门禁直接拦截 |
| 公开仓库涉行业敏感措辞 | 合规风险 | 只写通用流程，不贴标准原文，不出现公司/客户名 |
| 演示缺陷被误读为"能力不足" | 叙事风险 | 缺陷清单表标注"演示注入"，并给出修复建议 |
