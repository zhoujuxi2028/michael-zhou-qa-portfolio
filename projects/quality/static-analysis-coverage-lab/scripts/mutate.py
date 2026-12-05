#!/usr/bin/env python3
"""变异测试（mutation testing）：验证用例集是否真的能发现问题。

为什么需要它：覆盖率只证明「代码被执行过」，不证明「断言能抓住错误」。
变异测试主动往源码里注入小错误（变异体），如果用例集仍然全绿，说明这个变异
「存活」——对应的就是一处**断言盲区**。

变异算子（保持少量、可解释）：
  - 关系运算取反：<= <  >= >  == !=
  - 逻辑运算取反：&& ||
  - 数值字面量 +1

每个变异体单独编译并跑 full 用例集：
  - 编译失败 → 记为 invalid，不计入分母（避免语法噪声）
  - 用例失败 → killed（用例集抓住了）
  - 用例通过 → survived（盲区，需要补用例）

用法：
  python3 scripts/mutate.py                 # 跑全部变异体，阈值取 quality-gates.json
  python3 scripts/mutate.py --max 10        # 抽样 10 个（快速验证）
  python3 scripts/mutate.py --threshold 80  # 覆盖阈值

产出：build/mutation-report.md / build/mutation-report.json
退出码：0 通过或无需判定；1 低于阈值；2 环境/参数错误或等价判定失效
"""

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "gateway_log.c"
DRIVER = ROOT / "tests" / "driver.c"
OUT = ROOT / "build" / "mutants"

RELATIONAL = [
    ("<=", "<"),
    (">=", ">"),
    ("==", "!="),
    ("!=", "=="),
    ("<", "<="),
    (">", ">="),
]
LOGICAL = [("&&", "||"), ("||", "&&")]

# 等价变异体：语义与原代码一致（或差异不可观测），计入分母只会误导，需人工判定并写明理由。
# 判定规则：不看「像不像」，看「是否存在任何输入能让两者的可观测行为不同」。
# 键为（代码片段, 算子）而非行号：源码增删行不会让判定错位。
# 片段须在全文件内唯一命中一个变异体；未命中（代码已改）或多命中（片段太泛）都直接报错，
# 强制重新评审——判定依赖上下文语义，代码变了就不能沿用。
EQUIVALENT = {
    (
        "int scanned = 0;",
        "number",
    ): "scanned 的初值只影响循环次数；循环后不再读取 scanned，返回值与它无关",
    (
        "if (line[scanned] == ':')",
        "==",
    ): "同上：循环体只递增 scanned，break 与否不改变后续 strncmp 判定",
    ("if (score < 0)", "<"): "score == 0 时，return 0 与落到 return score 都是返回 0",
    (
        "if (score > upper)",
        ">",
    ): "upper 声明为 int，100.5 被截断为 100（D2）；score == 100 时 return upper 与 return score 都返回 100",
    (
        "while (scanned < len)",
        "<",
    ): "改为 <= 后多读 line[len]，即字符串结尾 '\\0'（不越界、不等于 ':'）；循环后不再读取 scanned",
    (
        "int legacy_mode = 0;",
        "number",
    ): "legacy_mode 声明后从未读取（D3），初值不影响任何可观测行为",
}
NUMBER_RE = re.compile(r"(?<![\w.])(\d+)(?![\w.])")


def cc():
    return shutil.which("clang") or shutil.which("cc") or "cc"


def is_candidate_line(line):
    stripped = line.strip()
    if (
        stripped.startswith("#")
        or stripped.startswith("//")
        or stripped.startswith("*")
    ):
        return False
    # 只跳过整行注释；行尾注释（如 `if (x) { /* D5 */`）的代码部分照常变异
    return not stripped.startswith("/*")


def code_end(line):
    """行尾注释开始的位置；变异只作用于其之前的代码部分。"""
    idx = line.find("/*")
    return len(line) if idx < 0 else idx


def occurrences(line, token):
    """返回 token 在行内的起始位置；< > 需避开 <= >= << >> -> 中的字符。"""
    positions = []
    start = 0
    while True:
        idx = line.find(token, start)
        if idx < 0:
            return positions
        if token in ("<", ">"):
            nxt = line[idx + 1 : idx + 2]
            prev = line[idx - 1 : idx]
            if nxt in ("=", "<", ">") or prev in ("<", ">", "-"):
                start = idx + 1
                continue
        positions.append(idx)
        start = idx + len(token)


def build_mutants():
    lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)
    mutants = []
    for lineno, line in enumerate(lines, 1):
        if not is_candidate_line(line):
            continue
        code = line[: code_end(line)]
        for token, replacement in RELATIONAL + LOGICAL:
            for pos in occurrences(code, token):
                mutated = line[:pos] + replacement + line[pos + len(token) :]
                mutants.append(
                    {
                        "line": lineno,
                        "operator": token,
                        "replacement": replacement,
                        "original": line.strip(),
                        "mutated": mutated.strip(),
                        "content": "".join(
                            lines[: lineno - 1] + [mutated] + lines[lineno:]
                        ),
                    }
                )
        if not any(occurrences(code, tok) for tok, _ in RELATIONAL + LOGICAL):
            match = NUMBER_RE.search(code)
            if match:
                value = int(match.group(1))
                replaced = line[: match.start()] + str(value + 1) + line[match.end() :]
                mutants.append(
                    {
                        "line": lineno,
                        "operator": "number",
                        "replacement": f"{value}+1",
                        "original": line.strip(),
                        "mutated": replaced.strip(),
                        "content": "".join(
                            lines[: lineno - 1] + [replaced] + lines[lineno:]
                        ),
                    }
                )
    return mutants


