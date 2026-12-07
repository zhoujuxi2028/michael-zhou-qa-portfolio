# #1009 实施计划：每周定时运行真实 LLM 集成测试

> 需求：[requirements.md](requirements.md)（LAT-15~23）｜风险：[risks.md](risks.md)（RSK-LAT-009~014）｜架构：[ARCHITECTURE.md](../architecture/ARCHITECTURE.md)｜测试：[test-plan.md](../qa/test-plan.md)
> 分支：`feature/llm-agent-scheduled-integration`｜worktree：`~/.config/superpowers/worktrees/michael-zhou-qa-portfolio/llm-agent-sched`

## 已确认的决策（2026-12-06，用户确认 7 条建议）

| # | 决策 |
|:--:|------|
| 1 | 方案 (a)：定时 workflow + secret |
| 2 | 范围：只覆盖 llm-agent 的 2 条用例；ai-testing-platform 的 25 条另开 Issue |
| 3 | 频率：每周一 05:00 UTC，外加手动触发 |
| 4 | Environment secret，只允许 main 使用 |
| 5 | 成本：job 超时 10 分钟；`Agent` 默认 `max_steps=8`；每次约 4~6 次调用 |
| 6 | 缺 key 时失败，不跳过 |
| 7 | 失败自动开 Issue，复用 #861 模式 |

## 文件清单

| 文件 | 变更 | 需求 |
|------|------|------|
| `ai-lab/llm-agent-tutorial/scripts/require-llm-env.sh` | 新增：预检 key / base_url / model 均非空 | LAT-18/22 |
| `ai-lab/llm-agent-tutorial/tests/test_require_llm_env.py` | 新增：离线测试 7 个（TC-LAT-04~07，见下） | LAT-18/22 |
| `.github/workflows/llm-agent-integration.yml` | 新增 | LAT-15~17/19~21 |
| 根 `CLAUDE.md`、根 `README.md` | workflow 表各加 1 行（共 28 个，**两处都须在 Task 2 的同一次提交中加**：`check-workflow-doc-sync.sh` 两个文件都检查，pre-push 会运行）；llm-agent 用例数 35 → 42 | LAT-23 |
| 项目 `README.md` / `CLAUDE.md` | 定时集成说明；用例数 | LAT-23 |
| `docs/qa/test-plan.md` | 新增用例 ID 与 Stage 4 结果 | LAT-23 |
| Wiki `CI-CD-Pipeline.md` | 概览表与定时表各加 1 行（Stage 5） | LAT-23 |

## 预检脚本（草案）

```bash
#!/usr/bin/env bash
# 定时集成预检（#1009 / LAT-18）：key / base_url / model 必须非空，否则失败（不 skip）。
# 空字符串的 vars.* 会让 load_config() 得到 ''（RSK-LAT-011）。只输出变量名和非机密值，不输出 key。
set -u
missing=""
for v in OPENAI_API_KEY OPENAI_BASE_URL OPENAI_MODEL; do
  [ -n "${!v:-}" ] || missing="${missing} ${v}"
done
if [ -n "$missing" ]; then
  echo "::error::缺少配置：${missing# }（environment llm-integration 的 secret / variables）"
  exit 1
fi
echo "base_url=${OPENAI_BASE_URL} model=${OPENAI_MODEL}"
```

## 离线测试（TDD，先写）

| ID | 函数 | 断言 |
|----|------|------|
| TC-LAT-04 | `test_precheck_passes_when_all_set` | 退出码 0；输出含 base_url 和 model；**不含 key 值** |
| TC-LAT-05~07 | `test_precheck_fails_when_missing[OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL]` | 变量为空或未设置时退出码 1；输出含缺失的变量名；不含 key 值 |

用 `subprocess.run(["bash", script], env=...)` 调用，只依赖标准库，在 PR CI 中自动运行。env 基于 `os.environ.copy()`，**先删除**这三个变量（开发者可能已 source 过 `ai-lab/.env`），再按用例设置；key 用假值 `sk-test-SENTINEL`，并断言它不出现在 **stdout 和 stderr** 中。离线用例数 35 → 42（实施时每个变量都测「未设置」和「空字符串」两种情况：TC-LAT-05~07 共 6 个参数组合 + TC-LAT-04 = 7 个）。

