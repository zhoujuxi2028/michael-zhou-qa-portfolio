# PDEF-032: PR 标题超长触发 Commit Guard 红灯（本地无 PR 标题预检）— RCA

**缺陷 ID**: PDEF-032
**严重度**: P2 Medium
**发现日期**: 2026-12-05
**修复**: Issue #1001（`check-commit-guard.sh --title` + bats 用例 + 流程规则）
**影响范围**: 仓库级本地预检工具与 PR 创建流程；PR #1000

---

## 1. 问题描述

| 项 | 内容 |
|----|------|
| PR | #1000 |
| 标题 | `feat(quality): rule mapping, waiver approver independence and demo script`（73 字符） |
| 现象 | `Commit Guard / Conventional Commits (subject rules)` 报 `PR title 长度 73 > 72`（run 47490038946） |
| 处置 | 标题改为 `feat(quality): add rule mapping, waiver independence and demo script`（68 字符）后通过 |

同模式累计第 5 次：DEF-022、PDEF-003、PDEF-019、PDEF-031、PDEF-032。前 4 次是 commit subject，本次是 PR 标题。

---

## 2. 根本原因

| 层级 | 原因 |
|------|------|
| 直接 | PR 标题由 Agent 手写，`gh pr create` 前没有校验长度 |
| 工具缺口 | PDEF-031（#981）把门禁对象改为 PR 标题，本地工具 `scripts/check-commit-guard.sh` 却只校验 commit；`.husky/pre-push` 只在 push 时触发，覆盖不到 `gh pr create` 和改标题 |
| 操作 | 改标题后 rerun 了旧 run：rerun 沿用旧事件 payload 中的旧标题，再次失败；同时因 concurrency 取消了改标题（`edited` 事件）触发的新 run，需再手动重跑 |

PDEF-031 修正了 CI 侧的校验对象，但本地预检没有同步跟进，形成"CI 校验 PR 标题、本地只校验 commit"的错位。

---

## 3. 修复

| # | 改动 |
|---|------|
| 1 | `scripts/check-commit-guard.sh --title "<PR 标题>"`：与 commit 模式共用 `check_subject`，三条规则与 `commit-guard.yml` 一致 |
| 2 | `scripts/tests/check-commit-guard.bats`：8 条用例（合规 / 恰好 72 / 73 复现 / 非规范格式 / 英文句号 / 中文句号 / 缺参数 / 未知选项） |
| 2b | 未知选项（以 `-` 开头）返回 2：旧版把 `--title` 当作 BASE，回退到 main 后"无 commit 可查"退出 0，形成静默放过 |
| 3 | `repo-meta-ci.yml`：新增 bats 自测步骤，`paths` 增加 `**/*.bats` |
| 4 | `CLAUDE.md`、`docs/dev-process-checklist.md`：`gh pr create` 与 `gh pr edit --title` 前必须跑 `--title`；改标题后重跑 `edited` 事件的 run，不 rerun 旧 run |

---

## 4. 验证

| 检查 | 结果 |
|------|------|
| 测试先行 | `dd82a972` 提交 bats 用例：7 条中 6 条失败（`--title` 未实现） |
| 实现 | `0a220268`：7 / 7 通过 |
| 静默放过 | 在未合入本修复的分支上跑 `--title`，旧脚本输出 `No non-merge commits` 并退出 0（实测于 PR #1003）；补用例先失败、加未知选项校验后 8 / 8 通过 |
| commit 模式回归 | `origin/main..HEAD` 通过；`2881431d`（`Initial plan (#980)`）仍报"不符合 Conventional Commits"，退出码 1 |
| 本 PR 标题 | 创建前 `--title` 预检通过（63 字符） |
| workflow | actionlint 通过；`check-workflow-doc-sync.sh --all` 通过 |

---

## 5. 经验

| 教训 | 行动 |
|------|------|
| 门禁对象变了，本地预检要同步跟进，否则问题只会在 CI 暴露 | 本地工具与 CI 共用同一套规则，并用测试锁定 |
| push 钩子管不到 PR 元数据（标题、描述） | PR 标题预检写进 `gh pr create` 前的固定步骤 |
| rerun 不会读取新的 PR 标题 | 改标题后重跑 `edited` 事件的 run |
| 校验工具对未知输入"静默通过"比报错更危险 | 未知选项一律退出 2，并用测试锁定 |
