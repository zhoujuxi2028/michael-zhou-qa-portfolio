"""mini_agent 单元测试（OPT-050）。全部离线：Mock LLM 或打桩 urlopen。"""

import argparse
import io
import json
import urllib.error

import pytest

import mini_agent as ma


@pytest.fixture(autouse=True)
def mock_mode(monkeypatch):
    monkeypatch.setattr(ma, "CONFIG", ma.Config())
    monkeypatch.setattr(ma.time, "sleep", lambda _: None)


# ---------- 工具 ----------


@pytest.mark.parametrize(
    "expr,expected",
    [
        ("(3 + 5) * 7 - 2", "54"),
        ("2 ** 10", "1024"),
        ("-4 + 1", "-3"),
        ("7 % 3", "1"),
        ("1 / 4", "0.25"),
    ],
)
def test_calculator_arithmetic(expr, expected):
    assert ma.calculator(expr) == expected


@pytest.mark.parametrize(
    "expr", ["__import__('os').system('id')", "abs(-1)", "x + 1", "'a' * 3", "1 / 0"]
)
def test_calculator_rejects_unsafe_or_invalid(expr):
    assert ma.calculator(expr).startswith("错误")


def test_read_file_truncates(tmp_path):
    f = tmp_path / "big.txt"
    f.write_text("x" * 600, encoding="utf-8")
    out = ma.read_file(str(f))
    assert out == "x" * 500 + "..."


def test_read_file_missing_returns_error(tmp_path):
    assert ma.read_file(str(tmp_path / "nope.txt")).startswith("错误")


def test_list_files_hides_dunder(tmp_path):
    (tmp_path / "a.txt").write_text("")
    (tmp_path / "__pycache__").mkdir()
    assert ma.list_files(str(tmp_path)) == "a.txt"


def test_list_files_empty_and_missing(tmp_path):
    assert ma.list_files(str(tmp_path)) == "(空目录)"
    assert ma.list_files(str(tmp_path / "nope")).startswith("错误")


def test_execute_tool_unknown():
    assert ma.execute_tool("rm", {}) == "错误：没有名为 rm 的工具"


def test_tool_schemas_match_registry():
    names = [s["function"]["name"] for s in ma.tools_schema_list()]
    assert names == list(ma.TOOLS)


# ---------- Context ----------


def test_context_trims_oldest_but_keeps_system():
    ctx = ma.Context("SYS", max_tokens=200)
    for i in range(10):
        ctx.append({"role": "user", "content": f"message number {i}"})
    assert ctx.messages[0] == {"role": "system", "content": "SYS"}
    assert ctx.total_tokens() <= 200
    assert ctx.messages[-1]["content"] == "message number 9"


def test_context_drops_orphan_tool_messages():
    ctx = ma.Context("S", max_tokens=10_000)
    ctx.messages += [
        {"role": "assistant", "content": None, "tool_calls": [{"id": "1"}]},
        {"role": "tool", "tool_call_id": "1", "content": "r"},
        {"role": "user", "content": "q"},
    ]
    ctx.max_tokens = ctx.total_tokens() - 1
    ctx._trim()
    assert [m["role"] for m in ctx.messages] == ["system", "user"]


# ---------- Mock LLM 路由 ----------


@pytest.mark.parametrize(
    "question,tool",
    [
        ("帮我算 1+2", "calculator"),
        ("读一下 data.txt", "read_file"),
        ("列出目录", "list_files"),
    ],
)
def test_mock_routes_to_tool(question, tool):
    resp = ma._call_mock([{"role": "user", "content": question}])
    assert resp["content"] is None
    assert resp["tool_calls"][0]["function"]["name"] == tool


def test_mock_plain_answer():
    assert ma._call_mock([{"role": "user", "content": "你好"}]) == {
        "content": "你说的是：你好",
        "tool_calls": None,
    }


# ---------- Agent Loop ----------


def test_agent_calculator_end_to_end():
    agent = ma.Agent(verbose=False)
    assert agent.chat("帮我算一下 (3 + 5) * 7 - 2") == "结果是：54"
    roles = [m["role"] for m in agent.ctx.messages]
    assert roles == ["system", "user", "assistant", "tool", "assistant"]


def test_agent_tool_error_reported(tmp_path):
    agent = ma.Agent(verbose=False)
    assert agent.chat(f"读一下 {tmp_path / 'missing.txt'}").startswith("无法完成：错误")


def test_agent_gives_up_after_max_retries(monkeypatch):
    calls = []

    def always_tool(messages, on_stream=None):
        calls.append(messages[-1]["role"])
        return {
            "content": None,
            "tool_calls": [ma._mock_tool_call("c", "read_file", {"path": "/nope"})],
        }

    monkeypatch.setattr(ma, "call_llm", always_tool)
    agent = ma.Agent(max_steps=4, max_retries=2, verbose=False)
    assert agent.chat("读 x") == "（达到最大步数，仍未完成）"
    assert len(calls) == 4
    assert any(
        "连续失败多次" in (m.get("content") or "")
        for m in agent.ctx.messages
        if m["role"] == "user"
    )


def test_agent_reset_clears_history():
    agent = ma.Agent(verbose=False)
    agent.chat("你好")
    agent.reset()
    assert len(agent.ctx.messages) == 1


