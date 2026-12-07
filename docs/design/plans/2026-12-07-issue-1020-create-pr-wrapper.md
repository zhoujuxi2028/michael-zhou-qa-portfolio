# #1020 实施计划：create-pr 包装脚本 + PR 标题自动修正

> 阶段：1+2 合并（需求 + 设计）。范围：包装脚本 + 方案 A（打开 PR 时自动修正标题），2026-12-07 用户确认。Issue：[#1020](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1020)。缺陷登记：PDEF-034（P2）。

## 1. 需求确认

**问题**：PR #1019 通过 GitHub 网页上的 *Compare & pull request* 按钮创建。分支上有多个 commit 时，标题默认取分支名（`Feature/llm agent scheduled integration`），导致 Commit Guard 报红（run 47715968277）。PDEF-032 的 `check-commit-guard.sh --title` 只有在有人记得手动执行时才起作用。这是同类问题第 6 次（DEF-022、PDEF-003、PDEF-019、PDEF-031、PDEF-032、PDEF-034），已达到登记表中「再发 1 次考虑 `gh` 包装脚本强制」的阈值。

**`gh pr create` 中可以绕过显式标题的方式**（`gh pr create --help` 实测）：

| 方式 | 标题来源 | 风险 |
|------|----------|------|
| 不传 `--title` | 交互式提示 | 未经校验 |
| `-f/--fill`、`--fill-first`、`--fill-verbose` | commit 信息；有多个 commit 时 `--fill` 取**分支名** | 与 PDEF-034 相同 |
| `-w/--web` | 浏览器中编辑 | 与 PDEF-034 相同 |
| `-e/--editor` | 编辑器第一行 | 未经校验 |
| `--recover` | 上次失败时的输入 | 未经校验 |

**需求**：

| ID | 需求 |
|----|------|
| CPR-01 | `scripts/create-pr.sh` 可直接替代 `gh pr create`：参数与 `gh pr create` 相同，在命令前加上 `bash scripts/create-pr.sh` 即可 |
| CPR-02 | 必须显式给出标题：`--title X`、`--title=X` 或 `-t X`；缺少标题时退出 2，且不调用 gh |
| CPR-03 | 先运行 `check-commit-guard.sh --title`；不通过则退出 1，不调用 gh，并输出规则说明 |
| CPR-04 | 拒绝上表中会绕过标题的参数（`--fill*`、`-f`、`--web`、`-w`、`--editor`、`-e`、`--recover`），以及合并写法的短参数（如 `-dw`），退出 2 |
| CPR-05 | 只能给出一个标题；出现多个时退出 2（gh 会取最后一个，可能与校验的不是同一个） |
| CPR-06 | 校验通过后用 `exec gh pr create "$@"` 原样转发参数（含空格的参数保持完整），退出码与 gh 一致 |
| CPR-07 | `-h/--help` 输出用法，退出 0，不调用 gh |
| CPR-08 | bats 测试（桩 gh 放在 PATH 中，记录收到的参数）由 repo-meta-ci 运行；兼容 macOS bash 3.2 |
| CPR-09 | 规则：CLAUDE.md 与 checklist（中英文两处）规定用包装脚本创建 PR、不使用网页按钮；如果已在网页上创建，立即预检标题后改标题，不 rerun 旧 run |
| CPR-10 | 登记 PDEF-034 并编写 RCA；模式追踪更新为 6 次 |
| CPR-11 | **自动修正（方案 A）**：PR 在 `opened` / `reopened` 时标题不合规，Commit Guard 从 PR 的 commit subject 中选出合规的一个，用 `gh pr edit` 改为该标题，并用改后的标题完成本次校验 |
| CPR-12 | 选择规则：只考虑合规的 subject（不含 merge commit）；类型优先级 `feat` > `fix` > 其他 > `docs`；同一优先级取最早的 commit。逻辑放在 `scripts/suggest-pr-title.sh`（从 stdin 读取 subject，输出选中的标题；没有合规的则退出 1），用 bats 测试 |
| CPR-13 | 修正成功后在 PR 中评论一次：原标题 → 新标题，并提示可以再手动修改（修改后由 `edited` 事件重新校验） |
| CPR-14 | 不自动修正的情况：`edited` / `synchronize` 事件（尊重人工修改的标题，沿用 PDEF-032 规则）；`dependabot/*` 分支（标题已跳过校验）；没有合规的 subject；改标题失败（来自 fork 的 PR 只有只读 token）。这些情况保持现在的行为：报红，并在错误信息中给出规则 |
| CPR-15 | 安全：PR 标题与 commit subject 都是不可信输入，只通过 env / stdin 传递，不直接拼进 `run:`；写权限只授予 conventional-commits 这一个 job（`pull-requests: write`），secret-scan job 保持只读 |

**不在范围**：

| 项 | 原因 |
|----|------|
| 包装 `gh pr edit --title` | 改标题沿用 PDEF-032 的手动预检规则；本次只处理「创建」这个入口。如需包装可另开 Issue |
| 拦截网页创建 | 技术上无法拦截；改为在 CI 中自动修正（CPR-11） |
| Claude Code PreToolUse 钩子拦截直接调用 `gh pr create` | 本次的第 6 次是人工在网页上创建，与 Agent 无关；如需再加强可另开 Issue |
| 修正 commit subject 本身不合规的情况 | 逐 commit 校验保持不变；需要 rebase，无法自动处理 |

**验收标准**：

- [ ] `bash scripts/create-pr.sh --title "Feature/llm agent scheduled integration" ...` 被拒绝（复现 PDEF-034），且 gh 未被调用
- [ ] 标题合规时，gh 收到的参数与传入的完全一致
- [ ] `--fill` / `--web` / `--editor` / `--recover` / 缺少标题 / 多个标题 都被拒绝
- [ ] bats 全部通过（含 bash 3.2）；repo-meta-ci 绿灯
- [ ] Stage 5 使用本脚本创建本 PR（自举验证）
- [ ] 探针 PR 以分支名作为标题打开（复现 #1019）→ 标题被自动改为合规的 subject，留下一条评论，Commit Guard 绿灯
- [ ] 探针 PR 中没有合规的 subject → 不修改标题，Commit Guard 报红
- [ ] 打开 PR 后手动改成不合规的标题（`edited`）→ 不自动修正，报红

## 2. 架构审查

| 问题 | 结论 |
|------|------|
| 是否已有类似实现 | 标题规则已在 `scripts/check-commit-guard.sh --title` 中（与 `commit-guard.yml` 一致）。包装脚本**直接调用它**，不重复实现规则 |
| 新增文件的职责 | `scripts/create-pr.sh`：解析参数、拒绝绕过方式、预检标题、转发给 gh。`scripts/tests/create-pr.bats`：测试 |
| 测试方式 | 参照 `lint-staged-ruff.bats`：桩命令放在 PATH 中，并支持 `TEST_BASH=/bin/bash` 验证 bash 3.2 兼容 |
| 自动修正放在哪里 | 放在 Commit Guard 的 conventional-commits job 内，**作为校验之前的一个 step**，而不是单独建一个 workflow。原因：用 `GITHUB_TOKEN` 修改标题产生的 `edited` 事件**不会触发新的 workflow run**。如果单独建 workflow，Commit Guard 会一直停留在旧标题的红灯；放在同一个 job 里，可以用改后的标题完成本次校验 |
| 规则是否重复 | `suggest-pr-title.sh` 调用 `check-commit-guard.sh --title` 判断是否合规。`commit-guard.yml` 中内联的规则仍有一份（现状如此）；三处规则一致由 bats 中的同一组用例保证，合并为一份不在本次范围 |

## 3. 设计

```
bash scripts/create-pr.sh [gh pr create 参数...]
  逐个解析参数：
    -h/--help                          → 输出用法，exit 0
    --title X / --title=X / -t X       → 记录标题；重复出现 → exit 2
    -f -w -e / --fill* --web --editor --recover → exit 2（说明原因）
    -xy 这类合并短参数（单个 -，长度 > 2） → exit 2（请分开写）
    其他需要取值的参数（-b -B -F -H -a -l -m -p -r -R -T 及对应长参数）→ 跳过下一个参数（参数值不参与判断）
  没有标题 → exit 2
  bash check-commit-guard.sh --title "$title" → 失败则 exit 1
  exec gh pr create "$@"
```

| 决策 | 理由 |
|------|------|
| 参数与 `gh pr create` 完全相同，而不是另设一套接口 | 规则可以写成「把 `gh pr create` 换成 `bash scripts/create-pr.sh`」，记忆成本最低 |
| 取值参数跳过下一个参数 | 避免把 `--body "-f ..."` 这类参数值误判为 `-f` |
| 拒绝合并短参数，而不是逐字符解析 | 实现简单且没有漏洞；正常使用不会用到合并写法 |
| 调用 `check-commit-guard.sh`，不复制规则 | 规则只有一处，与 CI 保持一致 |
| `exec` 转发 | 退出码、输出、交互行为与 gh 完全一致 |
| bash 3.2：空数组展开用 `${a[@]+"${a[@]}"}` | 在 `set -u` 下，bash 3.2 展开空数组会报 unbound variable（#1010 中遇到过同类问题） |

**自动修正（Commit Guard 中新增 step，位于校验之前）**：

```
if: action ∈ {opened, reopened} 且 head_ref 不是 dependabot/*
  check-commit-guard.sh --title "$PR_TITLE" 通过 → 什么都不做
  否则 git log --reverse --no-merges --format=%s BASE..HEAD | suggest-pr-title.sh
    选出标题 → gh pr edit --title；成功则评论一次，并输出 title=<新标题>
    没选出 / gh 失败 → ::warning::，不输出（校验 step 照常报红）
校验 step：PR_TITLE = steps.autofix.outputs.title || github.event.pull_request.title
```

用 #1019 / #1014 / #1000 / #1040 的真实 commit 检验选择规则：

| PR | 选出的标题 | 人工最终标题 |
|----|------------|--------------|
| #1019 | `feat(llm-agent): add LLM config precheck script (#1009)` | `ci(llm-agent): add weekly real-LLM integration tests (#1009)` |
| #1014 | `fix(repo): run ruff per project in pre-commit (#1010)` | 相同 |
| #1000 | `feat(quality): require independent approver role for waivers` | `feat(quality): add rule mapping, waiver independence and demo script` |
| #1040 | `docs(llm-agent): record stage 4 results for weekly integration (#1009)` | `docs(llm-agent): close out weekly real-LLM integration (#1009)` |

选出的标题都合规且贴近 PR 内容，但不一定是最佳标题，所以 CPR-13 用评论提示可以再改。目标是「不因标题报红」，而不是「自动写出最好的标题」。

**文件变更**：

| 文件 | 变更 |
|------|------|
| `scripts/create-pr.sh` | 新增 |
| `scripts/tests/create-pr.bats` | 新增：合规转发 / PDEF-034 复现 / 超长 / 缺少标题 / 多个标题 / 拒绝 4 类绕过参数 / 合并短参数 / `--title=` 与 `-t` 写法 / 含空格参数 / 取值参数中的 `-f` 不误判 / gh 退出码传递 / help |
| `scripts/suggest-pr-title.sh` | 新增（CPR-12） |
| `scripts/tests/suggest-pr-title.bats` | 新增：类型优先级 / 同优先级取最早 / 跳过不合规 / 全部不合规时退出 1 / 空输入 / 含特殊字符（`$`、反引号、引号）的 subject 原样输出 / #1019 等真实数据 |
| `.github/workflows/commit-guard.yml` | conventional-commits job：`pull-requests: write`；新增自动修正 step；校验 step 改用修正后的标题 |
| `.github/workflows/repo-meta-ci.yml` | bats 步骤增加 `create-pr.bats`、`suggest-pr-title.bats` |
| `CLAUDE.md` | PDEF-032 段落改为使用包装脚本；提交路径表增加「网页创建」一行（CI 自动修正兜底）；增加「不使用网页按钮」的规则；GitHub Actions 表中 commit-guard 的说明增加自动修正 |
| `docs/dev-process-checklist.md` | Stage 5 中英文各两行改为使用包装脚本 |
| `defect-register.md` | 登记 PDEF-034；模式追踪 5 → 6；变更记录 |
| `postmortems/RCA-2026-12-07-PDEF-034-web-pr-title.md` | 新增 RCA |

## 4. 任务

| # | 任务 | 提交 |
|:--:|------|------|
| 0 | 本计划文档 | `docs(repo): plan create-pr wrapper (#1020)` |
| 1 | 先写 bats 测试（失败），再写脚本让测试通过 | `feat(repo): add create-pr wrapper with title precheck (#1020)` |
| 2 | 先写 bats 测试（失败），再写 `suggest-pr-title.sh` | `feat(repo): add PR title suggester from commits (#1020)` |
| 3 | Commit Guard 自动修正 step；repo-meta-ci 接入两个 bats | `ci(repo): auto-fix noncompliant PR titles on open (#1020)` |
| 4 | 规则与 PDEF-034 文档（CLAUDE.md / checklist / register / RCA） | `docs(repo): record PDEF-034 and create-pr rule (#1020)` |

## 5. 风险

| ID | 风险 | 概率 | 影响 | 缓解 |
|----|------|:--:|:--:|------|
| RSK-1020-1 | 仍有人使用网页按钮或直接调用 `gh pr create`（规则没有被执行） | 中 | 低 | CI Commit Guard 兜底；CLAUDE.md 写明发生后的处理方式；模式追踪继续计数 |
| RSK-1020-2 | gh 将来新增其他标题来源参数，包装脚本未拒绝 | 低 | 低 | 只有显式给出的标题才会被转发；新参数仍需与 `--title` 同时出现，且 gh 以显式标题为准。在 RCA 中记录：升级 gh 后复查 `--help` |
| RSK-1020-3 | 参数值以 `-` 开头且恰好是取值参数时被误判（如 `--body -t`） | 低 | 低 | 取值参数会跳过下一个参数；bats 覆盖该场景 |
| RSK-1020-4 | macOS bash 3.2 不兼容 | 中 | 中 | `TEST_BASH=/bin/bash` 跑完整 bats |
| RSK-1020-5 | 端到端验证会真的创建 PR | 中 | 低 | Stage 4 用 `--dry-run` 验证转发；真实创建只在 Stage 5 用本 PR 进行一次自举验证 |
| RSK-1020-6 | 给 Commit Guard 增加写权限，扩大了被注入时的影响 | 低 | 中 | 只授予一个 job 的 `pull-requests: write`；不可信输入只经 env / stdin 传递；来自 fork 的 PR 拿到的是只读 token；actionlint + shellcheck 检查 |
| RSK-1020-7 | 自动修正后 Commit Guard 不会被再次触发（`GITHUB_TOKEN` 产生的事件不触发 workflow），导致状态与标题不一致 | 中 | 中 | 在同一个 job 内用改后的标题完成校验（见第 2 节）；探针 PR 实测 |
| RSK-1020-8 | 选出的标题不是最佳的，人不再去改 | 中 | 低 | 评论中给出原标题和新标题并提示可以修改；合并前仍需人工审查 |
| RSK-1020-9 | 需要在 PR 上实测，验证前 workflow 必须已在 PR 分支中（`pull_request` 使用 PR 中的 workflow 版本） | 高 | 低 | 用探针 PR（关闭后删除分支）验证 3 条验收场景；探针 PR 故意用不合规标题，所以直接调用 `gh pr create`，不经过包装脚本 |

## 6. 验证（Stage 3+4）

| 层 | 内容 |
|----|------|
| 单元 | `bats scripts/tests/create-pr.bats`（新增）+ 现有两个 bats（回归）；`TEST_BASH=/bin/bash` |
| 变异检查 | 人工变异：不检查标题 / 不拒绝 `--fill` / 不拒绝 `--web` / 取值参数不跳过下一个 / 不传递 gh 退出码 / 允许多个标题。bats 必须全部检出 |
| 端到端 | 真实 gh：`bash scripts/create-pr.sh --dry-run --title ... --body ...` 能转发；PDEF-034 中的标题被拒绝 |
| 静态 | `bash -n`、shellcheck、actionlint、workflow 与文档同步检查、Markdown 链接检查 |
| 自动修正（真实 PR） | 探针 PR 3 个场景：分支名标题 → 自动修正并绿灯；没有合规的 subject → 报红；手动改成不合规的标题（`edited`）→ 不修正，报红。验证后关闭探针 PR 并删除分支 |
| CI | PR 中 repo-meta-ci 绿灯；用临时分支植入变异，确认 CI 报红 |

## 7. Stage 3+4 结果（2026-12-07）

| 项 | 结果 |
|----|------|
| TDD | `create-pr.bats` 16 条、`suggest-pr-title.bats` 11 条：实现前全部失败（RED），实现后全部通过（GREEN） |
| 单元 | bats 48/48（新 27 + `check-commit-guard` 8 + `lint-staged-ruff` 13）；`TEST_BASH=/bin/bash`（macOS bash 3.2）48/48 |
| 变异检查 | 13 个人工变异全部被检出。包装脚本 8 个：不预检 / 允许 `--fill*` / 允许 `--web` / 取值参数不跳过 / 吞掉 gh 退出码 / 允许多个标题 / 允许合并短参数 / 允许 `--editor`、`--recover`。选标题脚本 5 个：无类型优先级 / 取最晚 / 不校验合规 / docs 不降级 / 保留行尾 `\r` |
| step 本地回放 | 从 `commit-guard.yml` 取出自动修正 step，用桩 gh 回放 4 种情况：分支名标题 → PATCH + 评论 + 输出新标题；合规标题 → 不调用 gh；改标题失败 → 告警、无输出；没有合规 subject → 告警 |
| 端到端（真实 gh） | `create-pr.sh --dry-run`：合规标题原样转发；PDEF-034 标题 → 退出 1；`--web` → 退出 2；未创建 PR |
| 探针 PR（真实 Commit Guard） | 场景 1 #1041 标题 `Fix/pr title probe a 1020` → 自动改为 `feat(repo): add create-pr wrapper with title precheck (#1020)`，留言 1 条，同一 run 用新标题校验通过（run 47806442865），**没有**产生额外的 run。场景 2 #1042 只有 `WIP probe` commit → 告警「没有可用作标题的合规 commit subject」，报红（run 47806455171）。场景 3 #1041 手动改为 `Probe a edited by hand` → 自动修正 step 跳过，报红（run 47806624895）。探针 PR 已关闭，分支已删除 |
| 静态 | shellcheck（新增文件）、`bash -n`（bash 5 / 3.2）、actionlint（CI 同参数，28 个 workflow；改动的 2 个含 shellcheck）、workflow 与文档同步（变更 + 全量 28）、Markdown 链接、Commit Guard（6 个 commit）全部通过 |
| CI 绿灯 | repo-meta-ci（`workflow_dispatch`，run 47806378818）：bats 48/48，success |
| CI 报红验证 | 探针分支植入变异 M1（不预检标题），repo-meta-ci run 47806806422：bats 失败 3 条（与本地变异结果一致） |
| 覆盖率 | 不适用（bash 脚本无覆盖率工具），以变异检查代替 |

**实施偏差**：

| 计划 | 实际 | 原因 |
|------|------|------|
| `gh pr edit --title` 改标题 | `gh api -X PATCH repos/.../pulls/N`，评论用 `gh api .../issues/N/comments` | 部分 gh 版本的 `pr edit` 会因 Projects (classic) 弃用报错；REST 调用更稳定，且 `-f` 按原样传字符串，不读取 `@文件` |
| 无 | 修正了一处 bash 中文紧跟 `$a` 的问题（`${a}`） | 与 #1010 同类：变量名后紧跟全角字符会被当作变量名的一部分；bats 首次运行即检出 |
