# llm-agent-tutorial 测试依赖 + CI + 真实 LLM 集成测试 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 `llm-agent-tutorial` 补齐开发依赖、离线 CI、可选真实 LLM 集成测试，并文档化共享 `ai-lab/.env`（Issue #974，LAT-01~14）。

**Architecture:** `mini_agent.py` 不改动。离线单测保持在 `tests/test_mini_agent.py`；真实 LLM 用例放独立文件 `tests/test_integration_real_llm.py`，`integration` marker + 无 key 自动 skip。`pytest.ini` 默认排除 integration，CI 只跑离线用例且不使用 secrets。

**Tech Stack:** Python 3.11（`.python-version`）、pytest 9.2.0、ruff 0.17.6（与仓库其他项目同版本，2026-12-05 PyPI 最新）、GitHub Actions（`actions/checkout@v7` + 仓库复合 action `./.github/actions/setup-python-project`）

**Worktree:** `~/.config/superpowers/worktrees/michael-zhou-qa-portfolio/llm-agent-ci`（分支 `feature/llm-agent-ci`）。

**工作目录约定：** 先执行 `export W=~/.config/superpowers/worktrees/michael-zhou-qa-portfolio/llm-agent-ci P=ai-lab/llm-agent-tutorial`。`python`/`ruff`/`pytest` 命令在 `$W/$P` 下执行（已 `source venv/bin/activate`）；`git` 命令统一用 `git -C $W ...`，路径相对 worktree 根；`scripts/*.sh` 在 `$W` 下执行。ruff 必须在 `$W/$P` 下运行（否则 `mini_agent` 不被识别为 first-party，I001 漏检）。

---

## 文件清单

| 文件 | 操作 | 职责 | 需求 |
|------|------|------|------|
| `$P/.python-version` | Create | CI / 本地 Python 版本（3.11） | LAT-07 |
| `$P/requirements-dev.txt` | Create | pytest + ruff，精确版本 | LAT-01 |
| `$P/pytest.ini` | Modify | 注册 `integration`、`--strict-markers`、默认排除 | LAT-03 |
| `$P/tests/test_mini_agent.py` | Modify（追加 1 用例） | 环境有 key 时离线不联网 | LAT-06 |
| `$P/tests/test_integration_real_llm.py` | Create | 真实 LLM：calculator、read_file 链路 | LAT-04/05 |
| `.github/workflows/llm-agent-tutorial-ci.yml` | Create | code-quality → unit-tests | LAT-07/08/13 |
| `$P/docs/architecture/ARCHITECTURE.md` | Create（**Stage 2 已完成**） | 组件、数据流、测试边界、设计决策 | LAT-14 |
| `$P/CLAUDE.md`、`$P/README.md` | Modify | 依赖安装、共享 `.env`、集成测试命令 | LAT-09 |
| `$P/docs/qa/test-plan.md` | Modify（**Stage 2 已完成**） | 测试类型、新增用例、数量、环境差异 | LAT-12 |
| `ai-lab/ai-testing-platform/.env.example`、`scripts/integration-test.sh` | Modify | 共享 `.env` 位置说明 | LAT-10 |
| `CLAUDE.md`、`README.md`（根） | Modify | 工作流表 + 项目表数量 | LAT-11 |

**用例数量（完成后）：** 离线 32（31 + LAT-06），集成 2，合计 34。

---

### Task 0: 环境准备

- [ ] **Step 1: 确认 venv 被忽略**

Run: `git check-ignore -v ai-lab/llm-agent-tutorial/venv/x`
Expected: 命中根 `.gitignore` 中 venv 规则；若无输出，停止并上报。

- [ ] **Step 2: 本地 venv（用 3.11 与 CI 对齐，若无则用本机 python3）**

```bash
cd ai-lab/llm-agent-tutorial
(command -v python3.11 >/dev/null && python3.11 -m venv venv) || python3 -m venv venv
```

---

### Task 1: 开发依赖 + Python 版本（LAT-01/02/07）

