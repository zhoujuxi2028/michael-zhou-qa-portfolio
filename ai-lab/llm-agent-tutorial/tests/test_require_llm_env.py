"""定时集成预检脚本 scripts/require-llm-env.sh（#1009 / LAT-18、LAT-22）。离线：只运行 bash。"""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "require-llm-env.sh"
VARS = ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL")
FAKE_KEY = "sk-test-SENTINEL"
FULL = {
    "OPENAI_API_KEY": FAKE_KEY,
    "OPENAI_BASE_URL": "https://api.example.com",
    "OPENAI_MODEL": "model-x",
}


def _run(**overrides):
    env = os.environ.copy()
    for v in VARS:  # 隔离开发者已 source 的 ai-lab/.env
        env.pop(v, None)
    env.update({k: v for k, v in overrides.items() if v is not None})
    return subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False
    )


def test_precheck_passes_when_all_set():
    """TC-LAT-04：三项齐全 → 0；输出 base_url 与 model；不输出 key。"""
    r = _run(**FULL)
    out = r.stdout + r.stderr
    assert r.returncode == 0, out
    assert "base_url=https://api.example.com" in out
    assert "model=model-x" in out
    assert FAKE_KEY not in out


@pytest.mark.parametrize("missing", VARS)
@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
def test_precheck_fails_when_missing(missing, value):
    """TC-LAT-05~07：任一项未设置或为空 → 1；指明缺失项；不输出 key。"""
    r = _run(**{**FULL, missing: value})
    out = r.stdout + r.stderr
    assert r.returncode == 1, out
    assert missing in out
    assert FAKE_KEY not in out
