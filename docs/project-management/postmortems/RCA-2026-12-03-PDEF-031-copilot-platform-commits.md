# PDEF-031: Copilot 平台自动 commit 触发 Commit Guard 红灯 / 不规范 subject 进入 main — RCA

**缺陷 ID**: PDEF-031
**严重度**: P2 Medium
**发现日期**: 2026-12-03
**修复**: Issue #981（Commit Guard 改为校验 PR 标题 + 仓库仅允许 squash merge）
**影响范围**: 仓库级 `Commit Guard` workflow、仓库 merge 设置；PR #979、PR #980

---

## 1. 问题描述

| PR | 现象 |
|----|------|
| #979 | Copilot 平台生成 `Initial plan` / `Apply remaining changes` 两个 commit，`Conventional Commits (subject rules)` 报红，需维护者 squash + force-push |
| #980 | docs-only PR，Commit Guard 因 `paths-ignore` 未运行；单 commit + `COMMIT_OR_PR_TITLE` 使 `Initial plan (#980)` 直接进入 main |

同模式累计：DEF-022、PDEF-003、PDEF-019、PDEF-031（≥ 4 次）。

---

## 2. 根本原因

| 层级 | 原因 |
|------|------|
| 直接 | `Initial plan` 等 commit 由 Copilot cloud agent 平台生成，不受 `copilot-instructions.md` / Husky 约束 |
| 设计 | Commit Guard 校验**中间 commit**，而真正进入 main 的是 **squash commit**；校验对象错位 |
| 设置 | `squash_merge_commit_title=COMMIT_OR_PR_TITLE`：单 commit PR 使用 commit subject 而非 PR 标题 |
| 覆盖 | `paths-ignore: **/*.md, docs/**` 使 docs-only PR 完全跳过校验 |

PDEF-003 / PDEF-019 的修复均停留在文档/指令层，对平台生成的 commit 无效。

---

## 3. 修复

| # | 改动 |
|---|------|
| 1 | `commit-guard.yml`：所有 PR 校验 PR 标题（格式 / ≤ 72 / 无句号），dependabot 除外 |
| 2 | `copilot/*` 分支跳过逐 commit 校验；其他分支保持逐 commit 校验 |
| 3 | 移除 `paths-ignore`；新增 `edited` 触发（改标题后重跑） |
| 4 | 仓库设置：关闭 merge commit / rebase merge，`squash_merge_commit_title=PR_TITLE` |

不变量：**main 上每个 commit subject = 已通过 Commit Guard 校验的 PR 标题**。

---

## 4. 验证

本地抽取 workflow `run` 脚本，9 个场景全部符合预期：

| 场景 | 预期 |
|------|------|
| copilot/*，commit 不规范，标题合规 | ✅ 通过 |
| copilot/*，标题中文 / > 72 / 句号结尾 | ❌ 失败 |
| feature/*，commit 不规范 | ❌ 失败 |
| feature/*，commit 合规，标题不规范 | ❌ 失败 |
| feature/*，全部合规 | ✅ 通过 |
| dependabot/*，标题非规范 | ✅ 通过（跳过） |
| 非 PR 事件 | ✅ 通过（无需校验） |

---

## 5. 经验

| 教训 | 行动 |
|------|------|
| 校验门禁应作用于"最终产物"（main 上的 commit），而非中间过程 | 门禁对象改为 PR 标题 + 强制 squash |
| `paths-ignore` 会让格式类门禁对 docs PR 失效 | 轻量门禁不设 `paths-ignore` |
| 对不可控生成方（平台 bot）加文档约束无效 | 用服务端设置 / CI 约束替代 |