**Files:** Create `$P/requirements-dev.txt`、`$P/.python-version`

- [ ] **Step 1: 写依赖文件**

`requirements-dev.txt`:
```
# 仅测试/开发用；mini_agent.py 运行时零第三方依赖
pytest==9.2.0
ruff==0.17.6
```

`.python-version`:
```
3.11
```

- [ ] **Step 2: 安装并跑离线测试**

```bash
source venv/bin/activate && pip install -q -r requirements-dev.txt
python -m pytest
ruff format --check mini_agent.py tests
ruff check .
```
Expected: `31 passed`；format 通过；`ruff check` **FAIL**：`I001 tests/test_mini_agent.py:3`（ruff 0.17 默认规则含 isort，`mini_agent` 为 first-party 须单独成块）。

- [ ] **Step 2b: 修复导入顺序**

```bash
ruff check --fix tests && ruff check . && python -m pytest
```
Expected: `All checks passed!`、`31 passed`。

- [ ] **Step 3: 确认运行时依赖未变（LAT-02）**

Run: `grep -nE '^(import|from) ' mini_agent.py`
Expected: 仅标准库（argparse/ast/json/os/time/urllib/dataclasses 等）。

- [ ] **Step 4: Commit**

```bash
git -C $W add $P/requirements-dev.txt $P/.python-version $P/tests/test_mini_agent.py
git -C $W commit -m "chore(llm-agent): add dev deps and fix import order (#974)"
```

---

### Task 2: 离线不联网回归用例（LAT-06）

**Files:** Modify `$P/tests/test_mini_agent.py`（文件末尾追加）

> 说明：这是**特征化测试**——现状已满足（`Config()` 默认 key 为空，env 只在 `load_config()` 读取），预期首次即 PASS。RED 验证方式：临时把 `Config.api_key` 默认值改成 `os.environ.get("OPENAI_API_KEY", "")`，确认用例 FAIL，再还原。

- [ ] **Step 1: 写用例**

> 追加到文件末尾时，与上一个函数之间保留 **2 个空行**（否则 `ruff format --check` 失败，第 2 轮评审实测）。

```python
# ---------- 离线保护（LAT-06） ----------


def test_env_key_does_not_trigger_real_api(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-fake-should-not-be-used")

    def _no_network(*_a, **_k):
        raise AssertionError("离线测试不得发起网络请求")

    monkeypatch.setattr(ma.urllib.request, "urlopen", _no_network)
    monkeypatch.setattr(ma, "CONFIG", ma.Config())
    assert ma.CONFIG.use_real_api is False
    assert "54" in ma.Agent(verbose=False).chat("帮我算一下 (3 + 5) * 7 - 2")
```

- [ ] **Step 2: 运行**

Run: `python -m pytest tests/test_mini_agent.py::test_env_key_does_not_trigger_real_api -v`
Expected: PASS

- [ ] **Step 3: RED 验证（临时改动，不提交）**

将 `mini_agent.py` 中 `api_key: str = ""` 改为 `api_key: str = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY", ""))`（需 `from dataclasses import field`），重跑 Step 2 → Expected: FAIL（`use_real_api is False` 断言失败）。然后 `git -C $W checkout -- $P/mini_agent.py`。

- [ ] **Step 4: 全量**

Run: `python -m pytest` → Expected: `32 passed`

Run（LAT-06 验收）: `OPENAI_API_KEY=sk-fake python -m pytest` → Expected: `32 passed`（无网络请求）

- [ ] **Step 5: Commit**

```bash
git -C $W add $P/tests/test_mini_agent.py
git -C $W commit -m "test(llm-agent): guard offline tests against env key (#974)"
```

---

### Task 3: integration marker + 真实 LLM 集成测试（LAT-03/04/05）

**Files:** Create `$P/tests/test_integration_real_llm.py`；Modify `$P/pytest.ini`

- [ ] **Step 1: 先给 pytest.ini 加 `--strict-markers`（不注册 marker）**

```ini
[pytest]
testpaths = tests
pythonpath = .
addopts = -q --strict-markers
```

