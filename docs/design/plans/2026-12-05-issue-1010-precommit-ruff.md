# #1010 实施计划：pre-commit 按项目使用各自固定版本的 ruff

> 阶段：1+2 合并（需求 + 设计），经用户同意。Issue：[#1010](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1010)。缺陷登记：PDEF-033（P3）。

## 1. 需求确认

**问题**：lint-staged 的 `*.py` 钩子在仓库根目录调用根 venv 的 ruff 0.15.6，而项目 CI 使用固定版本 0.17.6，导致本地提交能通过、CI 报红。已在 #974 复现：llm-agent-tutorial 的 `I001`。

**现状实测**（2026-12-05，对全部已跟踪 `*.py` 运行 `ruff check`）：

| 场景 | 报错数 | 说明 |
|------|:--:|------|
| 0.15.6 @ 根目录（当前钩子） | 1 | 默认规则不含 `I001` → 漏检 |
| 0.17.6 @ 根目录（Issue 方案 A） | 39 | 其中 14 条是误报：在根目录运行时无法识别项目的第一方模块，例如 llm-agent-tutorial 中本来干净的 2 个文件也被报错。剩下 25 条在项目目录下运行时仍然存在：其中 24 条是 0.17 新增的默认规则（EXE / DTZ / BLE / SIM / FURB / PLW / RUF100）命中，1 条是 k8s 项目原有的问题 |
| 0.17.6 @ 项目目录 | 与 CI 一致 | llm-agent-tutorial 0 条 |

**结论**：「升级根 ruff」会引入误报，并阻塞那些 CI 不跑 `ruff check` 的项目。采用用户确认的方案：**有项目自己的 venv ruff 时，在项目目录里用它检查；否则保持现状。**

**需求**：

| ID | 需求 |
|----|------|
| PRC-01 | 暂存的 `.py` 文件所属项目若有 `venv/bin/ruff` 或 `.venv/bin/ruff`，就切到该项目目录、用这个 ruff 检查，结果与 CI 一致 |
| PRC-02 | 项目没有自己的 ruff 时，行为与现状完全相同：在根目录运行，按 根 venv → PATH → `python3 -m ruff` 的顺序选 ruff |
| PRC-03 | 一次提交涉及多个项目时，按项目分组逐组检查；所有分组都跑完，任一组失败则退出码为 1 |
| PRC-04 | 每组都执行 `ruff check` 和 `ruff format --check`（与现状一致） |
| PRC-05 | 每组输出所用 ruff 的版本和目录；若项目 `requirements*.txt` 中固定了 `ruff==X`，而 venv 中的版本不是 X，输出警告（不阻断） |
| PRC-06 | 逻辑抽到独立脚本 `scripts/lint-staged-ruff.sh`，用 bats 测试，并在 repo-meta-ci 中运行 |
| PRC-07 | 文件路径可以是绝对路径或相对路径，路径中含空格也能正确处理 |

**不在范围**：升级根 venv；修复 0.17 新增规则的 24 条命中；给其他项目的 CI 增加 `ruff check`；pre-push 钩子。

**验收标准**：

- [ ] 在 llm-agent-tutorial 暂存含 `I001` 的文件后 `git commit` 被拦截（修复前能通过）
- [ ] 暂存 llm-agent-tutorial 中干净的文件可以提交（在根目录用 0.17 运行会误报，这里不能误报）
- [ ] 暂存没有项目 venv 的项目（如 static-analysis-coverage-lab）中的文件时，行为不变
- [ ] bats 全部通过；repo-meta-ci 绿灯

## 2. 架构审查

| 问题 | 结论 |
|------|------|
| 是否已有类似实现 | 现在是 `package.json` 中 `lint-staged."*.py"` 的一行内联 bash，没有测试。`scripts/tests/check-commit-guard.bats` 已有 bats 测试，并由 repo-meta-ci 运行，作为参考 |
| 新增文件的职责 | `scripts/lint-staged-ruff.sh`：把文件按项目分组并选择用哪个 ruff。`scripts/tests/lint-staged-ruff.bats`：测试分组与选择逻辑 |
| 复制还是链接 | `package.json` 只保留一条对脚本的调用，逻辑不重复 |

## 3. 设计

```
lint-staged → bash scripts/lint-staged-ruff.sh <files...>
  对每个文件：从所在目录向上查找（不含仓库根）首个包含 venv/bin/ruff 或 .venv/bin/ruff 的目录
    找到   → 归入该项目分组（ruff = 项目 venv 中的 ruff，cwd = 项目目录，路径改为相对项目目录）
    找不到 → 归入 fallback 分组（沿用现有的 ruff 选择顺序，cwd = 仓库根）
  逐组执行：打印 "ruff <版本> @ <目录>"；检查固定版本是否一致（PRC-05）；运行 check && format --check
  任一组失败 → exit 1
```

| 决策 | 理由 |
|------|------|
| 用「存在 venv ruff」判定项目，而不是 pyproject / requirements 标记文件 | 判定条件就是「有没有可用的固定版本 ruff」，不需要猜测项目边界 |
| 不在 venv 中自动安装 ruff | 钩子不应修改环境；版本不一致只警告 |
| fallback 分组保持原样 | 避免让 CI 不跑 `ruff check` 的项目新增阻断（不在范围） |
| bats 用桩 ruff（记录 cwd 与参数） | 测试结果确定、无需安装 ruff；真实 ruff 的效果在 Stage 4 端到端验证 |

**文件变更**：

| 文件 | 变更 |
|------|------|
| `scripts/lint-staged-ruff.sh` | 新增 |
| `scripts/tests/lint-staged-ruff.bats` | 新增：路由 / 回退 / 多组 / 失败传播 / 版本警告 / 含空格路径 / 绝对路径 |
| `package.json` | `*.py` 改为调用脚本 |
| `.husky/pre-commit` | 注释同步 |
| `.github/workflows/repo-meta-ci.yml` | bats 步骤增加新测试文件 |
| `docs/process/git-hooks.md`、`AGENTS.md`、`defect-register.md` | 钩子说明（实施时确认钩子文档在这两处，CLAUDE.md 无相关段落）；登记 PDEF-033 |

## 4. 任务

| # | 任务 | 提交 |
|:--:|------|------|
| 0 | 本计划文档 | `docs(repo): plan per-project ruff in pre-commit (#1010)` |
| 1 | 先写 bats 测试（失败），再写脚本让测试通过 | `fix(repo): run ruff per project in pre-commit (#1010)` |
| 2 | 接入 package.json / husky 注释 / repo-meta-ci | `ci(repo): wire per-project ruff hook and bats (#1010)` |
| 3 | 文档：git-hooks.md / AGENTS.md、登记 PDEF-033 | `docs(repo): record PDEF-033 hook ruff drift (#1010)` |

## 5. 风险

| ID | 风险 | 概率 | 影响 | 缓解 | 状态（Stage 4） |
|----|------|:--:|:--:|------|------|
| RSK-1010-1 | 项目没有建 venv 时回退到 0.15.6，版本漂移仍然存在 | 中 | 低 | CI 兜底；在文档中说明「建好项目 venv 后才会和 CI 对齐」 | 🟡 残留，可接受：已写入 git-hooks.md；E3 验证回退行为与现状一致 |
| RSK-1010-2 | 项目 venv 过旧，ruff 版本与固定版本不一致 | 中 | 低 | PRC-05 警告，并提示重新 `pip install -r` | 🟢 已缓解：PRC-05 bats 2 条 |
| RSK-1010-3 | lint-staged 传入的路径格式（绝对 / 相对）变化 | 低 | 中 | 脚本兼容两种格式，bats 覆盖 | 🟢 已关闭：bats 覆盖绝对 / 相对 / 含空格路径；真实 lint-staged 17 端到端通过 |
| RSK-1010-4 | 子目录里另有 venv，被误认为项目根 | 低 | 低 | 取最近祖先目录符合预期；bats 覆盖嵌套场景 | 🟢 已关闭：bats 嵌套用例 + 变异检出 |
| RSK-1010-5 | worktree 中没有 node_modules，钩子不执行，难以本地验证 | 高 | 低 | Stage 4 在 worktree 中 `npm ci`，并实际执行 `git commit` 做端到端验证 | 🟢 已关闭：worktree `npm ci` 后完成 E1~E4 真实提交 |

## 6. 验证（Stage 3+4）

| 层 | 内容 |
|----|------|
| 单元 | `bats scripts/tests/lint-staged-ruff.bats`（新）+ `check-commit-guard.bats`（回归） |
| 端到端 | 用真实的 `git commit` 走一遍上面 3 条验收场景，结束后丢弃这些提交 |
| 静态 | `bash -n`、shellcheck、actionlint、workflow 与文档同步检查、Markdown 链接检查 |
| CI | PR 中 repo-meta-ci 绿灯 |

## 7. Stage 3+4 结果（2026-12-05）

| 项 | 结果 |
|----|------|
| TDD | 13 条 bats 先全部失败（RED），实现后 13/13 通过（GREEN） |
| 单元 | bats 21/21（新 13 + check-commit-guard 8）；`TEST_BASH=/bin/bash`（macOS bash 3.2）13/13 |
| 变异检查 | 7 个人工变异（不切目录 / 不识别 .venv / 失败不传播 / 不跑 format / 取最远祖先 / 不警告 / 回退跳过根 venv）全部被 bats 检出 |
| 端到端（真实 `git commit`，worktree `npm ci`） | E1 llm-agent 含 I001 → 拦截（旧钩子 0.15.6 对同一文件放行）；E2 llm-agent 干净改动 → 通过（0.17.6 在根目录对同一文件误报）；E3 static lab 无项目 venv → 回退 0.15.6 通过；E4 混合 → 拦截，两组都执行 |
| 静态 | shellcheck、`bash -n`、actionlint（CI 同参数，27 个 workflow）、workflow-doc 同步（变更 + 全量 27）、Markdown 链接、package.json 解析、Commit Guard 全部通过 |
| CI 绿灯 | repo-meta-ci（`workflow_dispatch`，run 47526374911）：bats 21/21，success |
| CI 报红验证 | 临时分支植入变异「不切到项目目录」，run 47526515759：`Hook scripts self-test (bats)` 失败 5 条（与本地变异结果一致）；分支已删除 |
| 覆盖率 | 不适用（bash 脚本无覆盖率工具），以变异检查代替 |

**失败原因分类**：

| 失败 | 分类 | 处理 |
|------|------|------|
| bash 3.2 把紧跟 `$var` 的全角字符当作变量名的一部分，触发 `unbound variable` | 代码缺陷（兼容性） | 统一改为 `${var}`；增加 `TEST_BASH=/bin/bash` 回归 |
| E2E 首轮先 `checkout` 后 `reset`，把暂存区中的坏版本恢复到工作区，导致后续场景串扰 | 测试脚手架问题 | 改为先 `reset` 再 `checkout`，每个场景之后检查状态干净；重跑 E1~E4 |
| shellcheck SC2314：bats 中 `!` 不会使测试失败（可能假绿） | 测试缺陷 | 改为 `run` + 判断 `$status` |

无 flaky 用例：本地 bats 多次运行（bash 5.3 与 3.2）结果一致；CI 1 次绿灯 + 1 次按预期报红。

