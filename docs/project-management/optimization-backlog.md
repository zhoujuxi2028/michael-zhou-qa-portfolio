# 仓库优化 Backlog（Optimization Backlog）

> **范围:** 仓库级优化工作项（CI / 代码 / 文档 / 卫生）  
> **编号:** `OPT-NNN` 全局递增，后续审计续号，永不复用；真正失效类同步登记 [defect-register](defect-tracking/defect-register.md)（`PDEF-NNN`）  
> **状态:** `Planned` → `In progress` → `Done` / `Issue`（已转 GitHub Issue）/ `Won't fix`

## 审计批次

| 批次 ID | 日期 | 方法 | 发现 | 本轮处理 |
|---------|------|------|------|----------|
| AUDIT-2026-11-24 | 2026-11-24 | 3 路只读审计（CI workflows / 子项目代码 / 文档与卫生） | 约 70 项 | Batch A + D；其余转 Issue |
| AUDIT-2026-12-06 | 2026-12-06 | AI-lab 三项目自测复查（测试有效性 / 覆盖率盲区 / 覆盖率门禁） | 3 项 | 登记 Batch F（OPT-059 ~ OPT-061） |
| AUDIT-2027-01-01 | 2027-01-01 | 全量 workflow 只读巡检（31 文件 / 4817 行：触发 / paths / 超时 / 权限 / composite / action 版本 / 产物保留） | 4 项新 OPT + 11 项既有 OPT 剩余复核 | 登记 Batch G（OPT-062 ~ OPT-065）；跟踪 [#1178](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1178) |

批次分组：**A** 自动化失效 · **B** CI 加固/提速 · **C** 仓库卫生 · **D** 文档一致性 · **E** 文档可信度与展示 · **G** CI workflow 巡检 · **I** 大改动（仅开 Issue）

## Batch A — 自动化失效（PR #903 `a8080b78` 已合并）

| OPT | PDEF | 问题 | 证据 | 修复 | 状态 |
|-----|------|------|------|------|------|
| OPT-001 | PDEF-023 | Dependabot 20/22 个 `directory:` 指向目录迁移前旧路径 | #847（2026-11-08）迁入 `projects/<cat>/` 后，子项目 Dependabot PR 停在 2026-11-03 | 全部改为新路径 | Done（#903） |
| OPT-002 | PDEF-023 | 新项目无 Dependabot 条目 | sql / ivi / diag / av 均无 pip 条目 | 新增 4 个 pip 条目 | Done（#903） |
| OPT-003 | PDEF-024 | CODEOWNERS 路径全部过期，且缺新项目 | `/iwsva-cypress-e2e/` 等根路径不存在 | 改为新结构 + 补全 | Done（#903） |
| OPT-004 | PDEF-025 | `k8s-ci.yml` build-status 不因 unit-tests 失败/取消而失败 | 仅判断 `code-quality.result == failure` | 任一 needs 非 success 即失败 | Done（#903） |
| OPT-005 | PDEF-026 | `setup-node-project` 的 `npm ci \|\| npm install` 掩盖 lockfile 漂移 | `action.yml` L32 | 去掉 fallback | Done（#903） |

## Batch D — 文档一致性（PR: `docs/consistency-sync`）

| OPT | 问题 | 证据 | 修复 | 状态 |
|-----|------|------|------|------|
| OPT-006 | label-strategy / workaround-tracking 路径错误 | `CLAUDE.md` / `README.md` 写 `docs/guides/`，实际 `docs/process/` | 修正路径 | Planned |
| OPT-007 | sql-testing-demo CLAUDE.md 列为 "—" | 文件实际存在 | 填写链接 | Planned |
| OPT-008 | `docs/` 下 8 个相对链接断链 | grafana-sqlite plan ×2、learning/phase2 ×4、label-strategy、req-template | 修正或删除 | Planned |
| OPT-009 | [#972](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/972) | Portfolio 测试数声明不一致；本次确认 SID IAM 为 168 个 pytest case（Auth 56 / Data 44 / AI 43 / Contract 25）；security / perf / diag / AV / IWSVA 数字仍需各自 collect-only 核实 | [SID IAM README](../../projects/platform/sid-iam-testing-platform/README.md)、[历史测试报告](../../projects/platform/sid-iam-testing-platform/docs/qa/test-cases/TEST-REPORT.md)、[CI workflow](../../.github/workflows/sid-iam-ci.yml)；未核实项目保留待办 | `pytest --collect-only -q` 在 CI / 项目环境复核 |
| OPT-010 | 端口表缺 80 / 4444 / 4566；README 副本不全 | compose 文件映射 DVWA / Selenium Grid / LocalStack | 补全并排序，README 改链接 | Planned |
| OPT-011 | README 表格断裂、重复段、分类不一 | L144 空行；L220 重复 "GitHub Actions"；sql 分类 系统测试 vs 数据库测试 | 修正 | Planned |
| OPT-012 | CLAUDE.md Python venv/pytest 段重复 3 处 | "Virtual Environment" / "Python Projects" / "Python 项目" | 合并 | Planned |
| OPT-013 | AGENTS.md 项目数过期 | "~12" vs 实际 17 | 更新 | Planned |

## Batch I — 大改动（仅开 Issue）

| OPT | 主题 | 要点 | 状态 |
|-----|------|------|------|
| OPT-014 | Node 18/20 → 22 LTS | 13 处 Node 18（perf / soak / microservice / composite 默认值）；cicd-demo `.nvmrc` 20；需先核对 `engines` | Done（[#1197](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1197)） |
| OPT-015 | Python 工具链统一 | 统一 ruff + ruff format；拆 requirements-dev；`>=` 改 `==`（security / sql / robot）；4 个项目补 pyproject | Planned |
| OPT-016 | Actions SHA pin | 第三方 action（trivy / sbom / EnricoMi / kind / zap / bats）固定 SHA；Dependabot github-actions 已存在；#935 已 pin trivy / zap / buildx，余 EnricoMi / sbom / helm / bats / build-push / terraform / kind | Done（[#1195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1195)） |
| OPT-017 | 硬编码等待改条件等待 | iwsva Page Objects `cy.wait(ms)`；selenium / k8s chaos / sid-iam `time.sleep`；cicd-demo `commands.js` | Planned |
| OPT-018 | Batch B 汇总 Issue | 子项 OPT-020 ~ OPT-034 | Planned |
| OPT-019 | Batch C 汇总 Issue | 子项 OPT-035 ~ OPT-052 | Issue #949 |

## Batch B — CI 加固/提速（归属 OPT-018）

| OPT | 问题 | 位置 |
|-----|------|------|
| OPT-020 | 5 个 job 无 `timeout-minutes` — **Done**（#935） | `security-tests.yml` |
| OPT-021 | 无 `timeout-minutes` — **Done**（[#1183](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1183)） | `api-testing-ci.yml`、`k8s-ci.yml` build-status、`setup-labels.yml` |
| OPT-022 | `paths:` 未含 `.github/actions/**`，composite 变更不触发 — **Done**（[#1183](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1183)） | api / k8s / microservice / playwright / perf / soak |
| OPT-023 | PR `paths:` 未含 workflow 自身 — **Done**（#929 k8s-ci、#935 security-scan） | `k8s-ci.yml`、`security-scan.yml` |
| OPT-024 | 过期分支触发 `feature/performance-testing` — **Done**（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)） | `performance-ci.yml` |
| OPT-025 | Playwright 浏览器无缓存 | `playwright-ci.yml` |
| OPT-026 | Docker 构建无层缓存 | `security-scan.yml`、`docker-tests.yml` |
| OPT-027 | setup 三步重复 5 次，未用 composite（需先加 `node-version-file` 输入） — **Done**（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)） | `cicd-demo-pr.yml`、`cicd-demo-deploy.yml`、`security-scan.yml` |
| OPT-028 | setup-python 块重复约 12 次，未用 composite — **Done**（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)） | sql / ai / diag / av / ivi / robot / selenium |
| OPT-029 | `rebot ... \|\| true` 掩盖合并失败 — **Done**（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)） | `robot-framework-ci.yml` |
| OPT-030 | summary 下载 `continue-on-error` 静默空表 — **Done**（#935，缺报告改为 warning 行） | `security-tests.yml` |
| OPT-031 | `npm audit` 重复执行且二次掩盖 — **Done**（#935，单次 JSON 运行并记录退出码） | `security-scan.yml` |
| OPT-032 | 权限过宽 — **Done**（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)，`pull-requests: write` 移出；`checks: write` 收敛到 `docker-tests` job） | `docker-tests.yml`、`setup-labels.yml` |
| OPT-033 | 22/35 个 `upload-artifact` 无 `retention-days` — **Done**（[#1195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1195)，全库 36 处均已有） | 多个 workflow |
| OPT-034 | composite 用 `setup-node@v6`，workflow 用 `@v7`；selenium-demo 无 CI — **Done**（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)，默认 node 18 留 OPT-014） | `setup-node-project/action.yml`、`.github/workflows/` |