## Workflow（草案）

> 命名：没有用 `<Project> CI`，而是沿用定时 workflow 的先例（`CICD Demo / Docker Nightly`、`Performance / Nightly`）；job 名为 `LLM Agent Tutorial / Real LLM Integration`。

```yaml
name: LLM Agent Tutorial / Weekly Integration

# 真实 LLM 集成测试（#1009）：仅定时 + 手动触发；key 在 environment llm-integration（只允许 main）。
# PR CI（llm-agent-tutorial-ci.yml）仍不使用 secrets（LAT-08）。

on:
  schedule:
    - cron: '0 5 * * 1' # 每周一 05:00 UTC
  workflow_dispatch:
    inputs:
      model:
        description: 'Override OPENAI_MODEL (empty = environment variable)'
        required: false
        default: ''
      notify_test:
        description: 'Dry-run failure-issue automation with a simulated result (skips tests, no API call)'
        type: choice
        options: [none, failure, success]
        default: none

concurrency:
  group: llm-agent-integration
  cancel-in-progress: false

permissions:
  contents: read

jobs:
  integration-tests:
    name: LLM Agent Tutorial / Real LLM Integration
    if: ${{ !inputs.notify_test || inputs.notify_test == 'none' }}
    runs-on: ubuntu-latest
    timeout-minutes: 10
    environment: llm-integration
    defaults:
      run:
        working-directory: ai-lab/llm-agent-tutorial
    steps:
      - uses: actions/checkout@v7
      - uses: ./.github/actions/setup-python-project
        with:
          working-directory: ai-lab/llm-agent-tutorial
          requirements-file: requirements-dev.txt
          cache-dependency-path: ai-lab/llm-agent-tutorial/requirements-dev.txt
      # secret 只注入以下两个 step（LAT-17）
      - name: Require LLM config (fail, not skip)
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          OPENAI_BASE_URL: ${{ vars.OPENAI_BASE_URL }}
          OPENAI_MODEL: ${{ inputs.model || vars.OPENAI_MODEL }}
        run: bash scripts/require-llm-env.sh
      - name: Real LLM integration tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          OPENAI_BASE_URL: ${{ vars.OPENAI_BASE_URL }}
          OPENAI_MODEL: ${{ inputs.model || vars.OPENAI_MODEL }}
        # skip 也会让 pytest 退出 0：必须看到 2 passed 才算成功（LAT-19）
        run: |
          python -m pytest -m integration -v -rs | tee pytest.log
          grep -Eq '^=+ 2 passed' pytest.log || { echo '::error::预期 2 passed（有用例被 skip 或未收集）'; exit 1; }

  notify:
    name: Notify / Weekly Integration Failure Issue
    needs: integration-tests
    if: ${{ always() && (github.event_name == 'schedule' || (inputs.notify_test && inputs.notify_test != 'none')) }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      issues: write
    steps:
      - name: Create, update or close failure issue
        uses: actions/github-script@v9
        env:
          TEST_RESULT: ${{ inputs.notify_test }}
          JOB_RESULT: ${{ needs.integration-tests.result }}
        with:
          script: |
            # 照搬 docker-tests.yml notify（#861），仅以下差异：
            #   title  = `${testMode ? '[notify-test] ' : ''}🔴 LLM Agent Tutorial / Weekly Integration scheduled failure`
            #   labels = ['bug/ci', 'proj:llm-agent']（查重仍按 label bug/ci + 标题完全一致）
            #   body   = 首次失败的 run 链接 + 排查提示（模型名 / 余额 / key 是否过期 / runner 网络）
```

**行为说明**：
- `schedule` 事件没有 `inputs`，因此 `inputs.model` 为空时取 `vars.OPENAI_MODEL`，且 `!inputs.notify_test` 为真，integration-tests 照常运行。
- 手动触发且不是 notify_test 模式（即 `notify_test=none`）时，测试照常运行，但 notify 不执行。与 #861 一致：只由定时运行开、关 Issue。

## 任务