- [ ] **Step 2: 写集成测试**

`tests/test_integration_real_llm.py`:
```python
"""真实 LLM 集成测试（LAT-04/05）。需 OPENAI_API_KEY，否则跳过。

运行：set -a; source ../.env; set +a; python -m pytest -m integration -v
"""

import argparse
import os
from pathlib import Path

import pytest

import mini_agent as ma

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("OPENAI_API_KEY"),
        reason="需要 OPENAI_API_KEY（set -a; source ai-lab/.env; set +a）",
    ),
]

PROJECT_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def agent(monkeypatch):
    monkeypatch.setattr(ma, "CONFIG", ma.Config())
    ma.load_config(
        argparse.Namespace(api_key=None, base_url=None, model=None, no_stream=True)
    )
    assert ma.CONFIG.use_real_api
    monkeypatch.chdir(PROJECT_DIR)
    return ma.Agent(verbose=False)


def _tool_results(agent):
    return [m["content"] for m in agent.ctx.messages if m["role"] == "tool"]


def _called_tools(agent):
    return [
        tc["function"]["name"]
        for m in agent.ctx.messages
        if m["role"] == "assistant"
        for tc in (m.get("tool_calls") or [])
    ]


def test_real_llm_uses_calculator(agent):
    answer = agent.chat("请使用 calculator 工具计算 (37 * 91) - 18，并给出结果。")
    assert "calculator" in _called_tools(agent), f"model={ma.CONFIG.model}"
    assert "3349" in answer.replace(",", "")


def test_real_llm_uses_read_file(agent):
    answer = agent.chat("请使用 read_file 工具读取 data.txt，并告诉我文件第一行内容。")
    assert "read_file" in _called_tools(agent), f"model={ma.CONFIG.model}"
    assert any("hello from data.txt" in r for r in _tool_results(agent))
    assert "hello from data.txt" in answer.lower()
```

- [ ] **Step 3: RED — 未注册 marker**

Run: `python -m pytest`
Expected: ERROR `'integration' not found in \`markers\` configuration option`

- [ ] **Step 4: 注册 marker + 默认排除**

```ini
[pytest]
testpaths = tests
pythonpath = .
addopts = -q --strict-markers -m "not integration"
markers =
    integration: 调用真实 LLM（需 OPENAI_API_KEY），默认排除
```

- [ ] **Step 5: GREEN — 默认离线**

Run: `env -u OPENAI_API_KEY python -m pytest`
Expected: `32 passed, 2 deselected`

- [ ] **Step 6: 无 key 时显式跑 integration → skip**

Run: `env -u OPENAI_API_KEY python -m pytest -m integration -rs`
Expected: `2 skipped`（命令行 `-m` 覆盖 addopts 中的 `-m`）

- [ ] **Step 7: 有 key 时真实调用（主仓库的 `.env`，worktree 中不存在）**

```bash
bash -c 'set -a; source /Users/michaelzhou/Documents/github/michael-zhou-qa-portfolio/ai-lab/.env; set +a; python -m pytest -m integration -v'
```
Expected: `2 passed`。不得在输出或提交中出现 key。

- [ ] **Step 8: lint**

Run: `ruff format --check mini_agent.py tests && ruff check .` → 通过（若 format 不通过，`ruff format tests` 后重跑测试）。

- [ ] **Step 9: Commit**

```bash
git -C $W add $P/pytest.ini $P/tests/test_integration_real_llm.py
git -C $W commit -m "test(llm-agent): add real-LLM integration tests (#974)"
```

---

### Task 4: CI 工作流（LAT-07/08）

**Files:** Create `.github/workflows/llm-agent-tutorial-ci.yml`

- [ ] **Step 1: 写 workflow**

