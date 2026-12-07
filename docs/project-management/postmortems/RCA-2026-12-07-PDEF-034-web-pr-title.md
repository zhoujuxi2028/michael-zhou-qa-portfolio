# PDEF-034: 网页创建 PR 默认以分支名为标题，触发 Commit Guard 红灯 — RCA

**缺陷 ID**: PDEF-034
**严重度**: P2 Medium
**发现日期**: 2026-12-07
**修复**: Issue #1020（`scripts/create-pr.sh` 包装脚本 + Commit Guard 打开 PR 时自动修正标题）
**影响范围**: 仓库级 PR 创建流程与 `commit-guard.yml`；PR #1019

---

## 1. 问题描述

| 项 | 内容 |
|----|------|
| PR | #1019 |
| 创建方式 | GitHub 网页 *Compare & pull request* 按钮 |
| 标题 | `Feature/llm agent scheduled integration`（分支名；分支有 4 个 commit，GitHub 默认用分支名作标题） |
| 现象 | `Commit Guard / Conventional Commits (subject rules)` 报「不符合 Conventional Commits」（run 47715968277） |
| 处置 | `check-commit-guard.sh --title` 预检后改为 `ci(llm-agent): add weekly real-LLM integration tests (#1009)`，`edited` 事件的 run 绿灯（47716458479） |

同模式累计第 6 次：DEF-022、PDEF-003、PDEF-019、PDEF-031、PDEF-032、PDEF-034。登记表中「再发 1 次考虑 `gh` 包装脚本强制」的阈值已达到。

---

## 2. 根本原因

| 层级 | 原因 |
|------|------|
| 直接 | PR 在网页上创建，标题沿用 GitHub 的默认值（多 commit 时为分支名），创建前没有任何检查 |
| 工具缺口 | PDEF-032 的 `--title` 预检是一条需要人记住的规则；`gh pr create --fill` 与网页按钮的默认标题都绕过了它 |
| 设计 | 所有防线要么在本地（可被绕过），要么只报红不修复；对于「标题可以从 commit 中直接得到」的情况，没有自动纠正 |

前 5 次的修复都在「检查」上加码；这一次的问题是：入口很多（CLI、网页、Copilot），本地检查无法全部覆盖。

---

## 3. 修复

| # | 改动 |
|---|------|
| 1 | `scripts/create-pr.sh`：参数与 `gh pr create` 相同；先调用 `check-commit-guard.sh --title` 预检，拒绝缺少标题、多个标题、`--fill*` / `--web` / `--editor` / `--recover` 和合并短参数；通过后 `exec gh pr create "$@"` |
| 2 | `scripts/suggest-pr-title.sh`：从 commit subject 中选出合规的标题（`feat` > `fix` > 其他 > `docs`，同一优先级取最早） |
| 3 | `commit-guard.yml`：PR `opened` / `reopened` 时若标题不合规，用 `suggest-pr-title.sh` 选出的标题通过 REST API 改标题、留言一次，并在**同一个 run** 中用新标题校验（`GITHUB_TOKEN` 产生的 `edited` 事件不会触发新 run）。`edited` / `synchronize`、dependabot、无合规 subject、fork PR（只读 token）不修正，仍报红 |
| 4 | bats：`create-pr.bats` 16 条、`suggest-pr-title.bats` 11 条，在 repo-meta-ci 中运行 |
| 5 | `CLAUDE.md`、`docs/dev-process-checklist.md`：创建 PR 一律用 `create-pr.sh`，不用网页按钮；改标题仍需 `--title` 预检 |

---

## 4. 验证

见 [实施计划 §7](../../design/plans/2026-12-07-issue-1020-create-pr-wrapper.md)（Stage 4 结果：bats、bash 3.2、变异检查、探针 PR 实测）。

---

## 5. 经验

| 教训 | 行动 |
|------|------|
| 入口多于防线时，「再加一条规则」不会收敛 | 在所有入口汇合处（CI）自动纠正，本地包装脚本只负责常用入口 |
| 能自动推导出正确值时，报红不如直接修正 | 从 commit subject 中选标题，并留言说明，人可以再改 |
| 用 `GITHUB_TOKEN` 做的修改不会触发新的 workflow run | 修正与校验放在同一个 job 内 |
| `gh` 将来可能新增其他标题来源参数 | 升级 gh 后复查 `gh pr create --help`，必要时更新 `create-pr.sh` 的拒绝列表 |