## Batch C — 仓库卫生（归属 OPT-019）

| OPT | 问题 | 位置 |
|-----|------|------|
| OPT-035 | Newman 报告 / 日志已提交（约 5 MB） — **Done**（本 PR，删除 15 个文件约 6.7 MB，补 `.gitignore`） | `api-testing-demo/{reports,logs,newman}/` |
| OPT-036 | Obsidian 个人文件误提交 — **Done** | `.obsidian/*.json`、`未命名.canvas`、`2026-11-19.md`（commit `8a9fac73`）；已移除并加入 `.gitignore` |
| OPT-037 | 运行产物已提交 — **Done**（本 PR 删除根目录 `logs-stage4/*.log`；security `zap_*.html` 已于 #934 删除；k8s `hpa-stress/` 24 KB 为 README/WBS 引用的样例数据，保留，Won't fix） | k8s `reports/hpa-stress/`、security `reports/zap_*.html`、`docs/qa/reports/logs-stage4/*.log` |
| OPT-038 | `.gitignore` 缺口 + 过期路径 — **Done**（本 PR 补 `.env`/`.coverage`/`htmlcov/`/`allure-*`；`.obsidian/`/`*.canvas` 已于 #944 加入；旧 `.claude/` 路径改为 `**/.claude/settings.local.json`） | 缺 `.obsidian/`、`*.canvas`、`.env`、`htmlcov/`、`allure-results/` 等；`security-testing-demo/.claude/` 旧路径 |
| OPT-039 | `pytest.ini` 与 `[tool.pytest.ini_options]` 并存，后者被忽略 — **Done**（删除被忽略的 pyproject 段，收集数不变） | k8s、sid-iam、selenium |
| OPT-040 | 18 个废弃 Cypress 文件 — **Done**（删除 `archive/`） | `iwsva-cypress-e2e/archive/` |
| OPT-041 | 双 `conftest.py` — **Done**（根 conftest → `pytest.ini` `pythonpath`） | `av-testing-demo/` 根 + `tests/` |
| OPT-042 | dev 草稿测试已提交 — **Done**（删除 `tests/dev/` 及脚本引用） | `selenium-demo/tests/dev/` |
| OPT-043 | 空 `.worktrees/` 残留 — **Done**（本地空目录，未入库，已删除；`.gitignore` 已含 `.worktrees/`） | 仓库根 |
| OPT-044 | `mapfile` 不兼容 macOS bash 3.2 — **Done**（改 `while read`，bash 3.2 / 5.3 验证） | `scripts/check-markdown-links.sh` |
| OPT-045 | `proj:` labels 11 个 vs 17 个项目 — **Done**（补到 18 个，与项目表一致） | `setup-labels.yml` |
| OPT-046 | 标准 `docs/` 模板未对齐 — **Done**（9 个项目 `git mv` + 链接重写；llm-agent 随 OPT-050） | api / playwright / selenium / sid-iam / iwsva / cicd / k8s / robot / ai / llm-agent |
| OPT-047 | 缺 CLAUDE.md 与 `docs/` — **Done** | `av-testing-demo` |
| OPT-048 | 运行时 `pytest.skip` 过多，可能空跑绿灯 — **Done**（`K8S_REQUIRE_CLUSTER` + `K8S_MAX_SKIPS=6` 护栏） | `k8s-auto-testing-platform/tests/` |
| OPT-049 | 永不执行的 skip 测试 + 非 strict xfail — **Done**（#937 `xfail_strict = true`；#943 删除不可执行的 SEC-AUTH-002/004 并移入文档） | `security-testing-demo/tests/test_auth.py` |
| OPT-050 | 无测试 — **Done**（31 个离线单测 + docs/qa） | `llm-agent-tutorial` |
| OPT-051 | iwsva "77 tests" 为文档用例数，非自动化数（随 OPT-009 一并处理） — **Done**（自动化 116 / 文档 77） | `iwsva-cypress-e2e/README.md` |
| OPT-052 | ruff 已配置但未声明依赖 — **Done**（`ruff==0.17.6`） | `security-testing-demo` |