```yaml
name: LLM Agent Tutorial CI

on:
  workflow_dispatch:
  push:
    branches: [main]
    paths:
      - 'ai-lab/llm-agent-tutorial/**'
      - '.github/workflows/llm-agent-tutorial-ci.yml'
      - '.github/actions/setup-python-project/**'
  pull_request:
    branches: [main]
    paths:
      - 'ai-lab/llm-agent-tutorial/**'
      - '.github/workflows/llm-agent-tutorial-ci.yml'
      - '.github/actions/setup-python-project/**'

concurrency:
  group: llm-agent-tutorial-ci-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

defaults:
  run:
    working-directory: ai-lab/llm-agent-tutorial

jobs:
  code-quality:
    name: LLM Agent Tutorial / Code Quality
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7
      - uses: ./.github/actions/setup-python-project
        with:
          working-directory: ai-lab/llm-agent-tutorial
          requirements-file: requirements-dev.txt
          cache-dependency-path: ai-lab/llm-agent-tutorial/requirements-dev.txt
      - run: ruff format --check mini_agent.py tests
      - run: ruff check .

  unit-tests:
    name: LLM Agent Tutorial / Unit Tests
    runs-on: ubuntu-latest
    timeout-minutes: 5
    needs: code-quality
    steps:
      - uses: actions/checkout@v7
      - uses: ./.github/actions/setup-python-project
        with:
          working-directory: ai-lab/llm-agent-tutorial
          requirements-file: requirements-dev.txt
          cache-dependency-path: ai-lab/llm-agent-tutorial/requirements-dev.txt
      - name: Offline tests (integration deselected, no secrets)
        run: python -m pytest -v
```

- [ ] **Step 2: 本地校验**

```bash
grep -nE 'secrets\.|continue-on-error|\|\| true' .github/workflows/llm-agent-tutorial-ci.yml   # Expected: 无输出
command -v actionlint && actionlint .github/workflows/llm-agent-tutorial-ci.yml               # Expected: 无报错
```

- [ ] **Step 3: Commit**

```bash
git -C $W add .github/workflows/llm-agent-tutorial-ci.yml
git -C $W commit -m "ci(llm-agent): add offline test workflow (#974)"
```

---

### Task 5: 项目文档（LAT-09/12）

**Files:** Modify `$P/CLAUDE.md`、`$P/README.md`

> test-plan.md 与 ARCHITECTURE.md 已在 Stage 2 产出（按 dev-process-checklist 属设计阶段交付物）；本 Task 只需在实现完成后**核对数量与实际运行一致**。

- [ ] **Step 1: `$P/CLAUDE.md` Quick Start 替换为**

```bash
# Mock mode（无需 API key）
python3 mini_agent.py

# Real API：加载共享 ai-lab/.env（OPENAI_MODEL=${LLM_MODEL} 依赖 shell 展开，仅支持 source）
set -a; source ../.env; set +a
python3 mini_agent.py

# Tests
python3 -m venv venv && source venv/bin/activate && pip install -r requirements-dev.txt
python -m pytest                    # 离线 32 个，默认排除 integration
python -m pytest -m integration     # 真实 LLM 2 个，需先 source ../.env，无 key 自动 skip
```
Files 表 `tests/test_mini_agent.py` 行「31 个离线单测」→「32 个离线单测」；追加 `requirements-dev.txt`、`tests/test_integration_real_llm.py`、`docs/project-management/`（requirements / risks / implementation-plan）。

- [ ] **Step 2: `$P/README.md`**

- Quick Start 后新增 `## Shared Config | 共享配置` 小节：`ai-lab/.env` 为 ai-lab 下 AI 项目共享配置（不入库），`ai-testing-platform/.env` 为指向它的软链接；变量表 `OPENAI_API_KEY` / `OPENAI_BASE_URL` / `OPENAI_MODEL`。
- 新增 `## Tests | 测试` 小节：离线 / 集成两条命令 + CI workflow 名。
- File Structure 补 `requirements-dev.txt`、`tests/`、`docs/`。
- 保留「零第三方依赖」表述，注明「运行时」。

- [ ] **Step 3: 核对 `$P/docs/qa/test-plan.md`（Stage 2 已写）**

