# llm-agent-tutorial CLAUDE.md

Single-file LLM agent tutorial (zero runtime dependencies; tests use `requirements-dev.txt`) demonstrating Prompt/Context/Harness/Loop.

## Quick Start

```bash
# Mock mode（无需 API key）
python3 mini_agent.py

# Real API：加载共享 ai-lab/.env（OPENAI_MODEL=${LLM_MODEL} 依赖 shell 展开，仅支持 source）
set -a; source ../.env; set +a
python3 mini_agent.py

# Tests
python3 -m venv venv && source venv/bin/activate && pip install -r requirements-dev.txt
python -m pytest                    # 离线 42 个，默认排除 integration
python -m pytest --cov=mini_agent --cov-fail-under=80   # 覆盖率门禁（与 CI 一致）
python -m pytest -m integration     # 真实 LLM 2 个，需先 source ../.env，无 key 自动 skip
ruff format --check mini_agent.py tests && ruff check .   # 须在本目录运行
```

CI：`.github/workflows/llm-agent-tutorial-ci.yml`（ruff + 离线单测 + 覆盖率 ≥ 80%，不使用 secrets）。
定时集成：`.github/workflows/llm-agent-integration.yml`（每周 + 手动，environment `llm-integration` 只允许 main 使用，失败自动开 Issue；#1009）。

## Files

| File | Purpose |
|------|---------|
| `mini_agent.py` | 全部四件套实现（Prompt / Context / Harness / Loop） |
| `data.txt` | read_file 工具示例数据 |
| `tests/test_mini_agent.py` | 35 个离线单测，见 [test-plan](docs/qa/test-plan.md) |
| `tests/test_require_llm_env.py` | 7 个离线用例：定时集成预检脚本（TC-LAT-04~07） |
| `scripts/require-llm-env.sh` | 定时集成预检：key / base_url / model 缺失或为空时失败，不输出 key |
| `tests/test_integration_real_llm.py` | 2 个真实 LLM 集成测试（`integration` marker，默认排除） |
| `requirements-dev.txt` | 测试 / 开发依赖（pytest、pytest-cov、ruff，版本固定） |
| `docs/architecture/ARCHITECTURE.md` | [组件、数据流、测试边界](docs/architecture/ARCHITECTURE.md) |
| `docs/project-management/` | requirements / risks / implementation-plan（#974）、implementation-plan-1009（#1009） |
