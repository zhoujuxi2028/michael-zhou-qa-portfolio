---
name: opt-delivery
description: 端到端交付本仓库（QA Portfolio）的计划类优化项 / 独立 PR（OPT-NNN、批次计划项、issue 清单项）：先做状态对账避免重复已合并工作，再按 context / prompt / harness / loop engineering 完成实施、验证、PR、合并后复核与台账/issue 收口。当用户说「实施 OPT-014」「处理这个优化项」「开独立 PR」「把这个批次项做完」「按计划交付」，或贴出 OPT/issue/计划链接时使用。
user-invocable: true
argument-hint: <OPT 编号|issue 号|URL> [--plan-only|--close-out]
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

# OPT Delivery — 计划项 / 独立 PR 端到端交付

把本仓库（`zhoujuxi2028/michael-zhou-qa-portfolio`）的计划项（`OPT-NNN`、批次计划项、issue 清单项）从「台账里的计划」交付到「已合并 + 已复核 + 已收口」。典型对象如 **OPT-014 独立 PR**（Node 18→22，含 native 依赖 Linux 预验证、workflow 文档同步、合并后 main 工作流观察与收口）。

与其它 skill 分工：`/issue-analysis` 只读分析可行性与进度；`/bugfix` 修缺陷；`/dependency-governance` 管 Dependabot 告警与 routine PR；`/pr-triage` 诊断已开 PR 的 CI 失败；本 skill 负责计划项到收口的完整交付闭环。

## 四项工程基线

| 维度 | 在本 skill 中的落地 |
|---|---|
| **Context engineering** | 上下文按需从 SSOT 文件加载（issue、`optimization-backlog.md` 对应行、`docs/design/plans/` 计划、项目 `CLAUDE.md`、根 `AGENTS.md` / `CLAUDE.md`、受影响 workflow / 源码），只引路径与关键片段、不整篇倾倒；状态落盘到文件层（计划文档 / PR 正文 / issue 评论），不依赖对话记忆；显式区分「已核实事实 / 假设待验证 / 未知」 |
| **Prompt engineering** | 每步有明确目标、约束、输出契约与停止条件；任务简报与最终报告用固定结构（见「输出格式」）；验收标准必须可执行验证（命令 + 预期），不用模糊判据 |
| **Harness engineering** | 所有验证靠工具与门禁：分支白名单（`fix/*` / `docs/*`，禁止在 `main` 改）、`scripts/check-commit-guard.sh`、`scripts/create-pr.sh`、`scripts/check-markdown-links.sh`、`scripts/check-workflow-doc-sync.sh`、项目测试/覆盖率、native 依赖 Linux 预验证（`test-linux.sh`）、CI 检查；不写 `\|\| true` / `continue-on-error`、不跳用例、不削弱断言 |
| **Loop engineering** | 执行→验证→反馈循环显式化并限次：每轮记录「改动 → 命令 → 结果」，失败分类后修复；同一失败连续 2 轮或循环满 3 轮升级人工；中断后按落盘状态幂等续跑；循环在本地门禁 + CI + 合并后复核 + 台账/issue 收口全部通过后才终止 |

## Usage

```
/opt-delivery OPT-014                  # 全流程：对账 → 简报 → 实施 → 门禁 → PR/CI Loop → 合并后复核 → 收口
/opt-delivery 1178 --plan-only         # 只做第 0–2 步：状态对账 + 方案，不改代码
/opt-delivery OPT-014 --close-out      # 已实施项只做收口：台账回写 + issue 勾选/评论/关闭
```

## 第 0 步：状态对账（先确认是否已做过）

1. **定位对象**：OPT 编号 → `docs/project-management/optimization-backlog.md` 对应行、关联 issue（如 `#1178`）、计划文档（`docs/design/plans/`、`docs/superpowers/plans/`）；issue → 正文清单与关联 OPT。
2. **核对 main 实际**（先同步基线，沙箱内用 HTTPS refspec）：

```bash
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
git fetch https://github.com/$REPO.git main:refs/remotes/origin/main
git log --oneline origin/main -1
```

   - 找合并 PR：`gh pr list --repo "$REPO" --state all --search "<OPT 编号|关键词>" --json number,title,state,mergedAt,mergeCommit`，逐个 `gh pr view <PR> --json files,mergeCommit` 核对实际改动；
   - 核对 main 现状：`git show origin/main:<path>`、`git grep <pattern> origin/main -- <path>`（工作区非 main 时只读远端）。
3. **三种结论再行动**：
   - **未实施** → 走第 1–4 步；
   - **已实现未收口**（main 已改，台账 / issue 未回写）→ 只做第 5 步收口，不重复改代码；
   - **已收口 / 已取消** → 报告证据并停止。
