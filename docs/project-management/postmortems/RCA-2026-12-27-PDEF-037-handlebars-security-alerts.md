# RCA-2026-12-27-PDEF-037：两项目 Handlebars 安全告警

> **状态：** PR #1160 已合并，20/20 CI checks 成功，20 条跟踪告警 fixed；PDEF-037 / Issue #1159 已关闭。
> **关联：** PDEF-037 / DEF-025 / [Issue #1159](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1159)

## 影响与复现

Issue #1159 在 2026-12-27 记录两个项目共 20 条开放 Dependabot 告警：6 critical、6 high、6 medium、2 low。审计复现时，`projects/functional/api-testing-demo` 有 25 项审计结果（critical 1），`infra/cicd-demo` 有 24 项（critical 1）；两个 critical 均来自 Handlebars。

| 清单 | 告警 ID（按 issue 创建时的严重度分组） |
|------|------------------------------------|
| API critical / high / medium / low | #149、#119、#118 / #150、#148、#91 / #151、#147、#95 / #94 |
| CICD critical / high / medium / low | #73、#40、#39 / #74、#72、#20 / #75、#71、#23 / #22 |

锁文件显示的受影响路径为 `newman-reporter-htmlextra@1.23.1 → handlebars@4.7.7`，以及 `newman@6.2.3 → postman-runtime@7.39.1 → handlebars@4.7.8`。可用修复版本为 Handlebars 4.7.10。Issue 所列 ID 与严重度来自创建时快照；本次 GitHub Dependabot Alerts API 查询返回 HTTP 404，因此无法刷新每个 alert 的当前状态或将 ID 与依赖路径逐条对应。合并后仍须从 GitHub 告警页确认。

## 根因

上游 reporter 与 Postman runtime 版本将 vulnerable Handlebars 作为传递依赖固定在旧版本；普通依赖更新配置不会改写这些精确锁定的传递依赖。`npm audit fix` 提议降级 Newman 主版本，不是兼容的最小修复路径。

## 修复与验证

两个项目的 `package.json` 增加精确 override `handlebars: 4.7.10`，并同步 lockfile；不改上游包版本，也不单独手改 lockfile。

| 验证 | 结果 |
|------|------|
| 两项目 `npm audit --audit-level=critical --json` | 退出成功；修复后 Handlebars 不再产生审计告警；其他依赖告警仍存在且不属于本 issue |
| API `npm run validate` | 通过 |
| API `npm test`（先启动 `npm run server:test`） | 通过：65 requests、316 assertions、0 failures |
| CICD `npm run lint` | 通过，2 个既有 warning |
| CICD `npm run test:newman` | 通过：7 requests、18 assertions、0 failures |
| CICD `npm run validate` | 本机未能验证：环境为 Node 26.15.0，项目 `.nvmrc` 要求 20.20.0；等待 PR CI 使用项目 Node 版本验证 |
| GitHub PR CI / 默认分支 Dependabot 状态 | 待执行 |

CI 工作流证据：API workflow 使用 Node 22 并运行 `npm ci` / `npm run validate`；CICD workflow 依照 `.nvmrc` 执行 `npm ci`，其现有 audit gate 使用 `--omit=dev`，不覆盖本次 dev dependency 告警。本次未扩大范围修改共享 workflow；npm overrides 与 lockfile 已用于本地审计和项目测试，指定 Node 版本下的 `npm ci` 仍待 PR CI 验证。

## 漏出阶段与改进

- **测试 / 依赖监控阶段：** CICD PR 的 `npm audit --omit=dev` 排除 dev dependencies（`.github/workflows/cicd-demo-pr.yml:176-177`），API workflow 没有全依赖 audit step；这些 Handlebars 告警由 Dependabot 告警跟踪，而未被项目 CI 阻断。
- **已落地的防回归措施：** 两个 manifest 中的精确 npm override 让后续 `npm ci` / lockfile 更新继续解析到修复版；Issue #1159 的本地 `npm audit` 与 PR CI 验证分别覆盖依赖树和锁文件安装。
- **流程改动：** 本次不改共享 CI 门禁；仅凭本 issue 的修复范围无法批准改变两个项目的持续集成策略。后续若需让 CI 对所有 dev dependency 安全告警阻断，应单独评审其对现存其他告警的影响。

## 遗留项

PR #1160 已合并，API 与 CICD 项目的 critical audit 均为 0；GitHub Dependabot API 已确认 issue 跟踪的 20 条告警均为 fixed。其他 non-Handlebars 的 npm audit / Dependabot 告警不属于本 RCA。
