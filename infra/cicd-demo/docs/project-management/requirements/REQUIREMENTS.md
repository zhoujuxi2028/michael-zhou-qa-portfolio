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

## PDEF-039 · Newman 回归稳定性（P1，待评审）

作为发布负责人，我需要区分接口行为回归和外部服务波动，以便在离线环境验证功能，并在真实服务异常时获得可追查的失败报告。

### 复现与影响

2026-12-29 在 Node 20.20.0、Newman 6.2.3 环境下，进入 infra/cicd-demo，安装锁定依赖后创建 newman 输出目录，连续三次执行 `npm run test:newman`，每次单独保存报告。以下是提交 462f3820 的本地观测，独立修复分支基于 63d540e6，两者的集合与环境配置相同。

| 轮次 | GET /users | 耗时 | 通过断言 |
|---|---|---:|---:|
| 1 | HTTP 200 | 964 ms | 18/18 |
| 2 | HTTP 200 | 3664 ms | 17/18 |
| 3 | HTTP 200 | 1725 ms | 18/18 |

第二轮仅耗时断言失败。集合依赖 JSONPlaceholder，首个请求必须低于 2000 ms。部署工作流的 10000 ms 请求超时与该断言相互独立。PR 工作流只静态检查集合，部署冒烟实际执行集合。尚无证据将延迟归因于 DNS、TLS、服务端或依赖升级。

### 拟议验收标准

| ID | 场景 | 验收条件 |
|---|---|---|
| STAB-01 | 本地与 PR 功能回归 | 已安装依赖后，阻断公网仍可连续独立运行 10 轮，每轮 7 个请求、18 条断言全部通过。各轮无共享状态、无自动重试。 |
| STAB-02 | 功能异常 | 错误状态码或缺失必填字段时，Newman 和调用任务均返回失败，报告定位到请求及断言。 |
| STAB-03 | 外部冒烟 | 保留真实目标、2000 ms 严格上限和部署失败传播。慢响应与连接错误分别可识别，外部异常不会改变独立功能回归结果。 |
| STAB-04 | 结果追溯 | 独立保存各入口的目标、耗时、失败明细和退出状态。保留本地 HTML 与 JUnit、部署 JUnit，失败也上传可用报告。 |

现有集合使用 baseUrl 变量，可在 Node 20 与 Newman 环境验证不同目标。具体实现与新增依赖留待设计评审。范围限 FR-CICD-010、011，不调整 Cypress、依赖安全修复或部署放行策略。见[风险记录](../risks.md)。

### 分类与实施任务（第二阶段待评审）

**Defect** 为 PDEF-039 / DEF-027，分类为 P1 测试稳定性缺陷。相同集合在功能响应符合预期时，公网耗时波动会改变功能回归结论。真实接口超时仍是有效的冒烟失败。GitHub Issue 用于跟踪同一缺陷，建议标签为 `proj:cicd`、`bug/test`、`P1`。下列 Task 均归属该缺陷，使用同一组验收证据。

| Task | 第三阶段拟修改位置 | 交付与验证 |
|---|---|---|
| T1 | scripts/tests/ | 先写目标隔离、异常响应与退出码检查，记录修复前失败 |
| T2 | scripts/newman-mock.js | 实现[响应契约](../../architecture/ARCHITECTURE.md)和独立生命周期 |
| T3 | scripts/run-newman.js、package.json | 使用现有 Newman 和 Node 内置模块，分离本地与外部入口，保留失败传播 |
| T4 | cicd-demo-pr.yml、cicd-demo-deploy.yml、项目 README | 接入回归与冒烟，记录命令变化，核对根 README 和 CLAUDE 工作流索引，执行同步检查 |
| T5 | [测试计划](../../qa/test-plan.md)、缺陷记录 | 第四阶段复验并提交结果，关闭前补充 RCA |

拟用的本地环境覆盖示例，端口取自已就绪的监听器。

```js
const baseUrl = `http://127.0.0.1:${server.address().port}`
const envVar = [{ key: 'baseUrl', value: baseUrl, enabled: true }]
```
