# PDEF-040 / DEF-028 · Newman 的 node-forge 依赖修复

P0，2026-12-29 验证并关闭。[#1169](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1169) 为事后补录，关联[主表](../defect-tracking/defect-register.md)、[跨项目记录](../defect-tracking/cicd-defects-log.md)和[复测记录](../../superpowers/plans/2026-12-28-node-forge.md)。

## 根因与漏出阶段

两个项目的 Newman 6.2.3 依赖 postman-runtime 7.39.1，后者固定 node-forge 1.3.1。[Dependabot 日志](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52247066910) 显示 security_update_not_possible。依赖维护阶段，直接依赖升级无法解除精确约束。常规集合回归也无法判断传递依赖是否命中安全公告。

首次候选 1.4.4 在两个项目各命中 7 条公告，其中 2 条高危。最终仅在 postman-runtime 下覆盖为 1.6.0。两份锁文件仅更新该包版本、下载地址和完整性摘要。修复范围限 npm 项目，不涵盖独立 Docker 镜像。

## 验证与关闭依据

- [PR #1168](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1168) 的 20 项检查成功，合并提交 `d91f1fed`。[API](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52479236023) 316/316，[CI/CD](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52479236299) 本地 18/18，隔离测试 7/7。
- 外部冒烟曾因 2945 ms 超过 2000 ms 阈值而失败。未调整阈值。合并后四条工作流通过，[部署运行](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/52479972545) 的 staging JUnit 共 18 条，失败、错误、跳过均为 0。
- 两项目 npm audit 中 node-forge 各从 33 条公告降至 0，其他包仍有告警。GitHub 开放告警快照由 88 降至 36，目标包开放数为 0。合并后 API 返回 66 条 node-forge 的 fixed 记录，按历史状态查询，与开放快照净差 52 分开统计。差异原因未确认。

## 后续

[#1167](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1167) 保持开放，2027-01-03 到期。每次更新 Newman 或 runtime 都要复查依赖树及最新公告。上游原生解析到安全版本后移除定向覆盖，复跑两项目安装、审计和集合，核实 GitHub 告警后再关闭该工单。
