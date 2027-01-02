---
name: cypress-compatibility
description: Use when Cypress upgrades, removed APIs, Node or browser compatibility, environment variables, or CI and container versions cause or risk test failures in this repository.
user-invocable: true
argument-hint: <项目目录|问题描述> [--diagnose-only]
---

# Cypress 兼容性诊断与迁移

适用于仓库内独立 Cypress 项目。默认只诊断并提出方案；修改范围、跨项目迁移和共享写操作须经用户确认。依赖 PR 使用 `dependency-governance`，一般缺陷使用 `bugfix`，已有 PR 的 CI 失败使用 `pr-triage`。

## 诊断

1. 在非 main 分支确认目标项目、工作区和授权范围；记录 manifest、lockfile、Node、浏览器、Cypress npm 包及二进制的实际版本，不假定不同项目相同。
2. 查对应版本的 [Cypress 迁移指南](https://docs.cypress.io/app/references/migration-guide) 和 Node 支持矩阵；比较本地、CI、Docker/Helm/K8s 镜像、挂载目录和入口命令，不能从镜像标签推断实际执行版本。
3. 不读取真实凭据，梳理 `Cypress.env()` 及相关配置、脚本、插件和 `CYPRESS_*` / `--env` 来源；区分公开值、敏感值以及同步调用链。先复现失败，记录命令、版本与关键错误；无法复现则报告阻塞。
4. 区分真实浏览器测试、离线 smoke 和真实外部系统测试；确认每项 CI 是否实际运行，不能将 lint、计数或跳过的 job 视为浏览器通过。

## 迁移与验证

1. 经用户评审后选择受支持的 Node LTS 与最小必要升级；不自动升级其他项目或全部依赖。
2. 按[官方配置迁移指南](https://docs.cypress.io/app/references/migration-guide/migrating-away-from-cypress-env.md)：公开值使用 `Cypress.expose()`；敏感值使用异步 `cy.env()`，不得写入 `expose`、同步公共对象、日志或断言输出。按需重构同步调用链，保留原有覆盖优先级和行为。
3. `CYPRESS_*` / `--env` 不会自动进入 `expose`：只映射确认可公开的键，显式 `--expose` 优先；不得批量复制 `config.env`。保留 Node 进程中 SSH 等敏感配置的使用方式。
4. 先写可复现旧问题的测试并观察失败，再迁移；用假凭据测试覆盖配置、覆盖优先级、缺失凭据和登录路径，不访问真实目标或输出秘密。
5. 使用目标 Node 版本干净安装，检查 install scripts 与二进制；执行项目 lint、真实浏览器离线回归和受影响的其他测试。检查容器中的实际版本并运行相应用例；每个项目按映射核对当前 head 的 CI。
6. 无 Docker、外部系统、凭据或 CI 授权时明确列为未验证；不得弱化断言、跳过用例、掩盖失败或将离线 smoke 描述为完整 E2E。共享写操作、创建 PR 和合并遵循用户授权及仓库阶段门禁。

## 输出

逐项目报告版本矩阵、复现与根因、变更、精确验证命令和结果、CI 与容器状态、未覆盖范围和后续阻塞。`--diagnose-only` 不修改文件。
