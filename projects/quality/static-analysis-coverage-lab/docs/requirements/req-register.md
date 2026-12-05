# 静态分析与覆盖率实验室｜需求台账（QUAL）

> **项目：** `projects/quality/static-analysis-coverage-lab`
> **ID 格式：** `QUAL-REQ-NNN`
> **制度文档：** [Portfolio 需求管理规则](../../../../../docs/requirements/README.md)
> **父台账：** [Portfolio 需求台账](../../../../../docs/requirements/req-register.md)（PREQ-022）
> **载体 Issue：** [#984](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/984)
> **阶段 1 文档：** [requirements.md](../project-management/requirements.md)

## 1. 优先级速查

| 级别 | 含义 | Gate 影响 |
|------|------|-----------|
| P1 / Must Have | 核心能力，缺失则实验室失去展示价值 | 阻断 Stage Gate |
| P2 / Should Have | 重要但可后置 | Stage 5 前闭环 |
| P3 / Could Have | 增值 | 不阻塞 |
| P4 / Won't Have | 本期明确不做 | 直接 Dropped |

## 2. 活跃需求台账（Active Requirements）

| REQ ID | GitHub Issue | 标题摘要 | 类型 | 优先级 | 提出日期 | 状态 | AC 编写 | 关联测试用例 |
|--------|--------------|----------|------|--------|----------|------|---------|-------------|
| QUAL-REQ-011 | — | 缺陷处置门禁：台账存在未处置缺陷（如 Open 的 P1）即失败 | FR | P1 | 2026-12-04 | Verified | ✅ AC-17 | `scripts/lib/facts.py` `defect_blockers`、`gate.sh` 门禁 5/5 |

> QUAL-REQ-001~010 已全部关闭，见 §4。QUAL-REQ-011 源自 DEF-005 复盘：退出准则第 5 条从"评审核对"升级为门禁自动执行。证据列见 [RTM](../qa/rtm.md)。

**AC 摘要（完整版见 Issue #984）：**

```
AC-1  bash scripts/gate.sh 退出码 0；行覆盖 ≥ 90%、MC/DC ≥ 75%
AC-2  full 用例集：行 100%、分支 100%、MC/DC 100%
AC-3  partial 用例集：行 < 90%、MC/DC 0%，缺口可逐项解释为「用例缺失」
AC-4  引入新静态缺陷后 gate 报新增并 FAIL；修复后恢复 PASS；inject-defect.sh 5 个场景各自只触发预期门禁（CI 每次运行）
AC-5  报告含定级/处置/未覆盖分析/豁免理由/工具映射/边界声明
AC-6  README 与报告显式声明「等价工具链演练，非 Testbed/Klocwork 实操」
AC-14 增量覆盖率：相对 base 的改动可执行行覆盖 ≥ 80%；插入 4 行未调用探针后 gate 判 FAIL
AC-15 变异杀伤率 ≥ 90%（等价变异体须写明理由且不计入分母）；当前 100%（23/23，6 个等价已判定）
AC-16 SARIF 2.1.0 可解析，results 数等于 findings-located.tsv 行数；URI 相对仓库根可解析；CI 上传 Code Scanning
AC-17 缺陷台账任一缺陷状态不属于 Fixed / Accepted / Risk Accepted 时 gate 判 FAIL；DEF-005 改回 Open、DEF-002 改为 Open 两种情况均实测 FAIL
```

## 3. 延期需求（Deferred）

| REQ ID | 标题摘要 | 优先级 | 延期原因 | 目标阶段 | 批准人 |
|--------|----------|--------|----------|---------|--------|
| — | | | | | |

## 4. 已关闭需求（Closed）

> 永不删除，供审计追溯。

| REQ ID | 标题摘要 | 类型 | 优先级 | 关闭日期 | 关联 PR |
|--------|----------|------|--------|----------|---------|
| QUAL-REQ-001 | 静态分析闭环：规则集 → 基线 → 新增拦截 → 误报豁免 | FR | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-002 | 结构覆盖率可量化：语句 / 分支 / MC/DC | FR | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-003 | 质量门禁：新增问题 = 0 且覆盖率达标 | FR | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-004 | 报告与口径：缺陷定级、未覆盖分析、豁免理由、工具边界 | DEMO | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-005 | Linux CI：固定 clang/llvm 版本，跑 analyze + gate | FR | P2 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-006 | 测评交付物链条：测试计划、用例文档、缺陷台账、项目内 RTM | DEMO | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-007 | 分级门禁（A/B/C/D）与豁免治理（格式/期限） | FR | P1 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |
| QUAL-REQ-008 | 增量覆盖率：本次改动的可执行行覆盖不足即失败 | FR | P1 | 2026-12-03 | [#988](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/988) |
| QUAL-REQ-009 | 变异测试：等价变异体人工判定，杀伤率低于阈值即失败 | FR | P2 | 2026-12-03 | [#988](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/988) |
| QUAL-REQ-010 | SARIF 导出：结果可被 Code Scanning / IDE 消费 | FR | P2 | 2026-12-03 | [#988](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/988) |
| — | 根 README / CLAUDE.md 项目注册、`proj:quality` label 同步（原 §3 延期项） | DOC | P2 | 2026-12-03 | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |

## 5. 已废弃需求（Dropped）

> 永不删除，记录决策原因。

| REQ ID | 标题摘要 | 优先级 | Dropped 日期 | 原因 | 决策人 |
|--------|----------|--------|-------------|------|--------|
| — | Testbed / Klocwork 真机演示 | P4 | 2026-12-03 | 商业授权无法合法获取；不做盗版演示 | Michael Zhou |
| — | 军工文档模板复刻 | P4 | 2026-12-03 | 属对方体系文件，公开复刻不合规且不准确 | Michael Zhou |

## 6. 变更日志（Changelog）

| 日期 | 操作 | 内容 | 操作人 |
|------|------|------|--------|
| 2026-12-03 | 初始化 | 创建 QUAL 台账，录入 QUAL-REQ-001~005，关联 Issue #984 | Michael Zhou |
| 2026-12-03 | 新增 | 录入 QUAL-REQ-006（交付物链条）、QUAL-REQ-007（分级门禁与豁免治理） | Michael Zhou |
| 2026-12-03 | 关闭 | PR #985 合并，Issue #984 关闭；7 条需求全部 Verified | Michael Zhou |
| 2026-12-03 | 新增 | 录入 QUAL-REQ-008~010（增量覆盖率 / 变异测试 / SARIF）+ AC-14~16，随 PR #988 合并 Verified | Michael Zhou |
| 2026-12-04 | 关闭 | QUAL-REQ-001~010 迁移至 §4；原 §3 延期项（根注册 + label）已随 #985 完成，一并关闭 | Michael Zhou |
| 2026-12-04 | 新增 | 录入 QUAL-REQ-011（缺陷处置门禁，AC-17），源自 DEF-005 复盘 | Michael Zhou |
