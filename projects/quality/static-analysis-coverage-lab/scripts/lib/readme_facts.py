#!/usr/bin/env python3
"""README「当前结果」AUTO 区块：从构建产物生成 / 校验，防止手写数字漂移（QUAL-REQ-022）。

由 scripts/report.sh 调用；facts.py 的输出通过环境变量传入，变异结果读 build/mutation-report.json。
render_block / apply 为纯函数，单元测试见 tests/test_readme_facts.py。

用法（通常不直接调用）：
  env $(python3 scripts/lib/facts.py .) python3 scripts/lib/readme_facts.py README.md --check
退出码：0 一致或已写入；1 漂移；2 标记缺失或参数错误
"""

import difflib
import json
import os
import pathlib
import re
import sys

BEGIN = "<!-- AUTO:readme -->"
END = "<!-- /AUTO:readme -->"
MUTATION_LABEL = "变异杀伤率"
PATTERN = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)


def render_block(v, mutation):
    """v：facts.py 的键值（字符串）；mutation：mutation-report.json 内容或 None。"""
    gate = "PASS" if str(v["GATE_PASS"]) == "1" else "FAIL"
    if mutation:
        mutation_text = (
            f"{mutation['score']:.2f}%（{mutation['killed']} / {mutation['effective']} 计分；"
            f"有效 {mutation['valid']}，等价 {mutation['equivalent']} 已人工判定）"
        )
    else:
        mutation_text = "未运行（先跑 `python3 scripts/mutate.py`）"
    releases = " → ".join(v["RELEASES"].split(","))
    rows = [
        ("用例数", f"{v['TC_COUNT']}（TC-001~0{v['TC_COUNT']}）"),
        (
            "full 覆盖率（行 / 分支 / MC-DC）",
            f"{v['COVER_LINE']}% / {v['COVER_BRANCH']}% / {v['COVER_MCDC']}%",
        ),
        (
            "partial 覆盖率（行 / 分支 / MC-DC）",
            f"{v['PARTIAL_LINE']}% / {v['PARTIAL_BRANCH']}% / {v['PARTIAL_MCDC']}%",
        ),
        (
            "静态问题",
            f"新增 {v['NEW_COUNT']} 条（基线 {v['BASELINE_COUNT']} 条，豁免 {v['WAIVER_COUNT']} 条）",
        ),
        (
            "缺陷台账",
            f"{v['DEFECT_COUNT']} 条：Fixed {v['DEFECT_FIXED']}、Accepted {v['DEFECT_ACCEPTED']}、"
            f"Risk Accepted {v['DEFECT_RISK_ACCEPTED']}",
        ),
        (f"门禁（{v['LEVEL']} 级）", gate),
        (MUTATION_LABEL, mutation_text),
        ("规则映射", f"{v['RULE_MAP_COUNT']} 条工具规则映射到 CWE / CERT / MISRA"),
        ("版本回归基线", f"CI-01：{releases}"),
        ("单元测试（回归工具 + README 区块）", f"{v['UNIT_TEST_COUNT']} 条"),
    ]
    lines = [
        BEGIN,
        "> 本表由 `bash scripts/report.sh` 从构建产物生成，请勿手改；漂移会被 CI 拦截。",
        "",
        "| 指标 | 结果 |",
        "|------|------|",
    ]
    lines += [f"| {k} | {val} |" for k, val in rows]
    lines.append(END)
    return "\n".join(lines) + "\n"


def apply(text, block, mode):
    """返回 (是否一致或已写入, 新文本, diff 文本)；缺标记抛 ValueError。"""
    match = PATTERN.search(text)
    if not match:
        raise ValueError(f"README 缺少 {BEGIN} ... {END} 标记")
    current = match.group(0)
    if mode == "check":
        if current == block:
            return True, text, ""
        diff = "\n".join(
            difflib.unified_diff(
                current.splitlines(),
                block.splitlines(),
                fromfile="README 中的区块",
                tofile="产物计算值",
                lineterm="",
            )
        )
        return False, text, diff
    return True, PATTERN.sub(lambda _: block, text, count=1), ""


def keep_row(text, block, label):
    """缺少产物时沿用 README 中该行的现值，只跳过这一行，其余行照常比对。

    返回 (调整后的区块, 是否沿用)；README 里没有该行时原样返回。
    """
    match = PATTERN.search(text)
    if not match:
        raise ValueError(f"README 缺少 {BEGIN} ... {END} 标记")
    prefix = f"| {label} |"
    existing = [ln for ln in match.group(0).splitlines() if ln.startswith(prefix)]
    if not existing:
        return block, False
    lines = [existing[0] if ln.startswith(prefix) else ln for ln in block.splitlines()]
    return "\n".join(lines) + "\n", True


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    readme = pathlib.Path(sys.argv[1])
    mode = "check" if "--check" in sys.argv[2:] else "write"
    root = readme.resolve().parent
    mutation_path = root / "build" / "mutation-report.json"
    mutation = None
    if mutation_path.exists():
        mutation = json.loads(mutation_path.read_text(encoding="utf-8"))
    else:
        print(
            "提示：缺少 build/mutation-report.json，变异一行记为「未运行」",
            file=sys.stderr,
        )

    try:
        original = readme.read_text(encoding="utf-8")
        block = render_block(os.environ, mutation)
        if mutation is None and mode == "check":
            block, kept = keep_row(original, block, MUTATION_LABEL)
            if kept:
                print("提示：变异一行沿用 README 现值，不参与本次比对", file=sys.stderr)
        ok, text, diff = apply(original, block, mode)
    except (KeyError, ValueError) as exc:
        print(f"README 区块生成失败：{exc}", file=sys.stderr)
        return 2
    if mode == "check":
        if ok:
            print("README 当前结果区块与产物一致")
            return 0
        print(diff)
        print(
            "README 当前结果区块已过期：请运行 bash scripts/report.sh", file=sys.stderr
        )
        return 1
    readme.write_text(text, encoding="utf-8")
    print("README 当前结果区块已更新")
    return 0


if __name__ == "__main__":
    sys.exit(main())