4. 一个 issue 覆盖多个项时只处理用户指定的 OPT / 批次项，不擅自扩大范围；有关联未关闭的开放 PR / issue 先列出。

## 第 1 步：Context 组装与任务简报（Context engineering）

按需加载（读路径 + 片段，不粘贴全文）：
- issue / backlog 行 / 计划文档；相关项目 `CLAUDE.md` 与根 `CLAUDE.md`、`AGENTS.md` 对应规则（native 依赖、workflow 登记、覆盖率、分支与提交规范、端口分配）；
- 受影响文件现状（workflow、composite action、`package.json` 的 `engines`、依赖版本、脚本）；
- 历史同类 PR 与缺陷台账（`docs/project-management/defect-tracking/defect-register.md`）避免重复踩坑。

产出「任务简报」（写入计划文档或 PR 正文，不只留在对话里）：
- 目标 / 非目标；验收标准（可执行命令或配置值）；影响文件清单；
- 已知事实 vs 待验证假设；前置依赖（如 native 依赖的 Linux 预验证、上游修复）；
- 风险与回滚方式。

信息不足、验收标准缺失 → 列问题问用户，不臆测范围。

## 第 2 步：方案与授权（决策点）

1. 最小改动方案：逐文件改法（1–3 句）、为什么这样改、备选方案与取舍；不做顺手重构。
2. 命中以下高风险项先停下请用户确认：
   - native 依赖（`better-sqlite3`、`bcrypt`、`sharp`、`canvas` 等）变更或升级；
   - workflow 触发器 `push` / `paths` / `permissions` 变更、删除 masking、放宽门禁；
   - 跨多项目、需要新依赖、改公共行为或超出计划范围的文件。
3. `--plan-only` 在此输出简报 + 方案并停止。

## 第 3 步：实施与本地门禁（Harness engineering）

1. **分支**：代码/配置改动用 `fix/*`，纯文档用 `docs/*`；禁止在 `main` 改。
2. **最小改动**：保持与周边代码 / 文档风格一致。
3. **执行门禁并记录命令与结果**（缺一不算通过）：
   - 项目级：按 `AGENTS.md` 表对应项目跑测试 / 覆盖率 / lint；改动 `projects/platform/performance-testing-platform/` 跑其 `scripts/test-linux.sh`，改动 `projects/platform/microservice-testing-platform/` 跑其 `scripts/test-linux.sh`（默认 `node:22` 官方镜像，可用 `NODE_VERSION` 覆盖；容器内 `npm ci` 会覆盖本地 `node_modules`，测完恢复）；
   - native 依赖：精确版本（无 `^`）且 Linux 预验证通过（macOS 绿 ≠ Linux 安全；`node:*-slim` 缺 `ps` / `lsof`，用完整镜像）；
   - 文档：`bash scripts/check-markdown-links.sh <changed .md>`；
   - workflow：`bash scripts/check-workflow-doc-sync.sh <changed files>`，同步根 `README.md` / `CLAUDE.md` 登记；
   - 提交前：`bash scripts/check-commit-guard.sh --title "<PR 标题>"`。
4. **严禁掩盖失败**：不写 `|| true`、`continue-on-error`，不跳过用例、不削弱断言、不以 `--collect-only` 作为最终命令。
5. **提交与 PR**：Conventional Commits（subject ≤ 72、无结尾句号）；`bash scripts/create-pr.sh --title "<PR 标题>" --body-file <body.md>`（禁止 `--fill` / `--web` / `--editor`）；正文含 Summary + Test Plan + 关联 issue / OPT（需合并后复核再关的只写「跟踪于 #N」，不写 `Closes`）。沙箱内 push 优先用 HTTPS：`git -c credential.helper='!gh auth git-credential' push https://github.com/<owner>/<repo>.git <branch>:refs/heads/<branch>`（默认 SSH 会卡 host key；分支含 `.github/workflows/*.yml` 时 gh token 缺 `workflow` scope 会被 HTTPS 拒绝，改用非交互 SSH：`GIT_SSH_COMMAND='ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null' git push git@github.com:<owner>/<repo>.git <branch>:refs/heads/<branch>`）。

## 第 4 步：Loop 控制（Loop engineering）

