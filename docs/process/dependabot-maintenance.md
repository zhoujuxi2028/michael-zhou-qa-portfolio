# Dependabot 跨目录更新与 CI 验证

## 策略与适用范围

配置来源：[`/.github/dependabot.yml`](../../.github/dependabot.yml)。各生态按月检查更新；分组只用于聚合更新 PR，不代表不同项目必须使用相同版本。每个项目仍独立维护自己的依赖文件、版本约束和测试门禁。

| 生态 | 目录范围 | 分组与例外 |
|------|----------|-------------|
| GitHub Actions | 仓库根目录 | 按 routine（minor/patch）和 major 分组 |
| npm | 根目录、CICD、Playwright、Microservice、API、IWSVA Cypress | routine 不按依赖名跨目录合并；major 按依赖名跨目录分组 |
| npm | Performance Testing Platform | routine / major 分组；`better-sqlite3` 暂停 major 更新，见 DEF-024 |
| Terraform | `infra/cicd-demo/terraform` | 按 routine（minor/patch）和 major 分组 |
| Docker | CICD、K8S app、Microservice 的三个服务、Performance Testing Platform | routine 不按依赖名跨目录合并；major 按依赖名跨目录分组 |
| pip | 下表中的 11 个独立目录 | routine 不按依赖名跨目录合并；major 按依赖名跨目录分组；当前无 pip 忽略规则 |

合并跨目录 Dependabot PR 前，必须核对**每个改动目录**对应的必过工作流均已运行并成功（按 PR 的 `statusCheckRollup` 逐项对照）；不能以 PR 中任意一个绿色检查代表全部项目已验证，`SKIPPED` 的 job 要单独说明原因。各生态目录映射如下。

### pip 更新目录映射

| Dependabot 目录 | 必须验证的工作流 |
|-----------------|------------------|
| `ai-lab/ai-testing-platform` | `ai-testing-ci.yml` |
| `infra/k8s-auto-testing-platform` | `k8s-ci.yml` |
| `infra/k8s-auto-testing-platform/app` | `k8s-ci.yml` |
| `projects/functional/robot-framework-demo` | `robot-framework-ci.yml` |
| `projects/security/security-testing-demo` | `security-tests.yml` |
| `projects/functional/selenium-demo` | `selenium-demo-ci.yml` |
| `projects/platform/sid-iam-testing-platform` | `sid-iam-ci.yml` |
| `projects/database/sql-testing-demo` | `sql-testing-demo-ci.yml` |
| `projects/automotive/ivi-integration-lab` | `ivi-integration-ci.yml` |
| `projects/automotive/diagnostics-log-triage-lab` | `diag-log-triage-ci.yml` |
| `projects/multimedia/av-testing-demo` | `av-testing-ci.yml` |

Selenium CI 运行 lint 和不访问 IWSVA 的 headless Chrome smoke test；`webdriver-manager` 在驱动未缓存且未配置 `CHROMEDRIVER_PATH` 时需要联网。完整 UI/SSH 测试仍需 IWSVA、有效凭据与网络；外部环境不可用时，离线 smoke test 不能被省略或用作完整 E2E 已通过的证据。IVI CI 使用 Python 3.11/3.12 矩阵。

### npm 更新目录映射

| Dependabot 目录 | 必须验证的工作流 |
|-----------------|------------------|
| `/`（根，仅 Husky / lint-staged / commitlint） | `repo-meta-ci.yml`（JSON 解析与元数据校验，无项目测试） |
| `infra/cicd-demo` | `cicd-demo-pr.yml`、`security-scan.yml` |
| `projects/functional/playwright-demo` | `playwright-ci.yml` |
| `projects/platform/microservice-testing-platform` | `microservice-ci.yml` |
| `projects/platform/performance-testing-platform` | `performance-ci.yml`（native 依赖另需项目内 `scripts/test-linux.sh` 预验证） |
| `projects/functional/api-testing-demo` | `api-testing-ci.yml` |
| `projects/functional/iwsva-cypress-e2e` | `iwsva-cypress-e2e-ci.yml`（仅离线 smoke） |

### docker 更新目录映射

