# Portfolio 需求台账（Requirements Register）

> **范围：** Portfolio 跨项目需求 + 仓库级（CI/CD、文档规范、质量体系）需求
> **维护规则：** Issue 状态变化 24h 内同步；Closed 行保留历史，永不删除；新需求必须同步创建 GitHub Issue 并填入链接
> **制度文档：** [README.md](README.md)
> **RTM：** [RTM.md](RTM.md)
> **项目级需求入口：** 见末尾"项目级需求入口"

---

## 1. 优先级速查

| 级别 | Gate 影响 | 可 Defer? |
|------|-----------|-----------|
| P1 / Must Have | 阻断 Stage Gate | 仅紧急情况 |
| P2 / Should Have | Stage 5 前必须闭环 | ✅ |
| P3 / Could Have | 不阻塞 | ✅ |
| P4 / Won't Have | 不阻塞，直接 Dropped | — |

定义详情见 [README.md §4](README.md#4-优先级定义)。

---

## 2. 活跃需求台账（Active Requirements）

| REQ ID | GitHub Issue | 标题摘要 | 项目 / 范围 | 类型 | 优先级 | 提出日期 | 状态 | 关联 CR |
|--------|--------------|----------|-------------|------|--------|----------|------|---------|
| PREQ-001 | — | 所有 CI workflow 必须配置路径过滤（`paths`），避免不相关变更触发 | 仓库级 / CI 规范 | CON | P1 | 2026-05-26 | Verified | — |
| PREQ-002 | — | 所有 CI workflow 必须配置 `concurrency` 并标明 `cancel-in-progress` 策略 | 仓库级 / CI 规范 | CON | P2 | 2026-05-26 | Verified | — |
| PREQ-003 | — | 安全类 workflow（CodeQL、Trivy）必须将结果上传至 GitHub Security SARIF | 仓库级 / 安全 | NFR | P1 | 2026-05-26 | Verified | — |
| PREQ-004 | — | 所有测试产物（JUnit XML、HTML 报告）必须上传至 GitHub Artifacts，保留期 ≥ 14 天 | 仓库级 / 可追溯性 | NFR | P1 | 2026-05-26 | Verified | — |
| PREQ-005 | — | 每个子项目必须有对应的 CI workflow，覆盖代码质量检查和测试执行 | 仓库级 / CI 规范 | FR | P1 | 2026-05-26 | Verified | — |
| PREQ-006 | [#437](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/437) | Portfolio 级需求管理系统：README + 台账 + 模板 + RTM | 仓库级 / QA 体系 | DEMO | P1 | 2026-05-26 | In Development | — |
| PREQ-007 | — | CI/CD workflow 设计文档覆盖所有 workflow（`docs/ci-cd/workflow-design.md`） | 仓库级 / 文档 | DEMO | P2 | 2026-05-26 | Verified | — |
| PREQ-008 | — | 缺陷管理系统覆盖：台账 + Waiver 政策 + Flaky 分级 + 依赖风险 SLA | 仓库级 / QA 体系 | DEMO | P1 | 2026-05-26 | Verified | — |
| PREQ-012 | [#431](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/431) | commit-guard.yml 无 path filter | 仓库级 / CI 规范 | NFR | P2 | 2026-07-13 | Refined | — |
| PREQ-014 | [#433](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/433) | Dependabot 缺少 Python 生态（7 个 pip） | 仓库级 / 安全 | NFR | P1 | 2026-07-13 | Refined | — |
| PREQ-016 | [#42](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/42) | Alibaba Cloud ECS + K3s 真实部署 | cicd-demo | FR | P2 | 2026-07-17 | Refined | — |
| PREQ-017 | [#18](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/18) | Mobile Testing Demo (Appium/Detox) | 新项目 | FR | P2 | 2026-07-17 | Proposed | — |
| PREQ-018 | [#813](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/813) | 为 dependabot.yml 添加 groups 聚合配置，减少每周 PR 数量 | 仓库级 / 依赖管理 | NFR | P2 | 2026-11-02 | Proposed | — |
| PREQ-019 | [#828](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/828) | 新建 sql-testing-demo：SQL + PL/pgSQL 测试，PostgreSQL + testcontainers | sql-testing-demo | FR | P1 | 2026-11-03 | In Development | — |
| PREQ-021 | [#838](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/838) | 新建 diagnostics-log-triage-lab：CAN/UDS 诊断日志分析与分流（Phase 1） | diagnostics-log-triage-lab | FR | P2 | 2026-11-18 | Proposed | — |

---

## 3. 延期需求（Deferred Requirements）

| REQ ID | 标题摘要 | 优先级 | 延期原因 | 目标阶段 / 日期 | 批准人 |
|--------|----------|--------|----------|----------------|--------|
| _(暂无)_ | | | | | |

---

## 4. 已关闭需求历史（Closed Requirements）

> Closed 行**永不删除**，供审计追溯。

| REQ ID | 标题摘要 | 项目 / 范围 | 优先级 | 关闭日期 | 关闭方式 | 关联 PR / Commit |
|--------|----------|-------------|--------|----------|----------|-----------------|
| PREQ-020 | 新建 ivi-integration-lab：IVI 车载集成验证实验室（#837，补登记） | ivi-integration-lab | P1 | 2026-11-05 | Implemented | #841 #842 #843 #844 #845 #846 |
| PREQ-022 | 新建 static-analysis-coverage-lab：静态分析闭环 + 分级门禁 + 测评交付物（计划/用例/台账/RTM） | static-analysis-coverage-lab | P2 | 2026-12-03 | Implemented | [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) |

---

## 5. 已废弃需求（Dropped Requirements）

> Dropped 行**永不删除**，记录决策原因。

| REQ ID | 标题摘要 | 类型 | 优先级 | Dropped 日期 | 原因 | 决策人 |
|--------|----------|------|--------|-------------|------|--------|
| _(暂无)_ | | | | | | |

---

## 6. 项目级需求入口

| 项目 | 需求文档位置 | 当前活跃数 | 关联 RTM | 最近更新 |
|------|------------|-----------|---------|---------|
| cicd-demo | [REQUIREMENTS.md](../../infra/cicd-demo/docs/project-management/requirements/REQUIREMENTS.md) | 1 (PREQ-016 / DEP-01~09) | — | 2026-12-30 |
| performance-testing-platform | [requirements.md](../../projects/platform/performance-testing-platform/docs/project-management/requirements.md) | — | — | 2026-07-17 |
| api-testing-demo | [REQUIREMENTS.md](../../projects/functional/api-testing-demo/docs/project-management/REQUIREMENTS.md) | — | — | 2026-07-17 |
| k8s-auto-testing-platform | [REQUIREMENTS.md](../../infra/k8s-auto-testing-platform/docs/project-management/requirements/REQUIREMENTS.md) | — | — | 2026-07-17 |
| security-testing-demo | [REQUIREMENTS.md](../../projects/security/security-testing-demo/docs/requirements/REQUIREMENTS.md) | — | — | 2026-07-17 |
| sid-iam-testing-platform | [REQUIREMENTS.md](../../projects/platform/sid-iam-testing-platform/docs/project-management/REQUIREMENTS.md) | — | — | 2026-07-17 |
| microservice-testing-platform | [requirements.md](../../projects/platform/microservice-testing-platform/docs/project-management/requirements.md) | — | — | 2026-07-17 |
| ai-testing-platform | [requirements-backlog.md](../../ai-lab/ai-testing-platform/docs/project-management/requirements-backlog.md) | 1 (REQ-AI-003) | — | 2026-07-23 |
| playwright-demo | [REQUIREMENTS.md](../../projects/functional/playwright-demo/docs/project-management/requirements/REQUIREMENTS.md) | — | — | 2026-07-17 |
| selenium-demo | [REQUIREMENTS.md](../../projects/functional/selenium-demo/docs/project-management/requirements/REQUIREMENTS.md) | — | — | 2026-07-17 |
| robot-framework-demo | [REQUIREMENTS.md](../../projects/functional/robot-framework-demo/docs/project-management/requirements/REQUIREMENTS.md) | — | — | 2026-07-17 |
| sql-testing-demo | [requirements.md](../../projects/database/sql-testing-demo/docs/project-management/requirements.md) | 10 (SQL-01~10) | — | 2026-11-03 |
| ivi-integration-lab | [requirements.md](../../projects/automotive/ivi-integration-lab/docs/project-management/requirements.md) | — (IVI-01~12) | — | 2026-11-18 |
| diagnostics-log-triage-lab | [requirements.md](../../projects/automotive/diagnostics-log-triage-lab/docs/project-management/requirements.md) | 15 (DLT-01~15) + 3 Phase 2 | — | 2026-11-18 |
| static-analysis-coverage-lab | [requirements.md](../../projects/quality/static-analysis-coverage-lab/docs/project-management/requirements.md) | 7 (QUAL-REQ-001~007) | [RTM](RTM.md) | 2026-12-03 |

---

## 7. 变更日志（Changelog）

| 日期 | 操作 | 内容 | 操作人 |
|------|------|------|--------|
| 2026-05-26 | 初始化 | 创建 Portfolio 需求台账，录入 PREQ-001 ~ PREQ-008 | Michael Zhou |
| 2026-07-17 | 新增 | 录入 PREQ-016 (#42)、PREQ-017 (#18)；更新项目入口表指向 11 个项目实际文档路径 | Michael Zhou |
| 2026-07-13 | 新增 | 仓库优化审计：录入 PREQ-009 ~ PREQ-015（对应 Issues #428-#434） | Michael Zhou |
| 2026-07-14 | 补链 | PREQ-006 关联 Issue #437；新增维护规则：新需求必须同步创建 Issue | Michael Zhou |
| 2026-07-15 | 修正 | 移除 PREQ-009/010/011/013/015（属于缺陷，已移至 defect-register 分配 PDEF-010~014）；PREQ-012/014 状态 → Refined | Michael Zhou |
| 2026-07-23 | 新增 | ai-testing-platform 录入 REQ-AI-003 (#513)；更新项目入口表文档路径及活跃数 | Michael Zhou |
| 2026-11-02 | 新增 | 录入 PREQ-018 (#813)：为 dependabot.yml 添加 groups 聚合，减少每周 PR 数量 | Michael Zhou |
| 2026-11-03 | 新增 | 录入 PREQ-019 (#828)：新建 sql-testing-demo，SQL + PL/pgSQL 测试项目 | Michael Zhou |
| 2026-11-18 | 新增 | 补登记 PREQ-020 (#837) ivi-integration-lab；录入 PREQ-021 (#838) diagnostics-log-triage-lab；§6 项目入口链接修正为重组后路径 | Michael Zhou |
| 2026-12-03 | 新增 | 录入 PREQ-022 (#984) static-analysis-coverage-lab（静态分析闭环 + MC/DC 覆盖率，最小骨架）；§6 项目入口新增一行 | Michael Zhou |
| 2026-12-03 | 补充 | PREQ-022 扩展为完整测评工件：测试计划/用例/缺陷台账/RTM + 分级门禁与豁免治理（QUAL-REQ-006/007） | Michael Zhou |
| 2026-12-03 | 关闭 | PREQ-022 随 PR #985 合并完成，Issue #984 关闭，行迁移至 §4 已关闭需求 | Michael Zhou |
| 2026-12-30 | 细化 | PREQ-016 (#42) 进入 Stage 1 需求评审：补充 DEP-01~09 需求/AC、现状盘点、依赖与风险，状态 → Refined | QA |
