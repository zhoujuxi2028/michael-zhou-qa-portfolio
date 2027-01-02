# PDEF-043 / DEF-030 · #1172 到期前复查与 glob / js-yaml 新告警修复

基线 `1a4428b2`，2027-01-02 复查 [#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172)（到期 2027-01-03）时发现 Dependabot 新增 10 条 open 告警（2 High、6 Medium、2 Low）。本次登记 [#1211](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1211)（PDEF-043 / DEF-030）。验收以原始 Dependabot ID 的状态及新增告警为准；npm audit 按受影响包计数，统计方式不同。

## #1172 上游复核

| 依赖 | 上游现状 | 结论 |
|---|---|---|
| newman | 最新 6.2.3，仍精确锁定 csv-parse 4.16.3、postman-runtime 7.39.1、postman-collection 4.4.0 | CSV 加载器仍用旧 csv-parse 导出，postinstall 适配保留 |
| postman-collection | 最新 5.3.1 仍依赖 @faker-js/faker 5.5.3 | Faker 5 接口未原生兼容，faker-compat 适配保留 |
| postman-runtime | 最新 7.57.0，但 newman 6.2.3 未采用，仍固定 node-forge 1.3.1 | overrides 保留，继续由 [#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 跟踪 |
| csv-parse 7.0.3、@faker-js/faker 10.6.0 | 覆盖版本可正常安装并适配调用 | 覆盖保留 |

结论：上游未修复，五个项目的 overrides/适配器均保留，不回退受影响版本；[#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172) / [#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 保持开放。复查日 2027-01-02 未超期，暂不升 P1。

## 新增告警修复

| 项目 | 原告警编号 | 修复及验证 |
|---|---|---|
| microservice-testing-platform | 228、230、235、236 | `overrides` glob 14.0.6 → 15.0.21、minimatch 11.0.30 → 11.0.33，重建锁文件；单元 138/138 |
| performance-testing-platform | 229、231、237、238 | 同上；单元 363/363 |
| 根 package-lock.json | 232 | `js-yaml` 4.3.2 → 4.4.1（`cosmiconfig` 声明 `^4.1.0`） |
| api-testing-demo | 233 | `js-yaml` 4.3.2 → 4.4.1 |

## 本地验证

- microservice-testing-platform：`npm ci`、`npm audit` 0、`npm run lint`、`npm run format:check`、`npm run test:coverage` 17 套件 / 138 用例通过。
- performance-testing-platform：`npm ci`、`npm audit` 0、`npm run lint`、`npm run format:check`、`npm run test:coverage` 37 套件 / 363 用例通过。
- api-testing-demo：`npm ci`（postinstall 运行 newman-compat）、`npm audit` 0、`npm run validate`、本机 `npm test` 65 请求 / 316 断言通过；动态变量 118/118。`npm run test:data-driven` 54 断言失败（3160 断言 / 迭代 10），在基线 `1a4428b2` 隔离复现相同失败，属预存问题且不在 CI 门禁，未用其宣称通过。
- 根目录：`npm ci --ignore-scripts`、`npm audit` 0，js-yaml 4.4.1。
- cicd-demo、iwsva-cypress-e2e：锁文件未改，`npm audit --package-lock-only` 均为 0。
- 未改原生依赖版本，未改 workflow 文件。

## 合并后验收

- [PR #1212](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1212) 于 2027-01-02 合并（squash `d1313e58`）。
- Dependabot 复核（UTC 2027-01-02T12:38Z）：原告警 228–233、235–238 共 10/10 均转为 fixed（`fixed_at` 12:35:23Z / 12:35:24Z，晚于合并），无额外告警转 fixed，仓库 open 告警 0，无新增告警。
- main 合并 SHA 对应工作流（API / Microservice / Performance / Repository Meta）均 success。
- [#1211](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1211) 由收口 PR 关闭；[#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172) 与 [#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 上游仍阻塞，保持开放。