## Batch E — 文档可信度与展示（Issue #972）

| OPT | 类型 | 问题 | 证据 / 本轮处理 | 后续 / 验证 | 状态 |
|-----|------|------|-----------------|-------------|------|
| OPT-053 | 缺陷 | Playwright 文档把三浏览器历史结果描述为当前 CI 结果；workflow 当前仅运行 Chromium | [README](../../projects/functional/playwright-demo/README.md)、[历史报告](../../projects/functional/playwright-demo/docs/qa/test-cases/TEST_REPORT.md)、[workflow](../../.github/workflows/playwright-ci.yml)；更正口径并保留历史来源 | 当前 CI 运行与 artifact 提供最新验证证据 | Done |
| OPT-054 | 缺陷 | SID IAM / Playwright 快速开始包含迁移前目录；根 README 使用占位路径 | [根 README](../../README.md)、[SID IAM README](../../projects/platform/sid-iam-testing-platform/README.md)、[Playwright README](../../projects/functional/playwright-demo/README.md) 已改为仓库实际路径和锁文件安装命令 | 复制命令并运行 `bash scripts/check-markdown-links.sh` | Done |
| OPT-055 | 缺陷 | QUALITY-METRICS 的 2026-Q2 数据被标成当前状态且宣称每周更新 | [QUALITY-METRICS](../QUALITY-METRICS.md) 标注数据截至 2026-05-25 的历史快照；导航与架构说明已同步 | 指标刷新机制另列 OPT-056 | Done |
| OPT-056 | enhancement | 指标采集、截止日期和更新自动化范围待设计 | 本轮仅澄清快照状态，不实现自动化 | 单独设计采集源、更新触发、审计和失败处理 | [#976](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/976) |
| OPT-057 | enhancement | 首页缺少统一的重点项目导航 | [根 README](../../README.md) 增加代表项目入口，保留完整分类目录 | 后续可根据 portfolio 目标复核排序 | Done |
| OPT-058 | enhancement | 旗舰案例的证据、限制和复现入口不集中 | [根 README 案例](../../README.md#performance-testing-highlights--性能测试亮点) 汇总问题、方法、结果、限制和复现入口 | 测试结果以链接报告和可复现命令为证，不以首页文字代替 | In progress（#977 已由 PR #979 修复；待确定复现目标 VUs 后取证） |

## Batch F — AI-lab 测试有效性（AUDIT-2026-12-06）

| OPT | 项目 | 缺口与证据 | 改进 | 验收 | 状态 |
|-----|------|-----------|------|------|------|
| OPT-059 | vibe-testing-demo | 变异门禁只注入一种缺陷（账号锁定阈值 5），仅 VT-INT-03 失败；其余 6 条生成用例在 mutant 版本下照常通过，从未被证明能抓缺陷（[test-plan](../../ai-lab/vibe-testing-demo/docs/qa/test-plan.md)、[check-mutant.mjs](../../ai-lab/vibe-testing-demo/scripts/check-mutant.mjs)） | 为 7 条 v1 用例各配一个对应变异（登录成功文案、错误密码提示、新增、完成、删除、空输入校验），逐条执行并汇总 | 每个变异只让目标用例失败、其余通过；`npm run test:mutant` 输出 7 组结果；`check-mutant.mjs` 的失败路径有单测 | Done（[#1018](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1018)） |
| OPT-060 | ai-testing-platform | `src/llm_evaluator/quality.py` 覆盖率 28.00%（25 行中 18 行未覆盖，12–68 行），`evaluate()` 只被 25 个 `llm` 用例覆盖，而 CI 用 `-m "not llm"` 排除它们（[quality.py](../../ai-lab/ai-testing-platform/src/llm_evaluator/quality.py)、[CI](../../.github/workflows/ai-testing-ci.yml)） | 用 mock 的 `GEval` / `AnswerRelevancyMetric` / `ContextualPrecisionMetric` 补离线单测：无 key、无 context、有 context、reason 传递、阈值字段 | `pytest -m "not llm"` 下 quality.py 覆盖率 ≥ 90%；总覆盖率保持 ≥ 85%；不联网、不需要 API key | Done（[#1017](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1017)） |
| OPT-061 | llm-agent-tutorial | `requirements-dev.txt` 只有 pytest/ruff，没有 `pytest-cov`；CI 未运行 `--cov`。test-plan 中"离线 80% 行覆盖率"是一次性手工测量值，回归无门禁（[requirements-dev.txt](../../ai-lab/llm-agent-tutorial/requirements-dev.txt)、[CI](../../.github/workflows/llm-agent-tutorial-ci.yml)、[test-plan](../../ai-lab/llm-agent-tutorial/docs/qa/test-plan.md)） | 增加固定版本 `pytest-cov`；CI 运行 `python -m pytest --cov=mini_agent --cov-fail-under=80` | CI 输出覆盖率并在低于 80% 时红灯；本地一条命令可复现 | Done（[#1016](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1016)） |

## Batch G — CI workflow 巡检（AUDIT-2027-01-01，[Issue #1178](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1178)）

新登记：

| OPT | 优先级 | 问题与证据 | 修复建议 | 验收 | 状态 |
|-----|--------|-----------|---------|------|------|
| OPT-062 | P0 | `push` 挂工作分支 + `pull_request` 同时触发，且 `concurrency.group: xxx-${{ github.ref }}` 在 push（`refs/heads/*`）与 PR（`refs/pull/N/merge`）属不同组不互消 → 同一提交双跑：`ai-testing-ci.yml`、`sql-testing-demo-ci.yml`、`static-analysis-ci.yml`（注释自述去重，但 `feature/*`/`chore/*`/`test/*` 仍在）、`robot-framework-ci.yml`、`sid-iam-ci.yml`、`performance-ci.yml` | `push.branches` 收敛为 `[main]`，或 concurrency group 改用 `${{ github.event.pull_request.number || github.ref }}`（同 `repo-meta-ci.yml`） | PR 分支推送只产生 1 个 run | Done（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)） |
| OPT-063 | P0 | `push`/`pull_request` 无 `branches` 过滤，任意分支 push 均触发：`diag-log-triage-ci.yml`、`ivi-integration-ci.yml`、`selenium-demo-ci.yml`、`copilot-setup-steps.yml` | 补 `branches: [main]`（手动场景走 `workflow_dispatch`） | 非 main 分支 push 不触发 | Done（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)） |
| OPT-064 | P0 | `paths` 未含 workflow 自身（只改 CI 文件不触发验证），违背 `ci-workflow-verification-checklist.md`：`ai-testing-ci.yml`、`sql-testing-demo-ci.yml`（`repo-meta-ci.yml` 由 `.github/**` 覆盖） | 补 `.github/workflows/<自身文件>` | 单独改 workflow 文件触发自身 CI | Done（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)） |
| OPT-065 | P2 | `copilot-setup-steps.yml` `node-version: "20"` 与其它项目 22 不一致、无顶层 concurrency；`security-scan.yml` L63 硬编码 `node-version: '20'`（`infra/cicd-demo/.nvmrc` = 20.20.0，应读 `.nvmrc`；与 OPT-027 同处，转 composite 时一并解决） | `copilot-setup-steps` 对齐 node 版本并补 concurrency；`security-scan` 改用 `node-version-file` | 配置一致 | Done（[#1195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1195)；`security-scan` 部分已随 [#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184) 完成） |

既有 OPT 复核剩余项（2027-01-01 巡检确认仍未关闭，沿用原编号不重复登记）：

无（OPT-014 已由 [#1197](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1197) 完成）。

实施分批（2027-01-01 确认，细节见 [Batch G 实施计划](../design/plans/2027-01-01-workflow-audit-batch-g.md)）：

| 批次 | 范围 | 关键前置 / 注意 |
|------|------|----------------|
| PR-1 触发与并发 | OPT-062 + OPT-024 + OPT-063 + OPT-064 | `push.branches` 统一收敛 `[main]`；补 3 个缺失的 `workflow_dispatch`（diag / ivi / selenium）；PR 分支验证仍由 `pull_request` 事件承担，dispatch 仅用于手动补跑；`static-analysis-ci` 注释同步修正 |
| PR-2 路径与超时 | OPT-022（6 文件）+ OPT-021 | 与 PR-1 在 `performance-ci` 重叠加接口 → PR-1 合并后 rebase |
| PR-3 一致性 | OPT-028 + OPT-027 + OPT-034 + OPT-029 + OPT-032 | 前置：`setup-node-project` 增加 `node-version-file` 输入（与 OPT-034 同文件）；`security-scan` 转 composite 读 `.nvmrc`（覆盖 OPT-065 该文件部分）；composite 默认 `node-version` 留 OPT-014；`av-testing-demo` 无 `.python-version`、`ivi` 用 matrix 需传参 |
| PR-4 加固 | OPT-016 + OPT-033 + OPT-065 | 第三方 action pin SHA 并注释版本号（Dependabot github-actions 已覆盖）；OPT-065 剩 `copilot-setup-steps` |
| 独立 PR（最后，高风险） | OPT-014 Node 18→22 | 前置：`test-linux.sh` 写死 `node:18-slim` 且只测 perf，需参数化；`microservice-testing-platform` 有 `better-sqlite3` 但无 Linux 验证脚本，需补等效验证 |

## 变更日志

| 日期 | 变更 |
|------|------|
| 2026-11-24 | 创建；登记 AUDIT-2026-11-24 共 52 项（OPT-001 ~ OPT-052）；Batch A 开工 |
| 2026-11-26 | 状态同步：OPT-020/023/030/031/049 Done（#929/#934/#935/#937/#943）、OPT-016 In progress；Batch C 清理 OPT-035/037/038/043 Done；OPT-019 → #949 |
| 2026-11-30 | 收口 Batch A：OPT-001 ~ OPT-005 核实修复已随 #903 合并，状态 → Done；PDEF-023 ~ PDEF-026 同步关闭 |
| 2026-12-01 | Issue #972：更新 OPT-009 测试统计口径，新增 Batch E（OPT-053~058）；文档改动及运行时验证继续由本 Issue / PR 跟踪 |

| 2026-12-02 | Batch E 收口：OPT-053/054/055/057 → Done（PDEF-027~030 关闭）；OPT-056 → #976；OPT-058 实跑 `capacity:test` 发现 k6 先于服务器运行且退出 0，→ Blocked（#977） |
| 2026-12-03 | OPT-058：#977 已由 PR #979 修复并本地验证（退出码透传），Blocked → In progress；根 README 移除已知问题提示，补充默认 5000 VUs 超出安全容量说明 |
| 2026-12-06 | AUDIT-2026-12-06：三项目自测复查，登记 Batch F（OPT-059 ~ OPT-061）；初始均为 Planned，按项推进 |
| 2026-12-06 | OPT-061 → Done（#1016）：llm-agent 增加 `pytest-cov` 与 CI ≥80% 覆盖率门禁，新增 3 个离线用例（35 passed，81.50%） |
| 2026-12-06 | OPT-060 → Done（#1017）：ai-testing 用 mock 覆盖 `quality.py`（28.00% → 100%），新增 3 个离线用例（223 passed，总覆盖率 94.40%） |
| 2026-12-06 | OPT-059 → Done（#1018）：vibe 为 7 条生成用例各配一个变异，`test:mutant` 验证每个变异只让目标用例失败；删除独立 `app/mutant`，改用 `scripts/mutants.mjs` 注入 |
| 2027-01-01 | AUDIT-2027-01-01：全量 31 个 workflow 只读巡检；登记 Batch G（OPT-062 ~ OPT-065）并复核 OPT-014/016/021/022/024/027/028/029/032/033/034 剩余项；跟踪 [#1178](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1178) |
| 2027-01-01 | Batch G 计划落盘：OPT-022 移出 `nightly-soak` / `llm-agent-integration`（均无 push/PR，不适用，有效 6 文件）；OPT-065 增补 `security-scan.yml`（对齐 `.nvmrc`）；新增实施分批 PR-1 ~ PR-4 + OPT-014 独立 PR（[实施计划](../design/plans/2027-01-01-workflow-audit-batch-g.md)） |
| 2027-01-01 | Batch G PR-1 合并（[#1181](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1181)）：OPT-062 / 024 / 063 / 064 → Done（10 个 workflow：`push.branches` 收敛 `[main]`、补 `branches` 过滤与 3 个 `workflow_dispatch`、`paths` 补 workflow 自身） |
| 2027-01-01 | Batch G PR-2 合并（[#1183](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1183)）：OPT-022 / 021 → Done（6 个 workflow paths 补 `.github/actions/**`；`api-testing-ci` 2 job、`k8s-ci` build-status、`setup-labels` 补 `timeout-minutes`） |
| 2027-01-01 | Batch G PR-3 合并（[#1184](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1184)）：OPT-028 / 027 / 034 / 029 / 032 → Done（13 文件：`setup-node-project` 加 `node-version-file` 输入并升级 `setup-node@v7`；cicd-demo-pr ×4 / deploy / security-scan 转 setup-node composite（security-scan 读 `.nvmrc`）；7 个 Python workflow 共 13 处转 setup-python composite 并补 `.github/actions/**` paths；删 robot `rebot \|\| true`；`setup-labels` 删 `pull-requests: write`、`docker-tests` 顶层权限收敛至 job 级 `checks: write`） |
| 2027-01-01 | Batch G PR-4 合并（[#1195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1195)）：OPT-016 / 033 / 065 → Done（11 文件：8 个第三方 action 固定 SHA（`azure/setup-helm`、`anchore/sbom-action`、`docker/login-action`、`docker/build-push-action`、`hashicorp/setup-terraform`、`EnricoMi/publish-unit-test-result-action`、`helm/kind-action`、`bats-core/bats-action`）；5 文件 10 处 `upload-artifact` 补 `retention-days`；`copilot-setup-steps` node 20→22 并补顶层 concurrency） |
| 2027-01-02 | Batch G 独立 PR 合并（[#1197](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1197)，merge `b9e0b834`）：OPT-014 → Done（Node 18→22 LTS：`performance-ci` 9 处、`microservice-ci` 2 处、`nightly-soak` 2 处与 `setup-node-project` 默认值升级 22；`test-linux.sh` 参数化默认 node:22 并挂载仓库根，新增 `microservice-testing-platform` Linux 验证脚本；#1178 收口） |