1. **观察**：PR 刚建时先轮询 `gh pr view <N> --json statusCheckRollup --jq '.statusCheckRollup|length'` 直到 > 0，再 `gh pr checks <N> --watch --interval 10`；同时核对 head。
2. **分类**：失败归因——代码/配置失败 → 修复；明确的基础设施瞬时失败（如镜像源连接重置）→ 记录原始日志与原因后重跑一次；既有失败模式 → 转 `/pr-triage`。
3. **修复与记录**：最小修复后重跑受影响验证；每轮在 PR 评论或计划文档追加一行「轮次 / 失败摘要 / 修复 / 结果」。
4. **限次升级**：同一失败连续 2 轮未解决、或循环满 3 轮 → 停止并升级人工，附已尝试证据；不得用无限重跑掩盖真实失败。
5. **合并前复核**：确认当前 head == 验证过绿的 head 且 `mergeable=CLEAN`；共享写操作经用户授权后 `gh pr merge <N> --squash`（沙箱内不带 `--delete-branch`，其隐式 SSH fetch 会挂起；远端分支随合并自动删除，合并后本地 `git branch -D <branch>` 并用 HTTPS refspec 同步 `main`）。
6. **合并后复核**（PR CI 覆盖不到也要做）：读 merge SHA 对应 main workflow run 至完成；对 PR 不触发的 workflow（`cicd-demo-deploy.yml`、`nightly-soak.yml`、`docker-tests.yml`、`llm-agent-integration.yml`，以及 `k8s-ci.yml` 的 integration job）按 `docs/process/dependabot-maintenance.md` 的方式补验证（main push 触发或 `gh workflow run` dispatch，注意 `cicd-demo-deploy` 的生产审批会占住 concurrency，必要时 `skip_production=true`），记录 run 链接与结果。
7. **断点续跑**：流程中途失败或中断后，回到第 0 步以落盘状态重新对账：已合并的核对 merge SHA 后跳过；开放 PR 从第 4 步续跑；不重做已完成改动。

## 第 5 步：收口（台账 / issue / 变更日志）

1. **台账**：`optimization-backlog.md` 对应 OPT 状态 → `Done（#PR）`，变更日志追加一行（日期 + OPT + 改动摘要 + PR / merge SHA）；涉及缺陷同步 `defect-register.md` / `cicd-defects-log.md`。
2. **issue**：只为有证据的项勾选 checkbox；在 issue 评论复核证据（merge SHA、验证与合并后结果）；按用户授权关闭 issue——issue 含多个项时只勾已完成项，不整单关闭。
3. 收口改动单独成 PR 时，只有该 issue 全部完成才在正文写 `Closes #<N>`；部分完成写「跟踪于 #N」。
4. **回溯**：一句话记录「漏出阶段 / 原因 / 改进落点」（需要时按 `/bugfix` 第 4 步口径）；无流程级缺口写「无需流程改动」。

## 输出格式

| 项 | 内容 |
|---|---|
| 对象 / 对账结论 | OPT / issue、结论（未实施 / 已实现未收口 / 已收口 / 取消）与证据 |
| Context 简报 | 目标 / 非目标、验收标准、影响文件、已知事实 vs 假设、前置依赖 |
| 实施与变更 | 改动文件与摘要（file:line）、方案取舍 |
| 验证证据 | 每条门禁命令 + 结果、CI 结果、PR 链接 |
| Loop 记录 | 轮次、失败与分类、修复、重跑结果、是否触及限次升级 |
| 合并后复核 | merge SHA、main workflow run 结果、未触发 workflow 的补验证方式与结果 |
| 收口 | 台账 / 变更日志、issue 勾选 / 评论 / 状态、后续项 |
| 待确认 | 需用户拍板或授权的动作 |

## 硬规则

1. **先对账再动手**：已合并的项不得重做；「已实现未收口」只做收口。
2. **禁止掩盖失败**：不写 `|| true`、`continue-on-error`，不跳过用例、不削弱断言、不以 `--collect-only` 作为最终命令；只信命令输出与 CI 结果。
3. **Harness 门禁不可跳过**：分支白名单、commit guard、create-pr、markdown links、workflow-doc-sync、项目测试 / 覆盖率、native 依赖 Linux 预验证；macOS 绿 ≠ Linux 安全。
4. **Loop 有退出条件**：同失败连续 2 轮或满 3 轮升级人工；中断后续跑以落盘状态为准，不沿用旧 head / 旧 run 结论。
5. **共享写操作先确认**：评论、合并、关闭 issue、force push 等，除非用户已明确授权处理完该对象。
6. **范围与授权**：高风险项与计划外扩张先停下问用户；不在 `main` 修改。
7. **收口有证据**：勾选 / 关闭 / 台账 Done 必须附 merge SHA、CI 与合并后验证结果；部分完成不关闭 issue。
8. **保持两处 skill 同步**：修改本 skill 时同步 `.qoder/skills/opt-delivery/SKILL.md` 与 `.claude/skills/opt-delivery/SKILL.md`，并维护 `AGENTS.md` 与 `.qoder/README.md` 索引。