数量（32 / 2）与 Task 2–3 实际运行一致；不一致则以实际为准修正。

- [ ] **Step 4: README / CLAUDE.md 链接 ARCHITECTURE.md（Stage 2 已写）**

README「File Structure」与 CLAUDE.md Files 表各加一行链接；核对文中用例数量。

- [ ] **Step 5: 校验 + Commit**

```bash
bash scripts/check-markdown-links.sh
git -C $W add $P/CLAUDE.md $P/README.md $P/docs/qa/test-plan.md
git -C $W commit -m "docs(llm-agent): document shared env and tests (#974)"
```

---

### Task 6: ai-testing-platform 共享 .env 说明（LAT-10）

**Files:** Modify `ai-lab/ai-testing-platform/.env.example:1-2`、`ai-lab/ai-testing-platform/scripts/integration-test.sh:22-25`

- [ ] **Step 1: `.env.example` 头部注释改为**

```
# AI Lab 共享环境变量（ai-lab/.env，不入库）
# 首次配置：cp .env.example ../.env && ln -s ../.env .env
# 加载：set -a; source .env; set +a
```
末尾追加：
```
# llm-agent-tutorial 读取 OPENAI_MODEL（仅 shell source 时展开）
OPENAI_MODEL=${LLM_MODEL}
```

- [ ] **Step 2: `integration-test.sh` 缺 key 提示（当前第 22–25 行）**

原文：
```bash
    echo "Create ai-testing-platform/.env with:"
    echo "  OPENAI_API_KEY=sk-xxx"
    echo "  OPENAI_BASE_URL=https://api.deepseek.com"
    echo "  LLM_MODEL=deepseek-chat"
```
改为（保留变量名，只改位置说明）：
```bash
    echo "Create the shared ai-lab/.env and link it (see .env.example):"
    echo "  cp .env.example ../.env && ln -s ../.env .env"
    echo "  then set OPENAI_API_KEY / OPENAI_BASE_URL / LLM_MODEL in ai-lab/.env"
```
（加载逻辑不变：`$PROJECT_DIR/.env` 软链接可直接 `source`。**不改动真实的 `ai-lab/.env`**，它已含 `OPENAI_MODEL` 行。）

- [ ] **Step 3: 验证脚本语法与 ai-testing-platform 不受影响**

```bash
bash -n ai-lab/ai-testing-platform/scripts/integration-test.sh
command -v shellcheck && shellcheck ai-lab/ai-testing-platform/scripts/integration-test.sh
```

- [ ] **Step 4: Commit**

```bash
git -C $W add ai-lab/ai-testing-platform/.env.example ai-lab/ai-testing-platform/scripts/integration-test.sh
git -C $W commit -m "docs(ai-lab): point ai-testing-platform to shared env (#974)"
```

---

### Task 7: 根文档同步（LAT-11）

**Files:** Modify 根 `CLAUDE.md`、`README.md`

- [ ] **Step 1: 根 `CLAUDE.md`**

- Projects 表 `llm-agent-tutorial` 行（按文本定位，不按行号）：`(31 tests)` → `(32 offline + 2 integration)`
- GitHub Actions 表在 `av-testing-ci.yml` 行后插入：
  `| \`llm-agent-tutorial-ci.yml\` | llm-agent-tutorial | LLM Agent Tutorial CI: ruff → offline unit tests (32), integration deselected, no secrets |`

- [ ] **Step 2: 根 `README.md`**

- 项目表 `llm-agent-tutorial` 行（当前第 84 行，按文本定位）：`zero-dependency; 31 tests` → `zero runtime dependency; 32 offline + 2 integration tests`
- 工作流表 `av-testing-ci.yml` 行后插入：
  `| \`llm-agent-tutorial-ci.yml\` | llm-agent-tutorial | Push/PR | LLM Agent Tutorial CI: ruff → offline unit tests (32), no secrets |`

- [ ] **Step 3: 校验**

