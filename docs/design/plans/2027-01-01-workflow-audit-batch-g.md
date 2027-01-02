# AUDIT-2027-01-01 / Batch G 实施计划：按触发面分批修复 workflow 巡检问题

> 阶段：需求 + 设计（2027-01-01 确认）。Issue：[#1178](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1178)。台账：[optimization-backlog.md](../../project-management/optimization-backlog.md) Batch G。
> 原则：按触发面分批（触发 → 路径/超时 → 一致性 → 加固 → 运行时升级），顺序合并、每批一个 PR；不改 workflow 文件名（workflow-doc sync 不需要新注册）。

## 1. 范围

31 个 workflow 全量巡检（4817 行）的收口项：新登记 OPT-062 ~ OPT-065 + 既有 OPT 剩余项（OPT-014 / 016 / 021 / 022 / 024 / 027 / 028 / 029 / 032 / 033 / 034）。

## 2. 已核实的计划依据

| 结论 | 证据 |
|------|------|
| OPT-022 对 `nightly-soak`、`llm-agent-integration` 不适用 | 两文件仅 `schedule` + `workflow_dispatch` 触发，无 push / pull_request，也没有 `paths:` 块（虽调用 composite，但无 paths 可补） |
| OPT-022 有效 6 文件 | node：`api-testing-ci`、`microservice-ci`、`performance-ci`、`playwright-ci`、`vibe-testing-ci`；python：`k8s-ci` |
| `security-scan.yml` 的 node `'20'` 应读 `.nvmrc`，不是改成 22 | `security-scan.yml` L63 硬编码 `node-version: '20'`；`infra/cicd-demo/.nvmrc` = `20.20.0`，`cicd-demo-pr/deploy` 已用 `node-version-file` |
| 缺 `workflow_dispatch` 的正好 3 个 | `diag-log-triage-ci`、`ivi-integration-ci`、`selenium-demo-ci`（`copilot-setup-steps` 已有） |
| OPT-027 前置：composite 需新增 `node-version-file` 输入 | `cicd-demo-pr/deploy` 用 `node-version-file: infra/cicd-demo/.nvmrc`；`setup-node-project/action.yml` 当前只有 `node-version` |
| OPT-034 默认值不在 PR-3 改 | 13 个 `setup-node-project` 调用点全部显式传 `node-version`，默认 `'18'` 无调用方依赖；版本统一归口 OPT-014 |
| OPT-028 适配差异 | `av-testing-demo` 无 `.python-version`（CI 显式 `'3.12'`）；`ivi-integration-lab` 用 `matrix.python-version`；`robot-framework-demo` 安装仅 `pip install -r requirements.txt`；其余 4 个有 `.python-version` + `requirements.txt` |
| OPT-014 前置风险 | 通用：`projects/platform/performance-testing-platform/scripts/test-linux.sh` 写死 `node:18-slim` 且只测 perf；`microservice-testing-platform` 有 `better-sqlite3 12.11.1` 但无 Linux 验证脚本 |

## 3. 分批

### PR-1 — 触发与并发（P0）：OPT-062 + OPT-024 + OPT-063 + OPT-064

> 状态：Done（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)）。10 文件已改；PR 分支 push 无 `push` 事件 run（仅 `pull_request`），PR 事件自动触发 10 个改动 workflow。

- 10 文件：`ai-testing-ci`、`sql-testing-demo-ci`、`static-analysis-ci`、`robot-framework-ci`、`sid-iam-ci`、`performance-ci`、`diag-log-triage-ci`、`ivi-integration-ci`、`selenium-demo-ci`、`copilot-setup-steps`
- 改动：
  - `push.branches` 统一收敛为 `[main]`（`performance-ci` 同时移除旧分支 `feature/performance-testing`，其 `pull_request.branches` 同步收敛）
  - 4 个无分支过滤的补 `branches: [main]`（OPT-063）
  - 3 个缺 `workflow_dispatch` 的补上（diag / ivi / selenium）
  - `ai-testing-ci`、`sql-testing-demo-ci` 的 `paths` 补自身 workflow 文件（OPT-064）
  - `static-analysis-ci` 的"已去重"注释同步修正
- 注意：收敛后 PR 分支由 `pull_request` 事件自动验证（目标 main），`workflow_dispatch` 仅用于手动补跑任意分支；移除 `copilot/*` push 触发后，Copilot agent 走 PR 流程仍会被覆盖
- 验证：改过触发器的 workflow 逐个 `gh workflow run <wf> --ref <branch>`；合并后在 main 上观察 push 触发

### PR-2 — 路径与超时（P0）：OPT-022（6 文件）+ OPT-021

