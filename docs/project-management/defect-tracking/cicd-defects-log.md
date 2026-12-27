# 跨项目 CI / 依赖缺陷笔记

> 本文件记录跨项目 CI、依赖治理问题；每条 `DEF-NNN` 与 Portfolio 主表 `PDEF-NNN`、GitHub Issue 互相引用。

| DEF ID | PDEF ID | Issue | 发现日期 | 项目 / 范围 | 问题与当前处置 | 状态 |
|--------|---------|-------|----------|-------------|----------------|------|
| DEF-025 | [PDEF-037](defect-register.md#2-活跃缺陷登记表active-defects) | [#1159](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1159) | 2026-12-27 | `api-testing-demo` + `cicd-demo` / npm dev dependencies | `newman-reporter-htmlextra` 与 `postman-runtime` 的锁定版本引入 Handlebars 4.7.7 / 4.7.8；两项目增加 `overrides.handlebars = 4.7.10`，待 Node 20/22 CI、合并及 GitHub alert 状态核验。详见 [RCA](../postmortems/RCA-2026-12-27-PDEF-037-handlebars-security-alerts.md)。 | Fixing |
