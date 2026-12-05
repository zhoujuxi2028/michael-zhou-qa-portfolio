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
| QUAL-REQ-013 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 缺陷分级与类别映射：P1~P3 对照 致命 / 严重 / 一般 / 建议，并标注问题类别（程序 / 文档 / 设计） | DOC | P1 | 2026-12-05 | Verified | ✅ AC-18 | 测试计划 §7.1 / §7.2；缺陷台账「测评级别」「问题类别」列 |
| QUAL-REQ-014 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | DEF-005 按归零五条重写：定位准确、机理清楚、问题复现、措施有效、举一反三 | DEMO | P1 | 2026-12-05 | Verified | ✅ AC-19 | 缺陷台账 §二 归零报告；TC-017、TC-019 |
| QUAL-REQ-015 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 文档审查样例：自拟一页需求规格 + 审查单，刻意含 2~3 个问题（不可测 / 矛盾 / 接口缺字段）；不复刻任何机构模板 | DEMO | P1 | 2026-12-05 | Verified | ✅ AC-20 | `docs/qa/doc-review/`：DR-001~004；需求 → 用例映射 |
| QUAL-REQ-016 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 规则映射：每条发现对照 CWE / CERT 编号；GJB 8114 列标"待对照标准原文"，不凭记忆填条款 | DOC | P2 | 2026-12-05 | Verified | ✅ AC-21 | `baseline/rule-map.json`、`docs/qa/rule-mapping.md`、`scripts/sarif.py` |
| QUAL-REQ-017 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 豁免批准独立性：批准人为研制方 / 评审组角色，测评方只提处理建议；`gate.sh` 校验批准人非测评方 | FR | P2 | 2026-12-05 | Verified | ✅ AC-22 | `scripts/lib/facts.py` `load_waivers`；`inject-defect.sh` 场景 approver |
| QUAL-REQ-018 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 5 分钟演示脚本：analyze → partial 未覆盖分析 → gate A 级 → DEF-005（覆盖率 100% 仍漏报）主线 | DOC | P2 | 2026-12-05 | Verified | ✅ AC-23 | `docs/demo-script.md` |
| QUAL-REQ-019 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 汇编视角说明 MC/DC：`clang -S` 展示 `gw_classify` 三条件短路生成的跳转 | DEMO | P3 | 2026-12-05 | Verified | ✅ AC-24 | `scripts/asm-view.sh`、`docs/qa/mcdc-assembly.md` |
| QUAL-REQ-020 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | README 口径中性化：行业专指措辞改为"安全关键软件测评"（PO 2026-12-05 决定执行） | DOC | P3 | 2026-12-05 | Verified | ✅ AC-25 | README、需求说明、测试计划、报告 |
| QUAL-REQ-021 | [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996) | 多配置项 / 版本化回归基线（原 README「后续」P2 项；PO 2026-12-05 决定本次实现） | FR | P3 | 2026-12-05 | Verified | ✅ AC-26 | `scripts/regress.py`、`tests/test_regress.py`、`releases/CI-01/` |

> QUAL-REQ-012~021 源自 2026-12-05 项目评审建议（载体 Issue #996），进入 Refined 前补 AC（AC-18 起编）。QUAL-REQ-012 已关闭，见 §4。QUAL-REQ-015 与 §5「军工文档模板复刻」不冲突：样例为自拟内容，只演示审查方法。

> QUAL-REQ-001~010 已全部关闭，见 §4。QUAL-REQ-011 源自 DEF-005 复盘：退出准则第 5 条从"评审核对"升级为门禁自动执行。证据列见 [RTM](../qa/rtm.md)。

**AC 摘要（AC-1~17 完整版见 Issue #984；AC-18 起见 Issue #996）：**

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
AC-18 测试计划写明 P0~P3 判定标准及与"致命 / 严重 / 一般 / 建议"的对照；台账每条缺陷标注测评级别与问题类别；加列后 gate 门禁 5/5 仍 PASS，DEF-005 改 Open 实测 FAIL
AC-19 DEF-005 按归零五条逐条给出结论与证据；复现命令原样执行得 exit=139；举一反三列出全部公开接口指针入参的实测结果
AC-21 基线与豁免中的每条规则在 rule-map.json 有 CWE 映射；SARIF 规则带 external/cwe 标签；映射文档缺规则或 CWE 时 sarif.py 退出码 2（实测）；不确定的 MISRA 标"待核对"，GJB 8114 不填条款号
AC-22 豁免批准人写成「角色/姓名」，角色须在 waiverApproverRoles 内；批准角色为测评方或缺角色时 gate 门禁 1/5 FAIL；inject-defect.sh 新增 approver 场景，实现前演练 FAIL、实现后 6 场景全 PASS
AC-23 演示脚本含时间线、命令、真实输出摘录、要点与追问备答；脚本中每条命令实测可运行，输出与文档一致
AC-24 asm-view.sh 可在本机与 --target aarch64-linux-gnu 输出 gw_classify 汇编并统计条件跳转；-O0 为 3、-O2 为 0（macOS clang 21 / Linux clang 18 一致）；文档给出 TC-011~014 与跳转的对应
AC-25 README、需求说明、测试计划、报告不再出现行业专指措辞与岗位名称；台账历史行按规则保留
AC-26 按配置项保存版本快照（用例 / 覆盖率 / 静态问题 / 缺陷状态 / 源码指纹）；v0.9 由 9639d4a1^ 实际构建；v0.9→v1.0 PASS、v1.0→v0.9 FAIL、改坏源码 FAIL 均实测；跨分析器只比对共同规则；单元测试 13 条先失败后通过；CI 与 verify-linux 运行
AC-20 自拟需求规格 + 审查记录：检查单覆盖完整性 / 内部一致性 / 外部一致性 / 可测试性 / 可追溯性 / 术语；问题 ≥ 3 条，每条有位置、描述、检查项、级别、处理建议；至少 1 条须对照实现才能发现；附需求 → 用例映射；声明不对应任何标准或机构模板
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
| QUAL-REQ-012 | README 与相关文档用例编号同步：TC-001~019 → TC-001~021 | DOC | P1 | 2026-12-05 | [#997](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/997) |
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
| 2026-12-05 | 新增 | 录入 QUAL-REQ-012~021（项目评审建议：测评口径、文档审查样例、豁免独立性、演示脚本等），状态 Proposed，载体 Issue #996 | Michael Zhou |
| 2026-12-05 | 状态 | QUAL-REQ-012 → In Development（PR #997） | Michael Zhou |
| 2026-12-05 | 关闭 | QUAL-REQ-012 随 PR #997 合并，迁移至 §4 | Michael Zhou |
| 2026-12-05 | 状态 | QUAL-REQ-013 / 014 → Verified（AC-18 / AC-19 本地实测通过） | Michael Zhou |
| 2026-12-05 | 状态 | QUAL-REQ-015 → Verified（AC-20：DR-001~004，其中 DR-004 须对照实现才能发现） | Michael Zhou |
| 2026-12-05 | 状态 | QUAL-REQ-016~018 → Verified（AC-21~23）；017 按测试先行：approver 场景先 FAIL（271b93ab）后 PASS（6daf3d5e） | Michael Zhou |
| 2026-12-05 | 状态 | QUAL-REQ-019~021 → Verified（AC-24~26）；020 / 021 按 PO 决定执行；021 测试先行：17d61eed 失败、c4c63c05 通过 | Michael Zhou |