| Task | 内容 | 提交 |
|------|------|------|
| 0 | 环境准备（**需用户确认 / 操作**）：① 创建 environment `llm-integration`，部署分支策略为自定义 `main` + 临时的探针分支（RSK-LAT-013）② 设置变量 `OPENAI_BASE_URL=https://api.deepseek.com`、`OPENAI_MODEL=deepseek-flash` ③ **用户本人**执行 `gh secret set OPENAI_API_KEY --env llm-integration`（交互输入，不经过对话）④ 用 `gh api .../environments/llm-integration` 核对配置（只看名称，不读值） | —（仓库设置，不改文件） |
| 1 | TDD：先写 `test_require_llm_env.py`（RED，脚本不存在），再写脚本（GREEN）；在项目 venv 中跑 ruff 与全量离线测试 | `feat(llm-agent): add LLM config precheck script (#1009)` |
| 2 | 新增 workflow，并在同一次提交中给根 CLAUDE.md **和根 README.md** 的 workflow 表各加一行（pre-push 会检查文档同步）；actionlint（CI 同参数）、`check-workflow-doc-sync.sh` | `ci(llm-agent): add weekly real-LLM integration workflow (#1009)` |
| 3 | 文档：项目 README / CLAUDE.md、根 README / CLAUDE.md 用例数、test-plan 用例 ID | `docs(llm-agent): document weekly integration workflow (#1009)` |

## Stage 4 验证

**限制（RSK-LAT-014）**：GitHub 只允许手动触发**已存在于默认分支**的 workflow，所以合并前无法在 feature 分支上手动触发。Task 2 推送后会先实际试一次，确认这一点。

**合并前（探针分支 `feature/llm-agent-integration-probe`，基于 feature 分支）**：探针提交只把 `on:` 改成 `push: branches: [<探针分支>]`，按场景临时改表达式，其余与正式文件相同。push 事件中 `inputs.*` 全为空，所以依赖 `inputs` 的场景（V2 的模型、V4 的 `TEST_RESULT`）都要在探针中写成字面量。验证完删除探针分支，正式文件不含这些改动。

| ID | 场景 | 探针改动 | 预期 |
|----|------|---------|------|
| V1 | 真实运行 | 只加 push 触发 | 预检输出 base_url 和 model；2 passed |
| V2 | 报红：模型不存在 | `OPENAI_MODEL` 改为字面量 `no-such-model` | 红灯；失败信息含模型名 |
| V3 | 预检脚本 | —（本地 TC-LAT-04~07 + 手动执行脚本） | 任一项为空 → 退出 1 并指明缺哪一项；不输出 key |
| V4 | 通知路径 | notify 的 `if` 改为 `always()`，`TEST_RESULT` 依次设为 `failure` / `success` | 创建 `[notify-test]` Issue，然后关闭它 |
| V5 | environment 保护 | 把探针分支从部署分支策略中移除后再推送一次 | integration-tests 被拒绝（分支不允许使用该 environment），拿不到 secret |
| V6 | key 不泄露 | — | 在 V1、V2 的完整日志中搜索 key 的前 8 个字符，结果为 0（只在本地比对，不输出 key） |
| V7 | 离线回归 | — | 项目 venv 与 Docker `python:3.11-slim`：42 passed；覆盖率 ≥ 80%；PR CI 绿灯 |

**合并后（Stage 5）**：

| ID | 场景 | 预期 |
|----|------|------|
| V8 | 在 main 上手动触发正式 workflow | 2 passed；environment 部署分支策略只剩 `main` |
| V9 | 新建临时分支后执行 `gh workflow run llm-agent-integration.yml --ref <该分支>`（这条路径会使用该分支自己的 YAML，environment 是唯一的防线） | integration-tests 被 environment 拒绝；随后删除该分支 |

## Stage 5

PR 标题预检（`check-commit-guard.sh --title`）→ PR → CI 绿灯 → 合并 → V8 / V9 → Wiki CI-CD 页（概览表与定时表各加 1 行，共 28 个 workflow）→ 关闭 RSK-LAT-002/003/009~014 → 在 Issue 中写完成总结。

## Commit 标题长度预检（≤ 72）

| 标题 | 长度 |
|------|:--:|
| `feat(llm-agent): add LLM config precheck script (#1009)` | 55 |
| `ci(llm-agent): add weekly real-LLM integration workflow (#1009)` | 63 |
| `docs(llm-agent): document weekly integration workflow (#1009)` | 61 |
| `docs(llm-agent): design weekly real-LLM integration (#1009)` | 59 |

