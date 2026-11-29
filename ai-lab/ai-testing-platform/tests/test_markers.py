"""测试选择卫生检查：真实 LLM API 测试必须带 `llm` marker（DEF-AI-003）。"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION_FILE = "tests/integration/test_llm_evaluators.py"


def _collect(*args: str) -> set[str]:
    env = {**os.environ, "OPENAI_API_KEY": ""}
    out = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-o",
            "addopts=--strict-markers",
            "--collect-only",
            "-q",
            "--color=no",
            "-p",
            "no:cacheprovider",
            *args,
        ],
        check=False,
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    ).stdout
    return {line.strip() for line in out.splitlines() if "::" in line}


def _is_real_api_test(node_id: str) -> bool:
    return node_id.startswith(INTEGRATION_FILE) or any(part.endswith("LLM") for part in node_id.split("::"))


def test_llm_marker_selects_all_real_api_tests():
    real_api = {n for n in _collect() if _is_real_api_test(n)}
    assert real_api, "expected real-API tests to exist"
    assert _collect("-m", "llm") == real_api


def test_not_llm_excludes_all_real_api_tests():
    leaked = {n for n in _collect("-m", "not llm") if _is_real_api_test(n)}
    assert leaked == set()
