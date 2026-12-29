# P0 两个 Newman 项目的 node-forge 修复设计

2026-12-29 第四阶段复测。初始基线 63d540e6 有 44 条目标告警。同步至 6e7d1f10 后，GitHub 两个锁文件共 52 条开放的 node-forge 告警（20 High、18 Medium、14 Low）。合并后以 GitHub 按路径和包名复查为准。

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
| 2 | infra/cicd-demo | 同上 | 同上 | Node 20.20.0，本地 Mock 与独立公网冒烟 |

第三阶段逐项目执行 npm install --package-lock-only --ignore-scripts，审查 version、resolved、integrity 三项差异，拒绝无关漂移。将覆盖原因和退出条件登记到仓库 workaround 清单。两个项目独立验证，任一失败都阻止合并。

## 验证策略

| 检查 | 操作 | 通过条件 |
|---|---|---|
| 可复现安装 | 各项目 npm ci 后运行 npm ls node-forge --all | 均仅解析到 1.6.0，无 invalid |
| API | npm run validate，使用临时 db.json 副本启动 3001 服务，运行 npm test | 校验通过，JSON 断言数大于零且无失败，HTML 可读 |
| CI/CD | 执行 npm run test:newman:contracts、npm run test:newman 和独立的 npm run test:newman:external | 退出码为零，JUnit 有用例且无失败或错误，HTML 可读 |
| 安全 | 比较两项目 npm audit --json 的前后结果，合并后复查 Dependabot | 目标告警归零，无新增告警，保留其他失败记录 |

## PoC 与风险评审

原方案（1.4.4）的临时副本使用 Node 26.15.0、npm 11.21.3。两个项目均通过 npm ci --ignore-scripts、npm ls 和 Newman 版本检查。逐字段比较确认两个锁文件都仅改变上述三项。用临时 RSA 密钥验证了 PKCS#8 读取和重新导出一致。集合未发现 ASAP 配置，该检查只覆盖密钥转换。当前版本的复测结果见下文。

- 上游精确依赖被覆盖。每次升级 Newman 或 runtime 时复核，原生依赖满足修复要求后删除覆盖并重跑回归。出现兼容问题时成对回退受影响项目的清单与锁文件，重新登记风险。
- 外部服务不可用时记录阻塞并重跑，不能判作通过。
- 复核 Dockerfile.newman 后确认镜像独立使用 postman/newman:6-alpine。两个锁文件的验证结果不覆盖镜像，镜像依赖需单独核查。

## 临时覆盖跟踪与退出条件

[Issue #1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 于 2026-12-29 创建，标签为 `workaround`、`P2`，到期日为 2027-01-03。逾期未解决则升级至 P1。引入覆盖的 PR 合并时保留工单，移除覆盖并验证后再关闭。

两个项目的 package.json 均限定 postman-runtime 下的 node-forge 为 1.6.0。上游仍固定 1.3.1，覆盖可能影响 ASAP 私钥解析，也会阻止自动采用后续修复。复核 Newman 发布版本，待其依赖树原生包含安全版本后，分别删除定向覆盖，保留 Handlebars 配置，重建锁文件。通过上述安装、集合回归和告警复查后关闭 Issue。

## 2026-12-29 返工依据

首轮第四阶段审计发现 1.4.4 在每个项目仍命中 7 条公告，其中 2 条高危。改用 1.6.0 后，两个锁文件的 npm audit 均不再列出 node-forge。其他依赖仍有告警，整体审计仍返回 1。两份锁文件相对 c2978ccd 均只更新目标包的版本、下载地址和完整性摘要。外部服务响应时间与 TLS 连接在首轮不稳定，复测时保留原有 2 秒阈值和各轮结果。

## 2026-12-29 同步主分支后的复测

候选提交 `21b1cef3` 包含 [PR #1164](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1164) 的测试隔离。使用独立 git archive 副本，HUSKY=0，仅跳过 Git 钩子安装。两项目 npm ci 成功，npm ls node-forge --all 均仅解析到 1.6.0，临时密钥 PKCS#8 读写一致。相对 main 的锁文件差异均限于目标包的 version、resolved 和 integrity。

| 项目 | 本地验证 | npm audit 受影响包数（主分支 → 候选） |
|---|---|---|
| API，Node 22.24.0 | 配置校验通过，65 请求，316/316 断言 | 24 → 23，剩余 15 高、8 中 |
| CI/CD，Node 20.20.0 | lint 通过，隔离检查 7/7，本地集合 18/18 | 23 → 22，剩余 14 高、8 中 |

每个项目 npm 的 node-forge 公告从 33 条降至 0，未发现新增公告。四次 npm audit 均返回 1，仍有其他包告警。GitHub 按清单计数，与 npm 统计口径不同。Node 20 仍低于 Cypress 和 lint-staged 的声明要求，本轮未运行 Cypress 或检查独立 Docker 镜像。

外部冒烟首轮 17/18，GET /users 返回 200，2945 ms 超过原有 2000 ms 阈值，退出码 1。另一次独立对照中，main 1.3.1 为 768 ms，候选 1.6.0 为 850 ms，均 18/18。独立对照不覆盖首轮失败。当前样本无法归因于版本变化。保留原有部署阻断规则，合并后单独核验外部冒烟和两条路径的 GitHub 告警。

## 第五阶段关闭

2026-12-29，[PR #1168](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1168) 已合并，[#1169](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1169) 已完成。详见[关闭证据](../../project-management/postmortems/RCA-2026-12-29-PDEF-040-node-forge.md)。[#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 单独跟踪移除覆盖。
