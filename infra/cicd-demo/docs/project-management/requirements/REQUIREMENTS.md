# CICD Demo — Requirements

## 功能需求

| ID | 描述 | 优先级 |
|----|------|--------|
| FR-CICD-001 | Terraform IaC（S3, DynamoDB, 3 环境） | P0 |
| FR-CICD-002 | Kubernetes 编排（k3d, 3 节点） | P0 |
| FR-CICD-003 | ArgoCD GitOps（dev 自动/staging 手动同步） | P0 |
| FR-CICD-004 | Helm Charts 版本化部署 | P0 |
| FR-CICD-005 | Trivy 4 层安全扫描（fs/Docker/IaC/dep） | P0 |
| FR-CICD-006 | Prometheus + Grafana 监控（14 面板） | P1 |
| FR-CICD-007 | AlertManager + Slack 告警 | P1 |
| FR-CICD-008 | npm audit 依赖检查 | P1 |
| FR-CICD-009 | Cypress E2E 测试（16 测试） | P1 |
| FR-CICD-010 | Newman API 测试（18 断言） | P1 |
| FR-CICD-011 | GitHub Actions PR 门禁 + 部署流水线 | P0 |
| FR-CICD-012 | Docker Compose 容器化测试执行 | P1 |
| FR-CICD-013 | Pushgateway 构建/测试/部署指标 | P2 |
| FR-CICD-014 | Loki + Promtail 日志聚合 | P2 |
| FR-CICD-015 | Localstack 本地 AWS 模拟 | P2 |

## 非功能需求

| ID | 类别 | 要求 |
|----|------|------|
| NFR-CICD-001 | CI | PR gate + deploy pipeline + Terraform CI |
| NFR-CICD-002 | 安全 | Trivy SARIF → GitHub Security |
| NFR-CICD-003 | 恢复 | ArgoCD 自愈功能 |

## PDEF-039 · Newman 回归稳定性（P1，已关闭）

作为发布负责人，我需要区分接口行为回归和外部服务波动，以便在离线环境验证功能，并在真实服务异常时获得可追查的失败报告。

### 复现与影响

2026-12-29 在 Node 20.20.0、Newman 6.2.3 环境下，进入 infra/cicd-demo，安装锁定依赖后创建 newman 输出目录，连续三次执行 `npm run test:newman`，每次单独保存报告。以下是提交 462f3820 的本地观测，独立修复分支基于 63d540e6，两者的集合与环境配置相同。

| 轮次 | GET /users | 耗时 | 通过断言 |
|---|---|---:|---:|
| 1 | HTTP 200 | 964 ms | 18/18 |
| 2 | HTTP 200 | 3664 ms | 17/18 |
| 3 | HTTP 200 | 1725 ms | 18/18 |

第二轮仅耗时断言失败。集合依赖 JSONPlaceholder，首个请求必须低于 2000 ms。部署工作流的 10000 ms 请求超时与该断言相互独立。PR 工作流只静态检查集合，部署冒烟实际执行集合。尚无证据将延迟归因于 DNS、TLS、服务端或依赖升级。

### 验收标准

| ID | 场景 | 验收条件 |
|---|---|---|
| STAB-01 | 本地与 PR 功能回归 | 已安装依赖后，阻断公网仍可连续独立运行 10 轮，每轮 7 个请求、18 条断言全部通过。各轮无共享状态、无自动重试。 |
| STAB-02 | 功能异常 | 错误状态码或缺失必填字段时，Newman 和调用任务均返回失败，报告定位到请求及断言。 |
| STAB-03 | 外部冒烟 | 保留真实目标、2000 ms 严格上限和部署失败传播。慢响应与连接错误分别可识别，外部异常不会改变独立功能回归结果。 |
| STAB-04 | 结果追溯 | 独立保存各入口的目标、耗时、失败明细和退出状态。保留本地 HTML 与 JUnit、部署 JUnit，失败也上传可用报告。 |

现有集合使用 baseUrl 变量，可在 Node 20 与 Newman 环境验证不同目标。实现复用 Node 内置模块和现有依赖。范围限 FR-CICD-010、011，不调整 Cypress、依赖安全修复或部署放行策略。见[风险记录](../risks.md)。

### 分类与实施任务（已完成）

