#!/usr/bin/env python3
"""增量覆盖率（diff coverage）：只判定本次改动涉及的可执行行是否被覆盖。

为什么需要它：全局覆盖率可以用「多写无关注释/无脑用例」刷上去，真正该卡的是
本次改动新增或修改的代码有没有被测到。

做法：
  1. 取 base（默认 origin/main）与 HEAD 的分叉点，git diff 得到本分支改动的行
  2. 与 llvm-cov 导出的 lcov 逐行命中（DA）求交集 → 改动可执行行
  3. 覆盖率 = 命中数 / 改动可执行行数，低于阈值即失败

用法：
  python3 scripts/diff-cover.py                    # 默认 base=origin/main，阈值取 quality-gates.json
  python3 scripts/diff-cover.py --base origin/main --threshold 80
  DIFF_BASE=HEAD~1 python3 scripts/diff-cover.py   # 本地试探单次提交

说明：比对包含未提交改动，便于本地先验证再提交；CI 上工作区干净，等价于比对 PR 改动。
退出码：0 通过或无需判定；1 未达标；2 环境/参数错误
"""

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def git(*args, check=True):
    try:
        out = subprocess.run(
            ["git", *args], cwd=ROOT, text=True, capture_output=True, check=check
        )
        return out.stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        # 容器里可能没装 git：视为「无法比对」，由上游跳过而不是报错
        return None


def canonical(path):
    """把仓库相对路径与 lcov 里的绝对路径统一成「src/ 之后的相对路径」。"""
    return path.split("src/", 1)[1] if "src/" in path else path


def resolve_base(explicit):
    if explicit:
        return explicit
    env = os.environ.get("DIFF_BASE", "").strip()
    if env:
        return env
    for candidate in ("origin/main", "main", "HEAD~1"):
        if git(
            "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}", check=False
        ):
            return candidate
    return ""


def merge_base(base):
    """取 base 与 HEAD 的分叉点，保证比对范围是本分支的改动。"""
    sha = git("merge-base", base, "HEAD", check=False)
    return (sha or "").strip() or base


def changed_lines(base, target_prefix):
    """返回 {canonical: set(行号)}，只统计新增/修改行（新侧），包含未提交改动。"""
    diff = git("diff", "-U0", "--diff-filter=AM", base, "--", target_prefix)
    if diff is None:
        return None
    result = {}
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = canonical(line[len("+++ b/") :])
            result.setdefault(current, set())
            continue
        match = HUNK_RE.match(line)
        if match and current is not None:
            start = int(match.group(1))
            count = int(match.group(2)) if match.group(2) is not None else 1
            result[current].update(range(start, start + count))
    return result


def parse_lcov(path):
    """返回 {canonical: {行号: 命中次数}}；文件不存在返回 None。"""
    p = pathlib.Path(path)
    if not p.exists():
        return None
    files = {}
    current = None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("SF:"):
            current = canonical(line[3:].strip())
            files[current] = {}
        elif line.startswith("DA:") and current is not None:
            parts = line[3:].split(",")
            if len(parts) >= 2:
                files[current][int(parts[0])] = int(float(parts[1]))
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="", help="对比基准，默认 origin/main")
    parser.add_argument("--lcov", default="build/coverage-full.lcov")
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="百分比，默认取 quality-gates.json",
    )
    parser.add_argument(
        "--target", default="src/", help="只统计该路径下的改动，默认 src/"
    )
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    config = json.loads((ROOT / "quality-gates.json").read_text(encoding="utf-8"))
    threshold = args.threshold
    if threshold is None:
        threshold = float(config.get("diffCoverage", 80))

    base = resolve_base(args.base)
    if not base:
        print("增量覆盖率：跳过（找不到可比对的基准分支，可用 --base 指定）")
        return 0

    base_sha = merge_base(base)
    changed = changed_lines(base_sha, args.target)
    if changed is None:
        print(f"增量覆盖率：跳过（无法计算相对 {base} 的 diff）")
        return 0

    lcov = parse_lcov(ROOT / args.lcov)
    if lcov is None:
        print(
            f"增量覆盖率：失败（缺少 {args.lcov}，先跑 scripts/cover.sh full）",
            file=sys.stderr,
        )
        return 2

    changed_executable = {}
    for path, lines in changed.items():
        hits = lcov.get(path)
        if not hits:
            continue
        instrumented = sorted(line for line in lines if line in hits)
        if instrumented:
            changed_executable[path] = instrumented

    total = sum(len(v) for v in changed_executable.values())
    out_json = ROOT / "build" / "diff-coverage.json"
    out_txt = ROOT / "build" / "diff-coverage.txt"
    out_json.parent.mkdir(parents=True, exist_ok=True)

    if total == 0:
        message = f"增量覆盖率：无需判定（相对 {base} 无新增可执行行）"
        out_json.write_text(
            json.dumps(
                {
                    "base": base,
                    "baseSha": base_sha,
                    "threshold": threshold,
                    "changed": 0,
                    "covered": 0,
                    "percent": 100.0,
                    "status": "PASS",
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        out_txt.write_text(message + "\n", encoding="utf-8")
        print(message)
        return 0

    uncovered = {}
    covered = 0
    for path, lines in changed_executable.items():
        missed = [line for line in lines if lcov[path][line] == 0]
        covered += len(lines) - len(missed)
        if missed:
            uncovered[path] = missed

    percent = covered / total * 100
    status = "PASS" if percent >= threshold else "FAIL"

    out_json.write_text(
        json.dumps(
            {
                "base": base,
                "baseSha": base_sha,
                "threshold": threshold,
                "changed": total,
                "covered": covered,
                "uncovered": uncovered,
                "percent": round(percent, 2),
                "status": status,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    lines = [
        f"增量覆盖率（相对 {base}）：改动可执行行 {total}，已覆盖 {covered} "
        f"→ {percent:.2f}%（阈值 {threshold:g}%）"
    ]
    if uncovered:
        lines.append("未覆盖的新增行：")
        for path, missed in sorted(uncovered.items()):
            lines.append(f"  - {path}: {', '.join(str(n) for n in missed)}")
    else:
        lines.append("未覆盖的新增行：无")
    text = "\n".join(lines) + "\n"
    out_txt.write_text(text, encoding="utf-8")
    if not args.quiet:
        sys.stdout.write(text)

    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
