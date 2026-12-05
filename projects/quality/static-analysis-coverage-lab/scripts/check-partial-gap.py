#!/usr/bin/env python3
"""partial 缺口守护（AC-3）：partial 用例集必须出现可解释的覆盖率缺口。

反向断言——防止有人「顺手」把 partial 用例补全，导致缺口演示失效、覆盖率永远 100%。
CI 与 scripts/verify-linux.sh 共用本脚本，避免两份逻辑漂移。

前置：bash scripts/cover.sh partial（产出 build/coverage-partial-report.json）
退出码：0 缺口存在；1 缺口消失；2 产物缺失或格式不符
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORT = ROOT / "build" / "coverage-partial-report.json"
LINE_MAX = 90.0
MCDC_MAX = 75.0


def main():
    if not REPORT.exists():
        print(
            f"缺少 {REPORT.relative_to(ROOT)}，先跑 bash scripts/cover.sh partial",
            file=sys.stderr,
        )
        return 2
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    summary = None
    for entry in data.get("data", []):
        for item in entry.get("files", []):
            if item.get("filename", "").endswith("src/gateway_log.c"):
                summary = item["summary"]
    if summary is None:
        print("未找到 src/gateway_log.c 的覆盖率数据", file=sys.stderr)
        return 2

    line = summary.get("lines", {}).get("percent", 0.0)
    mcdc = summary.get("mcdc", {}).get("percent", 0.0)
    print(
        f"partial: line={line:.2f}% mcdc={mcdc:.2f}%（要求 line < {LINE_MAX:g}% 且 mcdc < {MCDC_MAX:g}%）"
    )
    if not (line < LINE_MAX and mcdc < MCDC_MAX):
        print("partial 模式未出现预期缺口，用例集可能被意外补全", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