| Dependabot 目录 | 必须验证的工作流 |
|-----------------|------------------|
| `infra/cicd-demo` | `cicd-demo-pr.yml`（Build job 构建 `Dockerfile.newman`）、`security-scan.yml`（Trivy 镜像扫描） |
| `infra/k8s-auto-testing-platform/app` | `k8s-ci.yml`（镜像构建在 integration job，仅手动 `workflow_dispatch` `run_integration=true` 时执行，PR 上为 SKIPPED） |
| `projects/platform/microservice-testing-platform/services/*` | `microservice-ci.yml`（工作流不构建镜像，Dockerfile 变更需人工核对） |
| `projects/platform/performance-testing-platform` | `performance-ci.yml`（工作流不构建镜像，Dockerfile 变更需人工核对） |

### GitHub Actions 更新

actions bump 改的是 `.github/workflows/*.yml` 本身：常规 CI workflow 的 `paths` 含自身文件，改动会在 PR 上自动运行；deploy / nightly / 仅 dispatch 的 workflow（`cicd-demo-deploy.yml`、`docker-tests.yml`、`nightly-soak.yml`、`llm-agent-integration.yml`）在 PR 上不运行，合并后须在 main push 或手动 dispatch 补验证。action 引用必须保持 SHA-pin（`@<sha> # vX.Y.Z`，注释随版本更新），新 SHA 用 `gh api repos/<owner>/<repo>/commits/<sha>` 核对存在。

## PR 验证与例外

1. 根据 PR 文件列表列出所有受影响的独立项目，并按上表检查对应 workflow；检查 workflow 的 `paths` 是否覆盖这些目录。
2. 每个受影响项目的必要 CI 检查都必须成功。缺少检查时先补齐验证路径并阻止合并；只有在风险、缓解措施、责任人与到期日均记录在 issue/waiver 后，才可按仓库豁免规则处理。
3. PR 描述或 issue 评论记录每个项目的精确验证命令、结果和 CI run 链接；未验证的项目明确标为未覆盖，不得推断为通过。
4. Dependabot 每月自动检查；手动修复与已关闭 PR 不会改变更新周期，也不会自动重开旧 PR。对 #1118、#1143、#1151 等已关闭且未合并的 PR，应在最新默认分支重新核验并创建新 PR，不直接重开旧 head。

关闭关联 issue 前，确认所有更新已验证合并，或有明确、经批准的风险处置。配置变更后只影响后续 Dependabot 运行，不会回溯重写或重开既有 PR。

## routine PR 分诊与合并顺序

routine（minor/patch）分组 PR 通常跨多个目录。逐个 PR 分诊：

1. **分类**：读 from → to 判断 major / minor / patch；major breaking change（如 ESLint major）关闭并备注，不合并；涉及 native 依赖（`better-sqlite3`、`bcrypt`、`sharp`、`canvas` 等）先按 `CLAUDE.md` 跑项目 `scripts/test-linux.sh` 并等必过单测。
2. **核验必过 workflow**：按上方各生态映射表，用 PR 的 `statusCheckRollup` 核对每个改动目录对应 workflow 均实际运行且 SUCCESS（`SKIPPED` job 单独判断，如 k8s integration 仅手动触发）。
3. **共享文件冲突组**：同一文件被多个 PR 改动（典型：`package.json` 相邻依赖行、`package-lock.json`、`requirements.txt`）时按组排序、逐个合并；合并一个后对组内其余 PR 评论 `@dependabot rebase`（异步，完成后确认分支父提交包含最新 main，见 PDEF-007），待 CI 重新全绿且 `mergeable=CLEAN` 再合下一个。不共享文件的 PR 可随时合并。
4. **action bump 事后验证**：action 变更落在 PR CI 不执行的 job（见上方 GitHub Actions 说明）时，合并后观察 main push 对应 run 或手动 dispatch 补验证，并在结论中记录。
5. **合并**：用户授权后逐个 `gh pr merge <N> --squash --delete-branch`；合并后同步 `main` 并确认 main 上相关 workflow 通过。

## 本次跨目录核验

本次更新分别触及 Selenium 与 IVI，故 PR 必须同时获得 `Selenium Demo CI` 与 `IVI Integration Lab CI` 的成功结果。Selenium 的本地可重复 smoke 命令为：

```bash
HEADLESS=true pytest tests/smoke/test_webdriver_smoke.py -m smoke -v
```

项目完整测试命令、lint 命令及 CI run 结果应在本次 PR 验证完成后据实记录；不得将离线 smoke 结果描述为 IWSVA E2E 验证。
