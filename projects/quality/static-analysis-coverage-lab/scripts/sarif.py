#!/usr/bin/env python3
"""把带行号的静态分析结果导出为 SARIF 2.1.0，供 GitHub Code Scanning / SonarQube 等消费。

为什么需要它：归一化后的 findings.txt 去掉了行号（为了基线稳定），但 SARIF 必须
能定位到行列；因此 analyze.sh 额外产出 build/findings-located.tsv，本脚本负责转换。

用法：
  python3 scripts/sarif.py                       # 默认读 build/findings-located.tsv
  python3 scripts/sarif.py --input <tsv> --output <sarif>

产出：build/findings.sarif
规则映射：baseline/rule-map.json 为每条规则附 CWE / CERT / MISRA 标签；
  基线与豁免中的规则必须全部有映射，且 docs/qa/rule-mapping.md 与之一致，否则退出码 2。
退出码：0 成功（无问题时也输出合法 SARIF）；2 输入缺失、格式错误或规则映射不完整
"""

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL_NAME = "static-analysis-coverage-lab"
TOOL_INFO = "https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio"
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def repo_root():
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        return pathlib.Path(out.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ROOT


NOTE_RULES = {"unreadVariable", "unusedVariable", "unusedFunction"}
RULE_MAP = "baseline/rule-map.json"
RULE_DOC = "docs/qa/rule-mapping.md"


def load_rule_map(root=ROOT):
    path = root / RULE_MAP
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("rules", {})


def governed_rules(root=ROOT):
    """基线与豁免里出现的规则 ID：这些规则已被评审接受，必须能说清对应哪条编码规则。"""
    rules = set()
    for name in ("baseline/findings.baseline", "baseline/waivers.txt"):
        path = root / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                parts = line.split(" :: ")
                if len(parts) >= 2:
                    rules.add(parts[1].strip())
    return rules


def check_rule_map(rule_map, root=ROOT):
    """返回问题列表：受治理规则缺映射；人读文档缺规则或 CWE（防止两份数据漂移）。"""
    problems = [
        f"规则 {rule} 出现在基线 / 豁免中，但 {RULE_MAP} 没有映射"
        for rule in sorted(governed_rules(root) - set(rule_map))
    ]
    doc_path = root / RULE_DOC
    doc_lines = (
        doc_path.read_text(encoding="utf-8").splitlines() if doc_path.exists() else []
    )
    for rule, info in sorted(rule_map.items()):
        rows = [ln for ln in doc_lines if ln.startswith("|") and f"`{rule}`" in ln]
        if not rows:
            problems.append(f"{RULE_DOC} 缺少规则 {rule}")
            continue
        for cwe in info.get("cwe", []):
            if cwe not in rows[0]:
                problems.append(f"{RULE_DOC} 中规则 {rule} 缺少 {cwe}")
    return problems


def rule_properties(info):
    tags = [f"external/cwe/{c.lower()}" for c in info.get("cwe", [])]
    props = {"tags": tags, "cert": info.get("cert", [])}
    misra = info.get("misra")
    if misra:
        props["misra"] = misra["id"] + (
            "" if misra.get("verified") else "（待核对原文）"
        )
    props["gjb8114"] = info.get("gjb8114", "待对照标准原文")
    return props


def level_for(rule):
    """「未使用」类归为 note（clang -Wunused*、cppcheck unreadVariable / unused*），其余 warning。

    findings-located.tsv 不携带 cppcheck 的 severity 字段，因此按规则 ID 映射。
    """
    return (
        "note"
        if rule.lower().startswith("-wunused") or rule in NOTE_RULES
        else "warning"
    )


def parse_tsv(path):
    entries = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 5:
            raise ValueError(f"第 {idx} 行不是 5 列（文件/行/列/规则/消息）：{line}")
        path_str, line_no, col_no, rule, message = parts
        entries.append(
            {
                "file": path_str,
                "line": int(line_no),
                "column": int(col_no),
                "rule": rule,
                "message": message,
            }
        )
    return entries


def build_sarif(entries, root, rule_map=None):
    rule_map = rule_map or {}
    rules = {}
    results = []
    for entry in entries:
        rule_id = entry["rule"]
        if rule_id not in rules:
            info = rule_map.get(rule_id)
            rule = {
                "id": rule_id,
                "name": rule_id.lstrip("-"),
                "shortDescription": {
                    "text": info["title"] if info else f"静态分析规则 {rule_id}"
                },
                "helpUri": f"{TOOL_INFO}#规则集",
            }
            if info:
                rule["properties"] = rule_properties(info)
            rules[rule_id] = rule
        # findings 里的路径相对项目目录；Code Scanning 按仓库根解析 URI，
        # 必须换算成相对仓库根的路径，否则告警无法跳转到源码
        uri = entry["file"]
        absolute = (ROOT / uri).resolve()
        if absolute.exists():
            try:
                uri = absolute.relative_to(pathlib.Path(root).resolve()).as_posix()
            except ValueError:
                pass
        results.append(
            {
                "ruleId": rule_id,
                "level": level_for(rule_id),
                "message": {"text": entry["message"]},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {
                                "startLine": entry["line"],
                                "startColumn": entry["column"],
                            },
                        }
                    }
                ],
            }
        )
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "informationUri": TOOL_INFO,
                        "rules": list(rules.values()),
                    }
                },
                "results": results,
            }
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="build/findings-located.tsv")
    parser.add_argument("--output", default="build/findings.sarif")
    args = parser.parse_args()

    src = ROOT / args.input
    if not src.exists():
        print(f"缺少输入 {args.input}，先跑 scripts/analyze.sh", file=sys.stderr)
        return 2
    try:
        entries = parse_tsv(src)
    except ValueError as exc:
        print(f"解析失败：{exc}", file=sys.stderr)
        return 2

    rule_map = load_rule_map()
    problems = check_rule_map(rule_map)
    if problems:
        for problem in problems:
            print(f"规则映射不完整：{problem}", file=sys.stderr)
        return 2
    unmapped = sorted({e["rule"] for e in entries} - set(rule_map))
    for rule in unmapped:
        print(f"提示：规则 {rule} 未映射（新增问题，评审时补映射）", file=sys.stderr)

    sarif = build_sarif(entries, repo_root(), rule_map)
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(sarif, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # 自检：必须能被重新解析，且 results 数量与输入一致
    reloaded = json.loads(out.read_text(encoding="utf-8"))
    assert reloaded["version"] == "2.1.0"
    assert len(reloaded["runs"][0]["results"]) == len(entries)

    rules = reloaded["runs"][0]["tool"]["driver"]["rules"]
    mapped = sum(1 for r in rules if "properties" in r)
    print(
        f"SARIF 导出：{len(entries)} 条问题 / {len(rules)} 条规则"
        f"（{mapped} 条已映射 CWE）→ {args.output}"
    )
    print(f"schema: {SARIF_SCHEMA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
