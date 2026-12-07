# #1020 实施计划：create-pr 包装脚本（PR 标题强制预检）

> 阶段：1+2 合并（需求 + 设计）。Issue：[#1020](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1020)。缺陷登记：PDEF-034（P2）。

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

**不在范围**：

| 项 | 原因 |
|----|------|
| 包装 `gh pr edit --title` | 改标题沿用 PDEF-032 的手动预检规则；本次只处理「创建」这个入口。如需包装可另开 Issue |
| 拦截网页创建 | 技术上无法拦截；由 CI Commit Guard 兜底（已知限制） |
| Claude Code PreToolUse 钩子拦截直接调用 `gh pr create` | 本次的第 6 次是人工在网页上创建，与 Agent 无关；如需再加强可另开 Issue |

**验收标准**：

- [ ] `bash scripts/create-pr.sh --title "Feature/llm agent scheduled integration" ...` 被拒绝（复现 PDEF-034），且 gh 未被调用
- [ ] 标题合规时，gh 收到的参数与传入的完全一致
- [ ] `--fill` / `--web` / `--editor` / `--recover` / 缺少标题 / 多个标题 都被拒绝
- [ ] bats 全部通过（含 bash 3.2）；repo-meta-ci 绿灯
- [ ] Stage 5 使用本脚本创建本 PR（自举验证）

## 2. 架构审查

| 问题 | 结论 |
|------|------|
| 是否已有类似实现 | 标题规则已在 `scripts/check-commit-guard.sh --title` 中（与 `commit-guard.yml` 一致）。包装脚本**直接调用它**，不重复实现规则 |
| 新增文件的职责 | `scripts/create-pr.sh`：解析参数、拒绝绕过方式、预检标题、转发给 gh。`scripts/tests/create-pr.bats`：测试 |
| 测试方式 | 参照 `lint-staged-ruff.bats`：桩命令放在 PATH 中，并支持 `TEST_BASH=/bin/bash` 验证 bash 3.2 兼容 |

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

**文件变更**：

| 文件 | 变更 |
|------|------|
| `scripts/create-pr.sh` | 新增 |
| `scripts/tests/create-pr.bats` | 新增：合规转发 / PDEF-034 复现 / 超长 / 缺少标题 / 多个标题 / 拒绝 4 类绕过参数 / 合并短参数 / `--title=` 与 `-t` 写法 / 含空格参数 / 取值参数中的 `-f` 不误判 / gh 退出码传递 / help |
| `.github/workflows/repo-meta-ci.yml` | bats 步骤增加 `create-pr.bats` |
| `CLAUDE.md` | PDEF-032 段落改为使用包装脚本；提交路径表中 `gh pr create` 一行同步更新；增加「不使用网页按钮」的规则 |
| `docs/dev-process-checklist.md` | Stage 5 中英文各两行改为使用包装脚本 |
| `defect-register.md` | 登记 PDEF-034；模式追踪 5 → 6；变更记录 |
| `postmortems/RCA-2026-12-07-PDEF-034-web-pr-title.md` | 新增 RCA |

## 4. 任务

| # | 任务 | 提交 |
|:--:|------|------|
| 0 | 本计划文档 | `docs(repo): plan create-pr wrapper (#1020)` |
| 1 | 先写 bats 测试（失败），再写脚本让测试通过 | `feat(repo): add create-pr wrapper with title precheck (#1020)` |
| 2 | 接入 repo-meta-ci | `ci(repo): run create-pr bats in repo-meta-ci (#1020)` |
| 3 | 规则与 PDEF-034 文档（CLAUDE.md / checklist / register / RCA） | `docs(repo): record PDEF-034 and create-pr rule (#1020)` |

## 5. 风险

| ID | 风险 | 概率 | 影响 | 缓解 |
|----|------|:--:|:--:|------|
| RSK-1020-1 | 仍有人使用网页按钮或直接调用 `gh pr create`（规则没有被执行） | 中 | 低 | CI Commit Guard 兜底；CLAUDE.md 写明发生后的处理方式；模式追踪继续计数 |
| RSK-1020-2 | gh 将来新增其他标题来源参数，包装脚本未拒绝 | 低 | 低 | 只有显式给出的标题才会被转发；新参数仍需与 `--title` 同时出现，且 gh 以显式标题为准。在 RCA 中记录：升级 gh 后复查 `--help` |
| RSK-1020-3 | 参数值以 `-` 开头且恰好是取值参数时被误判（如 `--body -t`） | 低 | 低 | 取值参数会跳过下一个参数；bats 覆盖该场景 |
| RSK-1020-4 | macOS bash 3.2 不兼容 | 中 | 中 | `TEST_BASH=/bin/bash` 跑完整 bats |
| RSK-1020-5 | 端到端验证会真的创建 PR | 中 | 低 | Stage 4 用 `--dry-run` 验证转发；真实创建只在 Stage 5 用本 PR 进行一次自举验证 |

## 6. 验证（Stage 3+4）

| 层 | 内容 |
|----|------|
| 单元 | `bats scripts/tests/create-pr.bats`（新增）+ 现有两个 bats（回归）；`TEST_BASH=/bin/bash` |
| 变异检查 | 人工变异：不检查标题 / 不拒绝 `--fill` / 不拒绝 `--web` / 取值参数不跳过下一个 / 不传递 gh 退出码 / 允许多个标题。bats 必须全部检出 |
| 端到端 | 真实 gh：`bash scripts/create-pr.sh --dry-run --title ... --body ...` 能转发；PDEF-034 中的标题被拒绝 |
| 静态 | `bash -n`、shellcheck、actionlint、workflow 与文档同步检查、Markdown 链接检查 |
| CI | PR 中 repo-meta-ci 绿灯；用临时分支植入变异，确认 CI 报红 |
