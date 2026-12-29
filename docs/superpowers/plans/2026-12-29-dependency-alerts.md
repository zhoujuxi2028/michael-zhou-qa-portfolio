# PDEF-041 / DEF-029 · 六项目依赖告警治理

基线 085db141，2026-12-29 复查时 8 High、26 Medium、2 Low。见 [#1171](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1171)。验收以原始 Dependabot ID 的状态及新增告警为准。npm audit 按受影响包计数，统计方式不同。

| 项目 | 原告警编号 | 修复及验证 |
|---|---|---|
| iwsva-cypress-e2e | 152、153、154、157 | 更新 form-data、tmp、qs 和 ws，离线 Chrome 1/1 |
| api-testing-demo | 80、81、84、86、96、98、99、106、109、122、134 | 本机 65 请求、316/316 断言 |
| cicd-demo | 9、10、13、15、24、26、27、31、34、42、54 | 本地 18/18，隔离测试 7/7 |
| performance-testing-platform | 209、210、211、213、216 | 覆盖 glob、minimatch，完整目录下单元测试 363/363 |
| microservice-testing-platform | 176、178、180、183 | 覆盖 glob、minimatch 并更新 semver，单元测试 78/78 |
| selenium-demo | 162 | 项目无 PIL 引用，移除未使用且无补丁的 Pillow，保留 OpenCV。Python 3.11 WebDriver 冒烟由 CI 跑。 |

## 依赖兼容与风险

Newman 与 Postman SDK 精确锁定旧版本。直接升级 Faker 后，dynamic-variables.js 加载 faker.address.city 抛出 TypeError。csv-parse 7 的 CommonJS 导出也不再可直接调用。两个项目分别在安装时校验版本和导入形式，适配这两处调用，不改集合或业务断言。两个副本均验证 118 个动态变量可执行及 CSV 样例的 10 行和数字类型。保留旧图片分类生成器所需的 Faker 10 API，升级 Faker 11 前须复核。

五个 Node 项目本次候选 npm audit 均为 0。首次隔离测试因跳过原生构建及未包含根工作流而失败，构建原生绑定、恢复完整测试路径后再执行通过。Node 18 平台使用的部分工具声明需要更新版本，需以 Linux CI 确认实际运行结果。未更改原生依赖版本。

## 退出策略

临时覆盖及适配器跟踪于 [#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172)，2027-01-03 复查。每次上游升级都要尝试分项移除覆盖，复跑干净安装、审计、CSV 与动态变量、项目回归。若失败，回退相应项目的清单、锁文件和适配器并重开风险记录。原 node-forge 仍由 [#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 跟踪，当前上游仍指定受影响版本。

## 合并后验收

- [PR #1173](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1173) 于 2026-12-29 合并（squash `826e2b28`）。
- Dependabot 复核：仓库 open 告警 0；原告警 36/36 均转为 fixed（同次合并还使同批锁文件中另外 24 条告警 fixed，共 60 条），无新增告警。[#1171](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1171) 关闭。
- main 合并后工作流全部通过。CICD Demo / Deploy Pipeline 首次 Build & Push 因阿里云镜像仓库连接重置失败，重跑后通过。
- [#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 与 [#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172) 保持开放。