> 状态：Done（[#1183](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1183)）。7 文件已改；6 个 workflow paths 补 `.github/actions/**`；`api-testing-ci`（validate 10 / api-tests 15）、`k8s-ci` build-status（5）、`setup-labels`（5）补 `timeout-minutes`。

- 6 文件 `paths` 补 `.github/actions/**`：`api-testing-ci`、`microservice-ci`、`performance-ci`、`playwright-ci`、`vibe-testing-ci`、`k8s-ci`
- `timeout-minutes`：`api-testing-ci.yml`（全部 job）、`k8s-ci.yml` build-status、`setup-labels.yml`
- 注意：与 PR-1 在 `performance-ci` 重叠加接口 → PR-1 合并后 rebase

### PR-3 — 一致性（P1）：OPT-028 + OPT-027 + OPT-034 + OPT-029 + OPT-032

> 状态：Done（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)）。13 文件已改；`setup-node-project` 新增 `node-version-file` 并升级 `setup-node@v7`；cicd-demo-pr（4 处）/ cicd-demo-deploy / security-scan（读 `.nvmrc`）转 setup-node composite；7 个 Python workflow（13 处）转 setup-python composite 并补 `.github/actions/**` paths；`robot-framework-ci` 删 `rebot || true`；`setup-labels` / `docker-tests` 权限收敛。

- 顺序：先改 `.github/actions/setup-node-project/action.yml`（加 `node-version-file` 输入 + `setup-node@v6 → @v7`），再改调用方
- OPT-028（7 文件转 `.github/actions/setup-python-project`）：`ai-testing-ci`、`av-testing-ci`、`diag-log-triage-ci`、`ivi-integration-ci`、`robot-framework-ci`、`selenium-demo-ci`、`sql-testing-demo-ci`；`av-testing-demo` 显式传 `python-version: '3.12'`（或补 `.python-version`），`ivi` 传 `matrix.python-version`
- OPT-027：`cicd-demo-pr`（同块 ×4）、`cicd-demo-deploy`、`security-scan` 转 composite；`security-scan` 用 `node-version-file: infra/cicd-demo/.nvmrc`（一并覆盖 OPT-065 的 security-scan 部分）
- OPT-029：删除 `robot-framework-ci.yml` L124 `|| true`，让 rebot 合并失败暴露
- OPT-032：`setup-labels.yml` 删 `pull-requests: write`；`docker-tests.yml` 顶层权限调整后需 dispatch 实跑验证 EnricoMi action
- 不改 composite 默认 `node-version: '18'`（留 OPT-014）

### PR-4 — 加固（P1 / P2）：OPT-016 + OPT-033 + OPT-065

> 状态：Done（[#1195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1195)）。11 文件已改；8 个第三方 action 固定 SHA 并注释版本号（6 文件）；5 文件 10 处 `upload-artifact` 补 `retention-days`（全库 36 处均已有）；`copilot-setup-steps` node 20→22 并补顶层 concurrency。

- OPT-016：8 个第三方 action 查 SHA 并 pin，注释版本号（`@<sha> # vX.Y.Z`）：`azure/setup-helm`、`anchore/sbom-action`、`docker/login-action`、`docker/build-push-action`、`hashicorp/setup-terraform`、`EnricoMi/publish-unit-test-result-action`、`helm/kind-action`、`bats-core/bats-action`；`.github/dependabot.yml` 已有 `github-actions`（monthly）持续跟踪
- OPT-033：补 `retention-days` 5 文件（`ai-testing-ci`、`microservice-ci`、`performance-ci`、`security-tests`、`sid-iam-ci`）
- OPT-065 剩余：`copilot-setup-steps.yml` 对齐 node 版本 + 顶层 concurrency

### 独立 PR（最后，高风险）— OPT-014：Node 18 → 22

> 状态：Done（[#1197](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1197)，merge `b9e0b834`，2027-01-02 收口）。13 文件已改：3 个 workflow 共 13 处 `node-version` 18→22、`setup-node-project` 默认值 22；`test-linux.sh` 参数化（`NODE_VERSION` 默认 22、完整 node 镜像、挂载仓库根）；新增 `microservice-testing-platform` Linux 验证脚本；Node 22 Linux 验证 perf 363 / microservice 138 用例全绿。

- 前置 1：`test-linux.sh` 参数化/更新镜像（现写死 `node:18-slim`），验证 perf 平台
- 前置 2：给 `microservice-testing-platform` 补等效 Linux 验证（native dep `better-sqlite3`，现无 test-linux.sh）
- 范围：`performance-ci.yml`（9 处）、`microservice-ci.yml`（2 处）、`nightly-soak.yml`（2 处）、`setup-node-project` 默认值；Node 20 项（cicd `.nvmrc`、`copilot-setup-steps`、`security-scan`）是否同 PR 顺带升级另行确认
- 按 CLAUDE.md：native deps 需 Linux 预验证后才合并

## 4. 通用验收（每个 PR）

- [ ] 按 `docs/process/ci-workflow-verification-checklist.md` 验证改过 workflow 的触发路径（PR / dispatch；push 在合并后观察）
- [ ] `bash scripts/check-workflow-doc-sync.sh --all` 与 repo-meta-ci 的 actionlint 绿灯
- [ ] 合并时更新 `optimization-backlog.md` 对应 OPT 状态并勾选 #1178
