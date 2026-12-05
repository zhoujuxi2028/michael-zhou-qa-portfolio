#!/usr/bin/env python3
"""共享事实计算：覆盖率、基线、豁免、新增、用例数、缺陷处置。

供 gate.sh 与 report.sh 复用，保证门禁判定与报告数字同源。
"""

import argparse
import datetime
import json
import pathlib
import re
import sys


def read_entries(path):
    p = pathlib.Path(path)
    if not p.exists():
        return []
    return [
        line.strip()
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


DEFAULT_APPROVER_ROLES = ("研制方", "评审组", "委托方")


def load_waivers(path, approver_roles=DEFAULT_APPROVER_ROLES):
    """校验豁免：4 段齐全、批准角色合规（测评方不能批准，独立性要求）、未过期。"""
    entries = []
    errors = []
    for idx, line in enumerate(read_entries(path), 1):
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 4 or not all(parts):
            errors.append(
                f"第 {idx} 条：需要 4 段（规则 | 理由 | 批准角色/批准人 | 到期日）"
            )
            continue
        pattern, reason, approver, expiry = parts
        role, _, name = approver.partition("/")
        if not name.strip():
            errors.append(f"第 {idx} 条：批准人应写成「角色/姓名」，如「研制方/张工」")
            continue
        if role.strip() not in approver_roles:
            errors.append(
                f"第 {idx} 条：批准角色「{role.strip()}」不在允许范围"
                f"（{' / '.join(approver_roles)}）；测评方不能批准豁免，只能提出处理建议"
            )
            continue
        try:
            expiry_date = datetime.date.fromisoformat(expiry)
        except ValueError:
            errors.append(f"第 {idx} 条：到期日应为 YYYY-MM-DD")
            continue
        if expiry_date < datetime.date.today():
            errors.append(f"第 {idx} 条：豁免已于 {expiry} 过期")
            continue
        entries.append(
            {
                "pattern": pattern,
                "reason": reason,
                "approver": approver,
                "expiry": expiry,
            }
        )
    return entries, errors


def coverage(path):
    p = pathlib.Path(path)
    if not p.exists():
        return {"line": 0.0, "branch": 0.0, "mcdc": 0.0}
    data = json.loads(p.read_text(encoding="utf-8"))
    for entry in data.get("data", []):
        for item in entry.get("files", []):
            if item.get("filename", "").endswith("src/gateway_log.c"):
                summary = item["summary"]
                return {
                    "line": summary.get("lines", {}).get("percent", 0.0),
                    "branch": summary.get("branches", {}).get("percent", 0.0),
                    "mcdc": summary.get("mcdc", {}).get("percent", 0.0),
                }
    return {"line": 0.0, "branch": 0.0, "mcdc": 0.0}


DISPOSED = {"Fixed", "Accepted", "Risk Accepted"}


def read_defect_table(path):
    """读缺陷台账首张表：返回 (表头, DEF- 行)；按表头定位列，列顺序调整不影响解析。"""
    p = pathlib.Path(path)
    if not p.exists():
        return None, []
    header = None
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip().replace("*", "") for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif cells[0].startswith("DEF-"):
            rows.append(cells)
    return header, rows


def defect_statuses(path):
    """{缺陷 ID: 状态}，供版本回归比对缺陷复发。"""
    header, rows = read_defect_table(path)
    if not header or "状态" not in header:
        return {}
    idx = header.index("状态")
    return {r[0]: r[idx] for r in rows}


def defect_blockers(path):
    """退出准则 5：读缺陷台账首张表，状态不在 DISPOSED 内的缺陷即阻断。

    按表头定位「严重度」「状态」列，列顺序调整不影响解析。
    返回 (缺陷总数, 阻断描述列表)。
    """
    p = pathlib.Path(path)
    if not p.exists():
        return 0, [f"缺陷台账不存在：{p.name}"]
    header, rows = read_defect_table(p)
    if not header or "严重度" not in header or "状态" not in header:
        return 0, ["缺陷台账首张表缺少「严重度」或「状态」列"]
    sev_idx, status_idx = header.index("严重度"), header.index("状态")
    blockers = [
        f"{r[0]}（{r[sev_idx]}）状态 {r[status_idx]}：未处置"
        for r in rows
        if r[status_idx] not in DISPOSED
    ]
    return len(rows), blockers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", help="项目根目录")
    parser.add_argument("--full", default="build/coverage-full-report.json")
    parser.add_argument("--partial", default="build/coverage-partial-report.json")
    parser.add_argument(
        "--level", default="", help="门禁等级 A/B/C/D，默认取 quality-gates.json"
    )
    args = parser.parse_args()

    root = pathlib.Path(args.root).resolve()
    config = json.loads((root / "quality-gates.json").read_text(encoding="utf-8"))
    level = args.level or config.get("default", "B")
    if level not in config["levels"]:
        sys.exit(f"未知门禁等级：{level}（可选 {', '.join(config['levels'])}）")
    threshold = config["levels"][level]

    findings = read_entries(root / "build" / "findings.txt")
    baseline = set(read_entries(root / "baseline" / "findings.baseline"))
    waivers, waiver_errors = load_waivers(
        root / "baseline" / "waivers.txt",
        tuple(config.get("waiverApproverRoles", DEFAULT_APPROVER_ROLES)),
    )

    def is_waived(finding):
        return any(w["pattern"] in finding for w in waivers)

    candidates = [f for f in findings if f not in baseline]
    waived = [f for f in candidates if is_waived(f)]
    remaining = [f for f in candidates if not is_waived(f)]

    out = root / "build" / "new-findings.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(remaining) + ("\n" if remaining else ""), encoding="utf-8")

    driver = (root / "tests" / "driver.c").read_text(encoding="utf-8")
    tc_count = driver.count("/* TC-")

    defect_count, blockers = defect_blockers(
        root / "docs" / "qa" / "defects" / "register.md"
    )
    (root / "build" / "defect-blockers.txt").write_text(
        "\n".join(blockers) + ("\n" if blockers else ""), encoding="utf-8"
    )

    statuses = defect_statuses(root / "docs" / "qa" / "defects" / "register.md")
    rule_map = root / "baseline" / "rule-map.json"
    rule_map_count = (
        len(json.loads(rule_map.read_text(encoding="utf-8")).get("rules", {}))
        if rule_map.exists()
        else 0
    )
    releases = sorted(
        (p.stem for p in (root / "releases").glob("*/*.json")),
        key=lambda v: tuple(int(n) for n in re.findall(r"\d+", v)),
    )
    unit_tests = sum(
        len(re.findall(r"^\s+def test_", p.read_text(encoding="utf-8"), re.M))
        for p in (root / "tests").glob("test_*.py")
    )

    full = coverage(root / args.full)
    partial = coverage(root / args.partial)

    gate_pass = (
        not waiver_errors
        and not remaining
        and not blockers
        and full["line"] >= threshold["line"]
        and full["branch"] >= threshold["branch"]
        and full["mcdc"] >= threshold["mcdc"]
    )

    for error in waiver_errors:
        print(f"豁免校验失败：{error}", file=sys.stderr)

    values = {
        "LEVEL": level,
        "TH_LINE": threshold["line"],
        "TH_BRANCH": threshold["branch"],
        "TH_MCDC": threshold["mcdc"],
        "COVER_LINE": f"{full['line']:.2f}",
        "COVER_BRANCH": f"{full['branch']:.2f}",
        "COVER_MCDC": f"{full['mcdc']:.2f}",
        "PARTIAL_LINE": f"{partial['line']:.2f}",
        "PARTIAL_BRANCH": f"{partial['branch']:.2f}",
        "PARTIAL_MCDC": f"{partial['mcdc']:.2f}",
        "FINDINGS_COUNT": len(findings),
        "BASELINE_COUNT": len(baseline),
        "WAIVER_COUNT": len(waivers),
        "WAIVED_COUNT": len(waived),
        "WAIVER_ERRORS": len(waiver_errors),
        "NEW_COUNT": len(remaining),
        "TC_COUNT": tc_count,
        "DEFECT_COUNT": defect_count,
        "DEFECT_BLOCKERS": len(blockers),
        "DEFECT_FIXED": sum(1 for v in statuses.values() if v == "Fixed"),
        "DEFECT_ACCEPTED": sum(1 for v in statuses.values() if v == "Accepted"),
        "DEFECT_RISK_ACCEPTED": sum(
            1 for v in statuses.values() if v == "Risk Accepted"
        ),
        "RULE_MAP_COUNT": rule_map_count,
        "RELEASES": ",".join(releases) or "-",
        "UNIT_TEST_COUNT": unit_tests,
        "GATE_PASS": 1 if gate_pass else 0,
    }
    for key, value in values.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