# ---------- 真实 API 路径（打桩 urlopen） ----------


class _Resp(io.BytesIO):
    def __iter__(self):
        return iter(self.getvalue().splitlines(keepends=True))


def _real(monkeypatch, stream):
    monkeypatch.setattr(ma, "CONFIG", ma.Config(api_key="k", stream=stream))


def test_openai_non_stream(monkeypatch):
    _real(monkeypatch, stream=False)
    body = {"choices": [{"message": {"content": "hi", "tool_calls": None}}]}
    monkeypatch.setattr(
        ma.urllib.request,
        "urlopen",
        lambda req, timeout: _Resp(json.dumps(body).encode()),
    )
    assert ma.call_llm([{"role": "user", "content": "x"}]) == {
        "content": "hi",
        "tool_calls": None,
    }


def test_openai_stream_accumulates_content_and_tool_calls(monkeypatch):
    _real(monkeypatch, stream=True)
    chunks = [
        {"choices": [{"delta": {"content": "Hel"}}]},
        {"choices": [{"delta": {"content": "lo"}}]},
        {
            "choices": [
                {
                    "delta": {
                        "tool_calls": [
                            {"index": 0, "id": "t1", "function": {"name": "calc"}}
                        ]
                    }
                }
            ]
        },
        {
            "choices": [
                {
                    "delta": {
                        "tool_calls": [{"index": 0, "function": {"arguments": '{"a"'}}]
                    }
                }
            ]
        },
        {
            "choices": [
                {
                    "delta": {
                        "tool_calls": [{"index": 0, "function": {"arguments": ": 1}"}}]
                    }
                }
            ]
        },
    ]
    sse = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n"
    monkeypatch.setattr(
        ma.urllib.request, "urlopen", lambda req, timeout: _Resp(sse.encode())
    )
    seen = []
    resp = ma.call_llm([], on_stream=seen.append)
    assert (
        resp["content"] == "Hello"
        and seen == ["Hel", "lo"]
        and resp["streamed"] is True
    )
    assert resp["tool_calls"] == [
        {
            "id": "t1",
            "type": "function",
            "function": {"name": "calc", "arguments": '{"a": 1}'},
        }
    ]


def test_openai_retries_then_succeeds(monkeypatch):
    _real(monkeypatch, stream=False)
    attempts = []

    def flaky(req, timeout):
        attempts.append(1)
        if len(attempts) < 3:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, io.BytesIO(b""))
        return _Resp(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

    monkeypatch.setattr(ma.urllib.request, "urlopen", flaky)
    assert ma.call_llm([])["content"] == "ok"
    assert len(attempts) == 3


def test_openai_non_retryable_http_error(monkeypatch):
    _real(monkeypatch, stream=False)

    def bad(req, timeout):
        raise urllib.error.HTTPError(
            req.full_url, 401, "no", {}, io.BytesIO(b"unauthorized")
        )

    monkeypatch.setattr(ma.urllib.request, "urlopen", bad)
    with pytest.raises(RuntimeError, match="HTTP 401"):
        ma.call_llm([])


def test_openai_network_error_after_retries(monkeypatch):
    _real(monkeypatch, stream=False)

    def down(req, timeout):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(ma.urllib.request, "urlopen", down)
    with pytest.raises(RuntimeError, match="网络错误"):
        ma.call_llm([])


# ---------- 配置加载（OPT-061：让离线覆盖率覆盖 load_config） ----------


def test_load_config_reads_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://env.example/v1")
    monkeypatch.setenv("OPENAI_MODEL", "env-model")

    ma.load_config(
        argparse.Namespace(api_key=None, base_url=None, model=None, no_stream=False)
    )

    assert ma.CONFIG.api_key == "sk-env"
    assert ma.CONFIG.base_url == "https://env.example/v1"
    assert ma.CONFIG.model == "env-model"
    assert ma.CONFIG.stream is True


def test_load_config_cli_args_override_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://env.example/v1")
    monkeypatch.setenv("OPENAI_MODEL", "env-model")

    ma.load_config(
        argparse.Namespace(
            api_key="sk-arg",
            base_url="https://arg.example/v1",
            model="arg-model",
            no_stream=True,
        )
    )

    assert ma.CONFIG.api_key == "sk-arg"
    assert ma.CONFIG.base_url == "https://arg.example/v1"
    assert ma.CONFIG.model == "arg-model"
    assert ma.CONFIG.stream is False


def test_context_repr_is_json():
    ctx = ma.Context("system")
    ctx.append({"role": "user", "content": "你好"})

    assert json.loads(repr(ctx))[0] == {"role": "system", "content": "system"}


# ---------- 离线保护（LAT-06 / TC-LAT-01） ----------


def test_env_key_does_not_trigger_real_api(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-fake-should-not-be-used")

    def _no_network(*_a, **_k):
        raise AssertionError("离线测试不得发起网络请求")

    monkeypatch.setattr(ma.urllib.request, "urlopen", _no_network)
    monkeypatch.setattr(ma, "CONFIG", ma.Config())
    assert ma.CONFIG.use_real_api is False
    assert "54" in ma.Agent(verbose=False).chat("帮我算一下 (3 + 5) * 7 - 2")