```bash
git -C $W diff --name-only origin/main...HEAD > /tmp/changed-files.txt
bash scripts/check-workflow-doc-sync.sh /tmp/changed-files.txt && rm /tmp/changed-files.txt
bash scripts/check-markdown-links.sh
```
Expected: 均通过。

- [ ] **Step 4: Commit**

```bash
git -C $W add CLAUDE.md README.md
git -C $W commit -m "docs(repo): register llm-agent-tutorial CI (#974)"
```

---

### Task 8: Stage 4 验证（CI 等价环境）

- [ ] **Step 1: Python 3.11 容器复现 CI（本机无 3.11，RSK-LAT-006/008）**

```bash
docker run --rm -v "$W/$P":/p -w /p python:3.11-slim bash -c \
  'pip install -q -r requirements-dev.txt && ruff format --check mini_agent.py tests && ruff check . && python -m pytest -v'
```
Expected: ruff 通过；`32 passed, 2 deselected`。

> **Stage 2 PoC（2026-12-05）已验证该命令可行**：容器被注入 `HTTP(S)_PROXY=host.docker.internal:7890`，但 pip 经代理安装正常（约 2–3 分钟）；Python 3.11.18、ruff 0.17.6 实测报 `I001 tests/test_mini_agent.py:3`（与 Task 1 Step 2 预期一致），`--fix` 后通过，现有 31 用例通过。

- [ ] **Step 2: 本机全量**

`python -m pytest`、`OPENAI_API_KEY=sk-fake python -m pytest`（LAT-06）、Task 3 Step 7 真实调用一次。

- [ ] **Step 3: 仓库级检查**

`actionlint`、`check-workflow-doc-sync.sh`、`check-markdown-links.sh`、`bash -n` + `shellcheck integration-test.sh`。

**PR 上的预期 CI**：`LLM Agent Tutorial CI`（新增）+ `AI Testing CI`（Task 6 改动 `ai-lab/ai-testing-platform/**` 会触发）+ 仓库通用检查。新 workflow 有路径过滤，**不加入 branch protection 的 required checks**（否则无关 PR 会因该 check 不运行而卡住）；doc-sync 脚本的 required-checks 提示按此处理。

### Stage 5：PR

- [ ] **Step 1: PR 标题预检（PDEF-032）**

```bash
bash scripts/check-commit-guard.sh --title "feat(llm-agent): add dev deps, CI and real-LLM tests (#974)"   # 59 字符
```
- [ ] **Step 2:** `gh pr create`（squash 合并，标题即上）→ CI 绿灯 → 等待评审合并。

---

## Commit subject 长度预检（≤ 72）

| Subject | 长度 |
|---------|------|
| `chore(llm-agent): add dev deps and fix import order (#974)` | 57 |
| `test(llm-agent): guard offline tests against env key (#974)` | 59 |
| `test(llm-agent): add real-LLM integration tests (#974)` | 54 |
| `ci(llm-agent): add offline test workflow (#974)` | 47 |
| `docs(llm-agent): document shared env and tests (#974)` | 53 |
| `docs(ai-lab): point ai-testing-platform to shared env (#974)` | 60 |
| `docs(repo): register llm-agent-tutorial CI (#974)` | 49 |

所有 commit 末尾附 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。

## 需求追溯

| 需求 | Task |
|------|------|
| LAT-01/02 | 1 |
| LAT-03/04/05 | 3 |
| LAT-06 | 2 |
| LAT-07/08 | 1、4 |
| LAT-13 | 4 |
| LAT-14 | 5 |
| LAT-09/12 | 5 |
| LAT-10 | 6 |
| LAT-11 | 7 |

## Plan Review 记录