def match_equivalents(mutants):
    """把等价判定绑定到变异体；返回错误列表（未命中 / 多命中）。"""
    errors = []
    for (fragment, operator), reason in EQUIVALENT.items():
        hits = [
            m
            for m in mutants
            if m["operator"] == operator and fragment in m["original"]
        ]
        if len(hits) != 1:
            kind = (
                "未命中（代码已改，需重新评审）"
                if not hits
                else f"命中 {len(hits)} 个（片段不唯一）"
            )
            errors.append(f"等价判定 `{fragment}` / `{operator}`：{kind}")
            continue
        hits[0]["equivalent_reason"] = reason
    return errors


def run_mutant(mutant, index):
    OUT.mkdir(parents=True, exist_ok=True)
    src = OUT / f"gateway_log_{index}.c"
    binary = OUT / f"m{index}"
    src.write_text(mutant["content"], encoding="utf-8")
    compile_cmd = [
        cc(),
        "-std=c11",
        "-O0",
        "-g",
        "-I",
        str(ROOT / "src"),
        str(src),
        str(DRIVER),
        "-o",
        str(binary),
    ]
    built = subprocess.run(compile_cmd, capture_output=True, text=True)
    if built.returncode != 0:
        return "invalid"
    ran = subprocess.run([str(binary)], capture_output=True, text=True)
    return "killed" if ran.returncode != 0 else "survived"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="变异杀伤率下限，默认取 quality-gates.json",
    )
    parser.add_argument(
        "--max", type=int, default=0, help="最多跑多少个变异体（0 = 全部）"
    )
    args = parser.parse_args()

    config = json.loads((ROOT / "quality-gates.json").read_text(encoding="utf-8"))
    threshold = args.threshold
    if threshold is None:
        threshold = float(config.get("mutationScore", 0))

    mutants = build_mutants()
    errors = match_equivalents(mutants)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 2
    if args.max:
        mutants = mutants[: args.max]
    if not mutants:
        print("变异测试：未生成任何变异体（源码可能为空）", file=sys.stderr)
        return 2

    print(f"变异测试：共 {len(mutants)} 个变异体（工具链 {cc()}）")
    results = []
    for idx, mutant in enumerate(mutants, 1):
        outcome = run_mutant(mutant, idx)
        results.append({**mutant, "result": outcome})
        if idx % 10 == 0 or idx == len(mutants):
            print(f"  进度 {idx}/{len(mutants)}")

    valid = [r for r in results if r["result"] != "invalid"]
    for r in valid:
        reason = r.get("equivalent_reason")
        if reason:
            r["result"] = "equivalent"
            r["equivalent_reason"] = reason
    killed = [r for r in valid if r["result"] == "killed"]
    survived = [r for r in valid if r["result"] == "survived"]
    equivalent = [r for r in valid if r["result"] == "equivalent"]
    effective = len(valid) - len(equivalent)
    score = (len(killed) / effective * 100) if effective else 0.0
    status = "PASS" if score >= threshold else "FAIL"

    OUT.mkdir(parents=True, exist_ok=True)
    report_json = ROOT / "build" / "mutation-report.json"
    report_json.write_text(
        json.dumps(
            {
                "toolchain": cc(),
                "candidates": len(results),
                "valid": len(valid),
                "effective": effective,
                "killed": len(killed),
                "survived": len(survived),
                "equivalent": len(equivalent),
                "invalid": len(results) - len(valid),
                "score": round(score, 2),
                "threshold": threshold,
                "status": status,
                "survivors": [
                    {
                        "line": r["line"],
                        "operator": r["operator"],
                        "replacement": r["replacement"],
                        "code": r["mutated"],
                    }
                    for r in survived
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    lines = [
        "# 变异测试报告",
        "",
        f"- 变异候选：{len(results)}（有效 {len(valid)}，编译失败 {len(results) - len(valid)}）",
        f"- 等价变异体（人工判定，不计入分母）：{len(equivalent)}",
        f"- 计入判定：{effective}",
        f"- 被杀死：{len(killed)}",
        f"- 存活（真实盲区）：{len(survived)}",
        f"- 变异杀伤率：**{score:.2f}%**（阈值 {threshold:g}%，{status}）",
        "",
    ]
    if survived:
        lines += [
            "## 存活变异体（真实盲区，需补用例）",
            "",
            "| 行 | 算子 | 变异 | 代码 |",
            "|----|------|------|------|",
        ]
        for r in survived:
            code = r["mutated"].replace("|", "\\|")
            lines.append(
                f"| {r['line']} | `{r['operator']}` → `{r['replacement']}` | {code} |"
            )
        lines.append("")
    if equivalent:
        lines += [
            "## 等价变异体（已人工判定，不计入分母）",
            "",
            "| 行 | 算子 | 判定理由 |",
            "|----|------|----------|",
        ]
        for r in equivalent:
            lines.append(
                f"| {r['line']} | `{r['operator']}` | {r['equivalent_reason']} |"
            )
        lines.append("")
    lines += [
        "## 全部变异体",
        "",
        "| # | 行 | 算子 | 结果 |",
        "|---|----|------|------|",
    ]
    for idx, r in enumerate(results, 1):
        lines.append(
            f"| {idx} | {r['line']} | `{r['operator']}` → `{r['replacement']}` | {r['result']} |"
        )
    (ROOT / "build" / "mutation-report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    print(
        f"变异杀伤率 {score:.2f}%（killed {len(killed)} / valid {len(valid)}，"
        f"存活 {len(survived)}，等价 {len(equivalent)}，编译失败 {len(results) - len(valid)}）"
    )
    print("报告：build/mutation-report.md")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