## 需求追溯

| 需求 | 实现 | 验证 |
|------|------|------|
| LAT-15 | workflow `on:` | yml 检查；V1 |
| LAT-16 | environment + 分支策略 | V5（push 路径）；V9（手动触发路径） |
| LAT-17 | 权限 + step 级 env | yml 检查 |
| LAT-18 | `require-llm-env.sh` | TC-LAT-04~07；V3 |
| LAT-19 | pytest step + 超时 | V1 |
| LAT-20 | notify job | V4 |
| LAT-21 | `model` 输入 | V2（探针中用字面量模拟）；V8 |
| LAT-22 | 预检只输出非机密值 | TC-LAT-04~07；V6 |
| LAT-23 | 文档 | 链接检查与文档同步检查；Stage 5 |

## 执行偏差（2026-12-07）

| 偏差 | 影响 | 处理 |
|------|------|------|
| PR #1019 在网页上创建，标题默认为分支名，Commit Guard 报红（第 6 次同类问题） | 无（修改标题后变绿） | 先预检再改标题；预防措施另开 #1020（PDEF-034：包装脚本 + 规则） |
| PR #1019 在 Stage 4 开始前就已合并（23:32，Stage 3 的内容） | main 上的代码在 V1~V7 之前未经真实运行验证 | 合并后的代码与验证时完全相同（`2ba333d4` = `bdfebc8c` 中的对应文件），V1~V9 全部通过；Stage 4 结果改由收尾 PR 合入 |
| 写入 Stage 4 结果的脚本截断了 test-plan 的「四、环境差异」一节（仅在 feature 分支上） | 收尾 PR 拣选这个提交时被 diff 发现 | 从 main 恢复该节；收尾 PR 中只新增内容 |
| `!` 前缀执行 `gh secret set` 时没有交互输入，secret 被写成空值 | V1 首次运行失败 | 预检按设计拦截（LAT-18 的实际证据）；由用户通过管道重新写入后 V1 通过 |

## Plan Review 记录

| 轮次 | 问题 | 处理 |
|------|------|------|
| 0（自查） | 空字符串的 `vars.*` 会覆盖默认值 | PoC 实测确认 → LAT-18 预检；RSK-LAT-011 |
| 0（自查） | 手动触发要求 workflow 已在默认分支，合并前无法在 feature 分支上手动触发 | 改用探针分支 + push 触发（V1~V5），合并后补做 V8；RSK-LAT-014 |
| 1（2026-12-06 独立 reviewer，APPROVE WITH FIXES） | 🔴 `check-workflow-doc-sync.sh` 同时检查根 README 与 CLAUDE.md，Task 2 只改了 CLAUDE.md，pre-push 会失败 | 已核实脚本第 49/54 行；Task 2 同时加 README 行 |
| 1 | 🟡 skip 也会让 pytest 退出 0，「2 passed」没有强制检查 | pytest step 用 `tee` + `grep '^=+ 2 passed'` |
| 1 | 🟡 RSK-LAT-013 写的是 feature 分支，计划中是探针分支 | risks.md 改为探针分支 |
| 1 | 🟡 LAT-16 的手动触发路径（`--ref` 其他分支）未验证 | 新增 V9（合并后） |
| 1 | 🟡 push 事件中 `inputs.*` 为空，探针须用字面量 | Stage 4 说明中写明 |
| 1 | 🟢 离线测试要隔离开发者本地的环境变量；检查 stdout 和 stderr | TC-LAT-04~07 说明中补充 |
| 1 | 🟢 `read_file` 无路径限制，模型可能读取 `/proc/self/environ` | RSK-LAT-009 中记录为可接受的残留风险（GitHub 日志会自动打码） |
| 1 | 🟢 只含空白字符的值也能通过预检 | 不采纳：值由仓库所有者在 GitHub 设置中填写，现实的失败情况是空值，已覆盖 |
| 1 | 🟢 ARCHITECTURE 中离线用例数仍为 32 | 改为 39，并列出新测试文件 |
| 1 | 🟢 workflow 命名不是 `<Project> CI` | 沿用定时 workflow 的先例，已在计划中注明 |
| 1 | 🟢 concurrency 设置 | 无需修改 |
