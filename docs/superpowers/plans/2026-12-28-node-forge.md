# P0 两个 Newman 项目的 node-forge 修复设计

2026-12-29 第三阶段返工。基线为 63d540e6，目标为两个 npm 锁文件关联的 44 条告警（18 High、14 Medium、12 Low）。合并后以 GitHub 按路径和包名复查为准。

## 依赖架构和选择

两个项目独立安装。Newman 6.2.3 调用 postman-runtime 7.39.1 执行集合，后者在 ASAP 鉴权中使用 node-forge 处理私钥。其精确约束 1.3.1 导致 [Dependabot 更新失败](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52247066910)。npm latest 查询仍为同一组合，单升 Newman 无法解除限制。直接覆盖整个 runtime 会扩大请求和鉴权行为的回归范围。

在各项目 package.json 的 overrides 中保留原配置，按父包限定覆盖，仅作用于 postman-runtime 依赖树，升级该父包时仍需复核。集合、环境、命令行接口及报告格式保持原样。

```json
{
  "overrides": {
    "handlebars": "4.7.10",
    "postman-runtime": { "node-forge": "1.6.0" }
  }
}
```

## 实施顺序与差异

| 顺序 | 项目 | package.json | package-lock.json | 回归环境 |
|---|---|---|---|---|
| 1 | projects/functional/api-testing-demo | 合并上述配置 | 仅更新 node_modules/node-forge | Node 22，本地 json-server |
| 2 | infra/cicd-demo | 同上 | 同上 | Node 20.20.0，JSONPlaceholder |

第三阶段逐项目执行 npm install --package-lock-only --ignore-scripts，审查 version、resolved、integrity 三项差异，拒绝无关漂移。将覆盖原因和退出条件登记到仓库 workaround 清单。两个项目独立验证，任一失败都阻止合并。

## 验证策略

| 检查 | 操作 | 通过条件 |
|---|---|---|
| 可复现安装 | 各项目 npm ci 后运行 npm ls node-forge --all | 均仅解析到 1.6.0，无 invalid |
| API | npm run validate，使用临时 db.json 副本启动 3001 服务，运行 npm test | 校验通过，JSON 断言数大于零且无失败，HTML 可读 |
| CI/CD | 创建 newman 输出目录并运行 npm run test:newman | 退出码为零，JUnit 有用例且无失败或错误，HTML 可读 |
| 安全 | 比较两项目 npm audit --json 的前后结果，合并后复查 Dependabot | 目标告警归零，无新增告警，保留其他失败记录 |

## PoC 与风险评审

原方案（1.4.4）的临时副本使用 Node 26.15.0、npm 11.21.3。两个项目均通过 npm ci --ignore-scripts、npm ls 和 Newman 版本检查。逐字段比较确认两个锁文件都仅改变上述三项。用临时 RSA 密钥验证了 PKCS#8 读取和重新导出一致。集合未发现 ASAP 配置，该检查只覆盖密钥转换。CI 版本、生命周期脚本和完整集合仍待验证。

- 上游精确依赖被覆盖。每次升级 Newman 或 runtime 时复核，原生依赖满足修复要求后删除覆盖并重跑回归。出现兼容问题时成对回退受影响项目的清单与锁文件，重新登记风险。
- 外部服务不可用时记录阻塞并重跑，不能判作通过。
- 复核 Dockerfile.newman 后确认镜像独立使用 postman/newman:6-alpine。两个锁文件的验证结果不覆盖镜像，镜像依赖需单独核查。

## 第三阶段风险跟踪与待发布 Issue

建议标题为 `fix: remove Newman node-forge override [expires: 2027-01-02]`，标签为 `workaround`、`P2`。合并前创建并关联 Issue，逾期升级为 P1。

两个项目的 package.json 均限定 postman-runtime 下的 node-forge 为 1.6.0。上游仍固定 1.3.1，覆盖可能影响 ASAP 私钥解析，也会阻止自动采用后续修复。复核 Newman 发布版本，待其依赖树原生包含安全版本后，分别删除定向覆盖，保留 Handlebars 配置，重建锁文件。通过上述安装、集合回归和告警复查后关闭 Issue。

## 2026-12-29 返工依据

首轮第四阶段审计发现 1.4.4 在每个项目仍命中 7 条公告，其中 2 条高危。改用 1.6.0 后，两个锁文件的 npm audit 均不再列出 node-forge。其他依赖仍有告警，整体审计仍返回 1。两份锁文件相对 c2978ccd 均只更新目标包的版本、下载地址和完整性摘要。外部服务响应时间与 TLS 连接在首轮不稳定，复测时保留原有 2 秒阈值和各轮结果。
