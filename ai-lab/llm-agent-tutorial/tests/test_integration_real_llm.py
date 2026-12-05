"""真实 LLM 集成测试（LAT-04/05，TC-LAT-02/03）。需 OPENAI_API_KEY，否则跳过。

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
    """TC-LAT-02：必须调用 calculator，答案含正确结果。"""
    answer = agent.chat("请使用 calculator 工具计算 (37 * 91) - 18，并给出结果。")
    assert "calculator" in _called_tools(agent), f"model={ma.CONFIG.model}"
    assert "3349" in answer.replace(",", "")


def test_real_llm_uses_read_file(agent):
    """TC-LAT-03：必须调用 read_file，工具结果与答案含文件首行。"""
    answer = agent.chat("请使用 read_file 工具读取 data.txt，并告诉我文件第一行内容。")
    assert "read_file" in _called_tools(agent), f"model={ma.CONFIG.model}"
    assert any("hello from data.txt" in r for r in _tool_results(agent))
    assert "hello from data.txt" in answer.lower()
