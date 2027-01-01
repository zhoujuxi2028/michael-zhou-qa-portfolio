# Dependabot 常规更新 PR 分组设计

## 目标

减少未来 Dependabot 的 npm、Docker、pip 常规更新 PR 数量；不改变更新频率、目录范围、major 更新策略或现有 PR。

## 方案

在 `.github/dependabot.yml` 的 npm、Docker、pip `routine-updates` 组中移除 `group-by: dependency-name`。保留 minor/patch 分类，使常规依赖升级按更新组批量合并；major 分组及其 `group-by` 配置不变。

`group-by: dependency-name` 用于跨目录合并相同依赖的更新。移除后，Dependabot 不再按依赖名跨目录聚合；常规更新将按配置中的更新组批处理，实际 PR 数量取决于受影响的目录和更新。预计可将同一目录的多个常规依赖更新合并，但不保证所有目录只产生一个 PR。

## 边界与验证

- 不关闭、改写或重开任何现有 PR。
- 不修改 GitHub Actions、Terraform、Performance Testing Platform 的分组规则。
- 保留月度检查计划、现有目录、labels、commit-message、忽略规则及 major 组。
- 验证 Dependabot YAML 语法，并检查 diff 确认只移除了三处 routine 组的 `group-by`。
