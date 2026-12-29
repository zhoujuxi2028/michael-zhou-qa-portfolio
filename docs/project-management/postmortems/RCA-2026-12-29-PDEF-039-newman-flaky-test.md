# PDEF-039 / DEF-027 · Newman 功能回归依赖外部服务

P1，2026-12-29 已关闭，无豁免。关联[主表](../defect-tracking/defect-register.md)、[CI/CD 记录](../defect-tracking/cicd-defects-log.md)与[项目自测证据](../../../infra/cicd-demo/docs/project-management/fixes/BUGFIX-SUMMARY.md)。

## 影响及证据

2026-12-29，本地三次 GET /users 均返回 200，耗时分别为 964、3664、1725 ms。第二轮 17/18，仅首请求耗时断言失败。将 HTTPS 代理指向不可用端口后，原命令尝试访问 JSONPlaceholder 并返回 1。没有证据表明生产环境发生中断，也无法从总耗时判断网络或服务端各自的贡献。

## 根因和漏出阶段

设计阶段，功能回归与部署冒烟均加载 postman/environment.json 的公网目标。同一集合同时检查返回内容与首请求耗时，导致第三方延迟改变本地功能结论。postman/api-collection.json 的 2000 ms 断言按预期工作。测试阶段，PR 只检查集合结构和断言数量，没有运行隔离回归或验证失败传播。另一个风险是统计脚本在计时后读取退出码，可能误报成功。

## 修复与预防

- 提交 `20c7a798` 复用原集合。本地路径绑定临时回环端口，外部路径校验真实目标，两个入口均禁用重定向。统计脚本立即保存 Newman 退出码。
- PR 在安装依赖后运行本地集合，留存 HTML 与 JUnit，执行目标校验、并发、异常响应、连接故障和监听恢复检查。断言失败不能靠自动重试消除。
- 部署继续单次访问外部 API，保留 2 秒断言、10 秒请求超时、原 JUnit 文件名及生产部署依赖。外部波动仍可能阻断部署，应以对应报告排查。
- 本地十轮 180/180，首请求 26–40 ms。故意移除 email 后退出 1，JUnit 记录失败。独立外部冒烟当次 18/18。

## 验证及关闭

- [PR #1164](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1164) 于 2026-12-29 合并至 main（`fd025b0c`），21 项检查均成功。[PR 运行](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52462277481)执行回环回归与异常验证，HTML 确认目标为 127.0.0.1，JUnit 18/18。
- [合并后部署流水线](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52465683243)成功。staging 真实冒烟报告 `smoke-junit.xml` 共 18 条用例，失败、错误和跳过均为 0。该结果仅证明本次外部检查成功。
- [#1165](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1165) 为事后补录工单，已按 Completed [附证据关闭](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1165#issuecomment-8177026468)。验收范围为隔离功能回归，继续保留外部服务异常对部署的阻断。后续接口变更须按[测试计划](../../../infra/cicd-demo/docs/qa/test-plan.md)复核 Mock 契约。