**Defect** 为 PDEF-039 / DEF-027，分类为 P1 测试稳定性缺陷。相同集合在功能响应符合预期时，公网耗时波动会改变功能回归结论。真实接口超时仍是有效的冒烟失败。关联工单 [#1165](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1165) 已关闭，标签为 `proj:cicd`、`bug/test`、`P1`。下列 Task 均归属该缺陷，使用同一组验收证据。

| Task | 实施位置 | 交付与验证 |
|---|---|---|
| T1 | scripts/tests/ | 先写目标隔离、异常响应与退出码检查，记录修复前失败 |
| T2 | scripts/newman-mock.js | 实现[响应契约](../../architecture/ARCHITECTURE.md)和独立生命周期 |
| T3 | scripts/run-newman.js、package.json | 使用现有 Newman 和 Node 内置模块，分离本地与外部入口，保留失败传播 |
| T4 | cicd-demo-pr.yml、cicd-demo-deploy.yml、项目 README | 接入回归与冒烟，记录命令变化，核对根 README 和 CLAUDE 工作流索引，执行同步检查 |
| T5 | [测试计划](../../qa/test-plan.md)、缺陷记录 | 第四阶段复验并提交结果，关闭前补充 RCA |

环境覆盖与目标校验见[执行入口](../../../scripts/run-newman.js)。

## ISS-012 / PREQ-016 · 阿里云 ECS + K3s 真实部署演示（P2，Stage 1 需求评审中）

关联 [Issue #42](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/42)、[Portfolio 需求台账 §PREQ-016](../../../../../docs/requirements/req-register.md)。本阶段只完成需求与初始风险评估，等待人工评审后再进入设计阶段。

### 评估结论

方案可行，继续沿用 **ECS + K3s + ArgoCD + 阿里云 ACR**，不新增云产品。仓库内已有部分基础，剩余工作集中在部署流水线的真实闭环、部署后验证、环境审批门禁、凭据最小化和回滚文档；工作量中等，以 workflow、配置和文档为主，不新增应用代码。费用按 Issue 估算约 ¥20-50/月（原计划 ECS 2C4G）+ ACR 个人版免费；现有实例实测为 2 vCPU / 约 1.6 GiB 可用内存（2 GiB 档），需仓库所有者确认现有实例仍在有效期与预算内、是否升配。

### 现状盘点（2026-12-30 核对仓库与 GitHub）

| 项目 | 现状 | 证据 |
|---|---|---|
| ACR 镜像推送 | 已实现 Newman 镜像构建并推送 ACR 个人版，tag 为 commit SHA 与 `latest`；仓库级 Secrets `ACR_REGISTRY` / `ACR_USERNAME` / `ACR_PASSWORD` 已存在 | `.github/workflows/cicd-demo-deploy.yml` `build-and-push-image`；`gh secret list` |
| ArgoCD 应用定义 | 已有 dev / staging / production Application 与 AppProject，指向 Codeup 镜像仓库的 Helm chart 路径 | `infra/cicd-demo/gitops/argocd/` |
| ECS + K3s + ArgoCD 环境 | 缺陷记录显示 2026-12-18 曾在 ECS/K3s 手工验证并暴露 newman Job 挂载问题（PDEF-036）；当前实例在线状态、访问方式与 Codeup 同步情况需所有者确认 | `docs/project-management/defect-tracking/defect-register.md` PDEF-036；PR #1100 / #1104 / #1105 |
| 部署 Job | `deploy-staging` / `deploy-production` 仍为 `helm template` + echo dry-run，没有向集群或 ArgoCD 发起真实变更/健康检查；但已挂载 `environment:`，与历史教训“禁止无真实部署的 `environment:`”冲突 | `.github/workflows/cicd-demo-deploy.yml`；`postmortem-2026-Q1.md` #41 |
| 镜像版本可追溯 | Helm `values.yaml` 的 `newman.image.tag` 为可变 `latest`；流水线只把 commit SHA 渲染进上传的 artifact，ArgoCD 读取的 Git 源仍是 `latest` | `helm/qa-portfolio/values.yaml`、`deploy-staging` / `deploy-production` |
| GitHub Environments | `staging` / `production` 已创建，但 API 返回 `protection_rules: []`，production 并未真正要求人工审批 | GitHub Environments API（2026-12-30） |
| 集群访问凭据 | 仓库级 Secrets 只有 ACR 三项，未发现 kubeconfig / ArgoCD 凭据 | `gh secret list` |

### 用户故事

- **US-1（发布负责人）**：main 合并 cicd-demo 变更后，流水线把同一 commit SHA 的镜像部署到 ECS K3s 的 staging，我能在 GitHub Deployments 中看到真实部署记录与结果。
- **US-2（发布负责人）**：部署后自动检查 ArgoCD 同步与工作负载健康，任何失败都会阻断流水线并保留可定位的日志，而不是显示 dry-run 成功。
- **US-3（发布经理）**：production 只能在 staging 验证通过且 GitHub Environment 人工审批通过后部署同一 SHA，并记录审批与部署结果。
- **US-4（维护者）**：可以用 Git revert 或 ArgoCD 历史快速回滚到上一版本，凭据遵循最小权限并可轮换。

### 范围

- **Phase 1（MVP，staging 闭环）**：DEP-01、DEP-02、DEP-03、DEP-06、DEP-07。
- **Phase 2（production 与运维收口）**：DEP-04、DEP-05、DEP-08；DEP-09 全程约束。
- **不包含**：用 Terraform 重新开通 ECS/K3s（复用现有手工环境）；迁移 ACR 或支持 Helm OCI（个人版限制已知）；域名/HTTPS 证书与公网展示站点；多节点高可用；监控/日志架构改造；修改或迁移 Codeup 镜像（除非阻塞 ArgoCD 同步，届时在设计阶段评估）。

### 需求清单

| ID | 需求 | 优先级 |
|---|---|---|
| DEP-01 | 镜像与期望状态可追溯：每次部署把 ACR 镜像 tag 固定到 commit SHA，并让 ArgoCD 读取的期望状态引用同一 SHA；不得仅依赖可变 `latest` | P1 |
| DEP-02 | Staging 真实部署：main 合并后通过既定 GitOps 路径使 `qa-portfolio-staging` 在 ECS K3s 上真实更新到该 SHA，并在 `staging` Environment 记录 GitHub Deployment 状态 | P1 |
| DEP-03 | 部署后验证与失败传播：验证 ArgoCD sync/health 与工作负载就绪/服务可访问；失败时 job 与 pipeline 均失败，不使用 `continue-on-error`、`\|\| true` 等方式掩盖 | P1 |
| DEP-04 | Production 审批门禁：`production` Environment 配置 required reviewers；staging 验证通过后才进入人工审批，未审批不执行生产变更，并记录 Deployment 状态 | P1 |
| DEP-05 | 回滚：支持通过 Git revert 或 ArgoCD 历史回滚到上一可用版本并完成健康验证，流程写入文档且至少演练一次 | P2 |
| DEP-06 | 凭据最小权限：CI 访问集群/ArgoCD 使用专用最小权限凭据，仅存于 GitHub Secrets / Environment Secrets，不写入日志或工件；如必须使用 kubeconfig 需说明权限范围与轮换方式；ECS 安全组只开放必要端口 | P1 |
| DEP-07 | 可观测与审计：部署摘要、GitHub Deployment 与失败工件记录 commit SHA、镜像 tag、环境、namespace、ArgoCD revision/sync 结果，可区分流水线失败、集群失败与外部依赖失败 | P1 |
| DEP-08 | 文档与运维：更新部署拓扑、首次配置步骤、Secrets 清单与轮换、验证与回滚 runbook、成本与资源清理说明；workflow 变更同步更新根 README / CLAUDE 索引 | P2 |
| DEP-09 | 资源与成本约束：复用现有 ECS（2 vCPU / 2 GiB 档，约 1.6 GiB 可用内存）与 ACR 个人版，不新增付费云产品；月度成本保持在现有预算范围内并记录确认结果 | P2 |

### 验收标准

| ID | 场景 | 验收条件（Given / When / Then） |
|---|---|---|
| AC-DEP-01 | 镜像与期望状态一致 | Given 提交 S 合并到 main 且触发部署；When 镜像推送与期望状态更新完成；Then ACR 存在 tag S 的镜像，ArgoCD 源引用的 newman 镜像 tag 为 S，集群中对应 workload 实际镜像为 S。 |
| AC-DEP-02 | staging 真实部署 | Given main 上 cicd-demo 部署流水线运行；When `deploy-staging` 完成；Then ECS K3s 中 staging 工作负载滚动更新到 S 且 ready，`staging` Environment 下生成对应 commit S 的成功 Deployment 记录；不存在以 dry-run echo 作为成功终点的路径。 |
| AC-DEP-03 | 验证失败传播 | Given 注入镜像不存在或健康检查失败；When `deploy-staging` 或部署后验证执行；Then job 失败且无跳过/吞错配置，下游冒烟与 production 不执行，失败日志与报告可下载并指明失败阶段。 |
| AC-DEP-04 | production 审批 | Given staging 验证通过；When 流水线到达 `deploy-production`；Then 在 `production` Environment required reviewers 审批前不产生生产变更；审批通过后部署与 staging 相同的 S 并记录成功 Deployment；未审批/拒绝时不部署。 |
| AC-DEP-05 | 回滚 | Given 当前版本为 S 且上一版本 R 可用；When 执行文档中的回滚步骤；Then 集群恢复到 R 且健康检查通过，耗时与操作记录写入文档。 |
| AC-DEP-06 | 凭据安全 | Given CI 执行部署；When 检查运行日志与上传工件；Then 无 kubeconfig、token、密码等敏感内容；所用凭据仅具备完成部署/验证所需最小权限，并记录轮换步骤。 |
| AC-DEP-07 | 可追溯结果 | Given 一次成功或失败的部署；When 查看部署摘要 / GitHub Deployment / 工件；Then 可查到 commit SHA、镜像 tag、环境、namespace、ArgoCD revision/sync 状态与失败阶段；故障可区分流水线、集群与外部依赖。 |
| AC-DEP-08 | 文档可复现 | Given 新维护者仅有仓库与文档访问权；When 按文档完成首次配置、验证与回滚；Then 无遗漏步骤即可复现并验证结果，文档包含 Secrets 清单、成本与清理说明。 |
| AC-DEP-09 | 成本约束 | Given 完成一次 staging 部署与回滚；When 核对云资源账单/控制台；Then 未新增付费云产品，月度成本记录与所有者确认一致。 |

### 依赖与可行性

- **本机工具**：已验证安装 `kubectl`、`helm`、`docker`、`argocd`、`terraform`；仓库内不包含 ECS/K3s 的实时访问凭据，环境状态与云端访问需所有者确认。
- **GitHub 侧**：已有 ACR Secrets 与 `staging` / `production` Environments；还需为 production 配置 required reviewers，并补充部署/验证所需的最小权限凭据（具体方式在设计阶段确定）。
- **外部依赖**：ECS（2 vCPU / 约 1.6 GiB 可用内存）上的 K3s/ArgoCD 正常运行；GitHub main 同步到 Codeup 镜像且 ArgoCD 可拉取；ACR 个人版镜像仓库可推送与拉取；GitHub runner 到集群/ArgoCD 的网络与安全组放行。
- **技术风险**：2 vCPU / 约 1.6 GiB 同时运行 ArgoCD 与 Cypress/Newman Job 资源紧张；镜像 tag 与 ArgoCD 期望状态存在双写；GitHub → Codeup 同步延迟；外部镜像仓库网络波动（2026-12-29 ACR 登录连接重置曾导致一次重跑）。详见[风险记录](../risks.md)。

### 待评审确认问题

1. ECS / K3s / ArgoCD 当前是否在线可用、由谁维护，是否已有可复用的访问方式或 kubeconfig？
2. GitHub main 到 Codeup 镜像的同步机制与延迟，ArgoCD 当前能否正常拉取并手动/自动同步 staging？
3. staging 部署后验证目标采用内部 `kubectl rollout`、ArgoCD health，还是需要公网/安全组放行 Ingress 地址？
4. `production` Environment 的 required reviewers 设置为谁，是否由仓库所有者手动配置？
5. ECS 预算与到期时间是否确认在 ¥20-50/月范围内？
6. 现有 2 vCPU / 约 1.6 GiB 资源下是否允许在演示环境调整或关闭重量级 Cypress Job，具体方案留到设计阶段确认。
