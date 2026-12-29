# 跨项目 CI / 依赖缺陷笔记

> 本文件记录跨项目 CI、依赖治理问题；每条 `DEF-NNN` 与 Portfolio 主表 `PDEF-NNN`、GitHub Issue 互相引用。

| DEF ID | PDEF ID | Issue | 发现日期 | 项目 / 范围 | 问题与当前处置 | 状态 |
|--------|---------|-------|----------|-------------|----------------|------|
| DEF-025 | [PDEF-037](defect-register.md) | [#1159](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1159) | 2026-12-27 | `api-testing-demo` + `cicd-demo` / npm dev dependencies | 两个项目通过 `overrides.handlebars = 4.7.10` 修复；PR #1160 已合并，20/20 CI checks 通过，20 条跟踪告警均已确认 fixed，Issue #1159 已关闭。详见 [RCA](../postmortems/RCA-2026-12-27-PDEF-037-handlebars-security-alerts.md)。 | Closed |
| DEF-026 | [PDEF-038](defect-register.md) | [#1157](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1157) | 2026-12-27 | `selenium-demo` + `ivi-integration-lab` / Dependabot + CI | PR #1162 已合并，Selenium 与 IVI 各项目 CI 通过；依赖更新、跨目录 CI 映射与维护规则已记录。 | Closed |
| DEF-027 | [PDEF-039](defect-register.md) | [#1165](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1165) | 2026-12-29 | cicd-demo / Newman | [PR #1164](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1164) 隔离本地回归与外部冒烟，本机 180/180，合并后 staging 18/18。见 [RCA](../postmortems/RCA-2026-12-29-PDEF-039-newman-flaky-test.md)。 | Closed |
| DEF-028 | [PDEF-040](defect-register.md) | [#1169](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1169) | 2026-12-28 | API Testing + CI/CD Demo / Newman | [PR #1168](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1168) 已合并，20 项检查及合并后四条工作流通过。2026-12-29 关闭，详见 [RCA](../postmortems/RCA-2026-12-29-PDEF-040-node-forge.md)。 | Closed |
| DEF-029 | [PDEF-041](defect-register.md) | [#1171](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1171) | 2026-12-29 | 六项目依赖治理 | [PR #1173](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1173) 已合并（`826e2b28`），原告警 36/36 均 fixed、仓库 open 告警 0；兼容措施由 [#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172) 跟踪。 | Closed |
