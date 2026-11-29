# llm-agent-tutorial CLAUDE.md

Single-file, zero-dependency LLM agent tutorial demonstrating Prompt/Context/Harness/Loop.

## Quick Start

```bash
# Mock mode（无需 API key）
python3 mini_agent.py

# Real API（OpenAI 兼容接口，见 README）
export OPENAI_API_KEY=<your-key>
python3 mini_agent.py

# Tests（离线，仅需 pytest）
python3 -m pytest
```

## Files

| File | Purpose |
|------|---------|
| `mini_agent.py` | 全部四件套实现（Prompt / Context / Harness / Loop） |
| `data.txt` | read_file 工具示例数据 |
| `tests/test_mini_agent.py` | 31 个离线单测，见 [test-plan](docs/qa/test-plan.md) |
