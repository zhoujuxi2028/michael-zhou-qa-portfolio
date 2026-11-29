"""导入 llm_evaluator 不得读取 .env（DEF-AI-004）。"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_import_does_not_load_dotenv(tmp_path):
    shutil.copytree(ROOT / "src", tmp_path / "src")
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-from-dotenv\n")
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    code = "import os, src.llm_evaluator; print(os.getenv('OPENAI_API_KEY'))"

    result = subprocess.run(
        [sys.executable, "-c", code], check=False, cwd=tmp_path, env=env, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "None"


def test_pytest_session_does_not_load_dotenv(tmp_path):
    shutil.copy(ROOT / "pytest.ini", tmp_path / "pytest.ini")
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-from-dotenv\n")
    (tmp_path / "test_probe.py").write_text(
        "import os\n\n\ndef test_probe():\n    assert os.getenv('OPENAI_API_KEY') is None\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-o", "testpaths=.", "-p", "no:cacheprovider", "test_probe.py"],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout[-2000:]
