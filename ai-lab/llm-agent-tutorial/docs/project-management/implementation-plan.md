# llm-agent-tutorial 测试依赖 + CI + 真实 LLM 集成测试 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 `llm-agent-tutorial` 补齐开发依赖、离线 CI、可选真实 LLM 集成测试，并文档化共享 `ai-lab/.env`（Issue #974，LAT-01~12）。

**Architecture:** `mini_agent.py` 不改动。离线单测保持在 `tests/test_mini_agent.py`；真实 LLM 用例放独立文件 `tests/test_integration_real_llm.py`，`integration` marker + 无 key 自动 skip。`pytest.ini` 默认排除 integration，CI 只跑离线用例且不使用 secrets。

**Tech Stack:** Python 3.11（`.python-version`）、pytest 9.2.0、ruff 0.17.6、GitHub Actions（`actions/checkout@v7`、`actions/setup-python@v7`）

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
| `.github/workflows/llm-agent-tutorial-ci.yml` | Create | code-quality → unit-tests | LAT-07/08 |
| `$P/CLAUDE.md`、`$P/README.md` | Modify | 依赖安装、共享 `.env`、集成测试命令 | LAT-09 |
| `$P/docs/qa/test-plan.md` | Modify | 新增用例与数量 | LAT-12 |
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
git -C $W commit -m "chore(llm-agent): add dev deps and python version (#974)"
```

---

### Task 2: 离线不联网回归用例（LAT-06）

**Files:** Modify `$P/tests/test_mini_agent.py`（文件末尾追加）

> 说明：这是**特征化测试**——现状已满足（`Config()` 默认 key 为空，env 只在 `load_config()` 读取），预期首次即 PASS。RED 验证方式：临时把 `Config.api_key` 默认值改成 `os.environ.get("OPENAI_API_KEY", "")`，确认用例 FAIL，再还原。

- [ ] **Step 1: 写用例**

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
    ma.load_config(argparse.Namespace(api_key=None, base_url=None, model=None, no_stream=True))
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
  pull_request:
    branches: [main]
    paths:
      - 'ai-lab/llm-agent-tutorial/**'
      - '.github/workflows/llm-agent-tutorial-ci.yml'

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
      - uses: actions/setup-python@v7
        with:
          python-version-file: ai-lab/llm-agent-tutorial/.python-version
          cache: pip
          cache-dependency-path: ai-lab/llm-agent-tutorial/requirements-dev.txt
      - run: pip install -r requirements-dev.txt
      - run: ruff format --check mini_agent.py tests
      - run: ruff check .

  unit-tests:
    name: LLM Agent Tutorial / Unit Tests
    runs-on: ubuntu-latest
    timeout-minutes: 5
    needs: code-quality
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version-file: ai-lab/llm-agent-tutorial/.python-version
          cache: pip
          cache-dependency-path: ai-lab/llm-agent-tutorial/requirements-dev.txt
      - run: pip install -r requirements-dev.txt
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

**Files:** Modify `$P/CLAUDE.md`、`$P/README.md`、`$P/docs/qa/test-plan.md`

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
Files 表追加 `requirements-dev.txt`、`tests/test_integration_real_llm.py`、`docs/project-management/`（requirements / risks / implementation-plan）。

- [ ] **Step 2: `$P/README.md`**

- Quick Start 后新增 `## Shared Config | 共享配置` 小节：`ai-lab/.env` 为 ai-lab 下 AI 项目共享配置（不入库），`ai-testing-platform/.env` 为指向它的软链接；变量表 `OPENAI_API_KEY` / `OPENAI_BASE_URL` / `OPENAI_MODEL`。
- 新增 `## Tests | 测试` 小节：离线 / 集成两条命令 + CI workflow 名。
- File Structure 补 `requirements-dev.txt`、`tests/`、`docs/`。
- 保留「零第三方依赖」表述，注明「运行时」。

- [ ] **Step 3: `$P/docs/qa/test-plan.md`**

- 运行行改为：离线 `python -m pytest`（32 tests）；集成 `python -m pytest -m integration`（2 tests，需 key）。
- 表格追加两行：
  - `离线保护 | 环境存在 key | Config() 不读 env，不发起网络请求（LAT-06）`
  - `真实 LLM（integration） | calculator / read_file | 调用了对应工具；答案含 3349 / 工具结果与答案含 hello from data.txt（忽略大小写）；不匹配措辞（LAT-04/05）`

- [ ] **Step 4: 校验 + Commit**

```bash
bash scripts/check-markdown-links.sh
git -C $W add $P/CLAUDE.md $P/README.md $P/docs/qa/test-plan.md
git -C $W commit -m "docs(llm-agent): document shared env and tests (#974)"
```

---

### Task 6: ai-testing-platform 共享 .env 说明（LAT-10）

**Files:** Modify `ai-lab/ai-testing-platform/.env.example:1-2`、`ai-lab/ai-testing-platform/scripts/integration-test.sh:21-25`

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

- [ ] **Step 2: `integration-test.sh` 报错提示改为**

```bash
    echo "Create ai-lab/.env (shared) and link it:"
    echo "  cp .env.example ../.env && ln -s ../.env .env"
```
（加载逻辑不变：`$PROJECT_DIR/.env` 软链接可直接 `source`。）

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

- Projects 表 `llm-agent-tutorial` 行：`(31 tests)` → `(32 offline + 2 integration)`
- GitHub Actions 表在 `av-testing-ci.yml` 行后插入：
  `| \`llm-agent-tutorial-ci.yml\` | llm-agent-tutorial | LLM Agent Tutorial CI: ruff → offline unit tests (32), integration deselected, no secrets |`

- [ ] **Step 2: 根 `README.md`**

- 第 66 行项目表：`31 tests` → `32 offline + 2 integration tests`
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

## Commit subject 长度预检（≤ 72）

| Subject | 长度 |
|---------|------|
| `chore(llm-agent): add dev deps and python version (#974)` | 56 |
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
