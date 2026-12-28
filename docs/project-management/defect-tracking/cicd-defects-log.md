# 跨项目 CI / 依赖缺陷笔记

> 本文件记录跨项目 CI、依赖治理问题；每条 `DEF-NNN` 与 Portfolio 主表 `PDEF-NNN`、GitHub Issue 互相引用。

| DEF ID | PDEF ID | Issue | 发现日期 | 项目 / 范围 | 问题与当前处置 | 状态 |
|--------|---------|-------|----------|-------------|----------------|------|
| DEF-025 | [PDEF-037](defect-register.md) | [#1159](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1159) | 2026-12-27 | `api-testing-demo` + `cicd-demo` / npm dev dependencies | 两个项目通过 `overrides.handlebars = 4.7.10` 修复；PR #1160 已合并，20/20 CI checks 通过，20 条跟踪告警均已确认 fixed，Issue #1159 已关闭。详见 [RCA](../postmortems/RCA-2026-12-27-PDEF-037-handlebars-security-alerts.md)。 | Closed |
| DEF-026 | [PDEF-038](defect-register.md#2-活跃缺陷登记表active-defects) | [#1157](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1157) | 2026-12-27 | `selenium-demo` + `ivi-integration-lab` / Dependabot + CI | Selenium/IVI 的独立依赖更新需分别验证；新增 Selenium 离线 headless smoke CI，并记录跨目录 Dependabot 目录→workflow 映射、分组策略和合并门禁。PR 与各项目 CI 结果待补。 | Fixing |