| 轮次 | 问题 | 处理 |
|------|------|------|
| 1 | 🔴 ruff 0.17 在项目目录下报 `I001`（现有 `tests/test_mini_agent.py` 与集成测试片段），CI Code Quality 会红 | Task 1 新增 Step 2b `ruff check --fix tests`；集成测试片段改为 `pytest` / 空行 / `mini_agent`；约定 ruff 在 `$W/$P` 运行（已用 ruff 0.17.6 复现） |
| 1 | 建议：LAT-06 验收需全量假 key 运行 | Task 2 Step 4 增加 `OPENAI_API_KEY=sk-fake python -m pytest` |
| 1 | 建议：工作目录与 `$P` 未定义 | 新增「工作目录约定」，git 统一 `git -C $W` |
| 1 | 建议：read_file 断言易受措辞/大小写影响 | 增加工具结果断言 + `answer.lower()` |
| 2（2026-12-05 完整复审，rebase 到 #1005 后） | 🔴 本机无 Python 3.11（3.15.2），原 Task 0 退回本机版本 = 从未在 CI 版本上验证 | 新增 Task 8 Step 1：Docker `python:3.11-slim` 复现；RSK-LAT-006 上调为 🟡 |
| 2 | 🔴 ruff 版本漂移：pre-commit 钩子用根 venv ruff 0.15.6（实测不报 I001），CI 固定 0.17.6 → 本地钩子过、CI 红 | 新增 RSK-LAT-008；提交前用项目 venv 固定版本 ruff；Task 8 容器复核 |
| 2 | 仓库已有复合 action `setup-python-project`（k8s / security / sid-iam 在用），计划重复写 setup-python + pip install | Task 4 两个 job 改用复合 action（`requirements-file: requirements-dev.txt`） |
| 2 | 根 README 行号过期（第 66 行 → 现第 84 行）；「zero-dependency」需注明运行时 | Task 7 改为按文本定位，措辞改「zero runtime dependency」 |
| 2 | `integration-test.sh` 实际原文与计划不符（4 行提示含变量示例） | Task 6 Step 2 写明原文 / 新文，保留变量提示 |
| 2 | 新规则 PDEF-032：建 PR 前须预检标题 | 新增 Stage 5 步骤，标题 59 字符 |
| 2 | Stage 2 评审决定：补简短 ARCHITECTURE.md；ruff job 与脚本提示纳入范围 | 新增 LAT-13（ruff job）、LAT-14（ARCHITECTURE.md，Task 5 Step 4）；脚本提示并入 LAT-10 |
| 2 | Stage 2 交付物缺口（对照 dev-process-checklist）：架构文档、test-plan 被排进 Stage 3；Docker 3.11 方案未做 PoC | ARCHITECTURE.md、test-plan.md 改在 Stage 2 产出；PoC 已跑（见 Task 8 Step 1 注） |
| 3（2026-12-05 独立 reviewer，APPROVE WITH FIXES，无阻塞） | 🟡 requirements LAT-01/06 仍写 31；LAT-01/可行性/依赖表缺 ruff | 改为 32（LAT-01 分阶段写 31→32）；补 ruff 0.17.6 |
| 3 | 🟡 集成测试片段 `load_config(...)` 一行 96 字符，ruff format 实测失败 | 片段改为格式化后的三行 |
| 3 | 🟡 新增 3 条用例无 ID（checklist Stage 3 DoD 要求 ID 来自 Stage 2） | test-plan 加 TC-LAT-01~03 并对应函数名 |
| 3 | 🟢 追加用例需 2 空行；脚本行号 21-25/22-26 不一致（实为 22-25）；「保留变量示例」措辞；Task 1 commit 标题漏 I001；项目 CLAUDE.md「31 个离线单测」未点名；复合 action 不在路径过滤；PR 会触发 AI Testing CI、新 check 不进 required | 逐项修正：加注、统一 22-25、改「保留变量名」、标题改 `add dev deps and fix import order`（57）、Task 5 点名该行、paths 加 `.github/actions/setup-python-project/**`、Task 8 写明预期 CI 与 required checks 策略 |
| 2 | 已核对仍成立：pytest 9.2.0 / ruff 0.17.6 为最新且与其他项目一致；`checkout@v7` 全仓统一；`load_config` / `Context.messages` / assistant `tool_calls` 结构与集成测试片段一致；commitlint 无 scope 白名单；main 上无 llm-agent-tutorial 改动 | — |
