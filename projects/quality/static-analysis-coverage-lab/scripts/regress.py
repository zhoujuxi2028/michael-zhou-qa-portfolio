#!/usr/bin/env python3
"""版本化回归基线：按配置项保存版本快照，并与基线版本比对（QUAL-REQ-021）。

快照内容：静态问题、覆盖率、逐条用例结果、缺陷状态、源码指纹与源码提交、工具链。
回归判定（任一命中即失败）：
  1. 基线 PASS 的用例在当前版本 FAIL / 缺失 / 未执行
  2. 行 / 分支 / MC-DC 覆盖率低于基线
  3. 相对基线新增静态问题（只比对双方都启用的分析器）
  4. 基线已 Fixed 的缺陷状态回退（缺陷复发），或台账中缺失

用法：
  python3 scripts/regress.py snapshot --version v1.0      # 先跑 analyze.sh + cover.sh full
  python3 scripts/regress.py compare                      # 当前构建 vs 最新发布基线
  python3 scripts/regress.py compare --base v0.9 --current v1.0   # 比对两个已发布版本
  可选：--ci CI-01（默认第一个配置项）、--root <项目目录>（快照取自其他检出目录）

产出：releases/<配置项>/<版本>.json；compare 写 build/regression-report.md
退出码：0 无回归；1 存在回归；2 参数、产物缺失或配置项不一致
"""

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import facts  # noqa: E402

COVERAGE_LABELS = (("line", "行"), ("branch", "分支"), ("mcdc", "MC/DC"))
TC_PATTERN = re.compile(r'/\*\s*(TC-\d+)\s*\*/\s*expect_int\(\s*"([^"]+)"')


def tool_of(finding):
    """findings 标识第二段是规则 ID：clang 规则以 -W 开头，其余来自 cppcheck。"""
    parts = finding.split(" :: ")
    rule = parts[1].strip() if len(parts) > 1 else ""
    return "clang" if rule.startswith("-W") else "cppcheck"


def parse_test_results(driver_text, output):
    """按 driver.c 的 TC 注释把运行输出映射为 {TC: {name, result}}；未出现的记为 NOT RUN。"""
    cases = TC_PATTERN.findall(driver_text)
    names = sorted({name for _, name in cases}, key=len, reverse=True)
    status = {}
    for line in output.splitlines():
        for verdict in ("PASS", "FAIL"):
            if not line.startswith(verdict + " "):
                continue
            rest = line[len(verdict) + 1 :]
            for name in names:  # 最长匹配：避免 "risk score" 吞掉 "risk score value"
                if rest == name or rest.startswith(name + " "):
                    status[name] = verdict
                    break
    return {
        tc: {"name": name, "result": status.get(name, "NOT RUN")} for tc, name in cases
    }


def compare(base, current):
    """返回 {regressions, improvements, notes}；配置项不同直接拒绝比对。"""
    if base["configItem"] != current["configItem"]:
        raise ValueError(
            f"配置项不一致：基线 {base['configItem']}，当前 {current['configItem']}"
        )
    regressions, improvements, notes = [], [], []

    base_tests, cur_tests = base["tests"], current["tests"]
    for tc, info in sorted(base_tests.items()):
        cur = cur_tests.get(tc)
        if cur is None:
            if info["result"] == "PASS":
                regressions.append(f"用例 {tc}（{info['name']}）在当前版本缺失")
            continue
        if info["result"] == "PASS" and cur["result"] != "PASS":
            regressions.append(f"用例 {tc}（{info['name']}）PASS → {cur['result']}")
        elif info["result"] != "PASS" and cur["result"] == "PASS":
            improvements.append(f"用例 {tc}（{info['name']}）{info['result']} → PASS")
    for tc, info in sorted(cur_tests.items()):
        if tc in base_tests:
            continue
        if info["result"] == "PASS":
            improvements.append(f"新增用例 {tc}（{info['name']}）PASS")
        else:
            regressions.append(f"新增用例 {tc}（{info['name']}）{info['result']}")

    for key, label in COVERAGE_LABELS:
        before, after = base["coverage"][key], current["coverage"][key]
        if after < before - 1e-9:
            regressions.append(f"{label}覆盖 {before:.2f}% → {after:.2f}%")
        elif after > before + 1e-9:
            improvements.append(f"{label}覆盖 {before:.2f}% → {after:.2f}%")

    common = set(base["analyzers"]) & set(current["analyzers"])
    if set(base["analyzers"]) != set(current["analyzers"]):
        notes.append(
            f"分析器不一致：基线 {sorted(base['analyzers'])}，当前 {sorted(current['analyzers'])}；"
            f"只比对共同分析器 {sorted(common)} 的规则（cppcheck 缺失时其结果不参与判定）"
        )
    base_f = {f for f in base["findings"] if tool_of(f) in common}
    cur_f = {f for f in current["findings"] if tool_of(f) in common}
    regressions += [f"新增静态问题：{f}" for f in sorted(cur_f - base_f)]
    improvements += [f"消除静态问题：{f}" for f in sorted(base_f - cur_f)]

    base_d, cur_d = base["defects"], current["defects"]
    for d, status in sorted(base_d.items()):
        now = cur_d.get(d)
        if now is None:
            regressions.append(f"缺陷 {d} 在当前台账中缺失（台账行不得删除）")
        elif status == "Fixed" and now != "Fixed":
            regressions.append(f"缺陷 {d} Fixed → {now}（缺陷复发）")
        elif status != "Fixed" and now == "Fixed":
            improvements.append(f"缺陷 {d} {status} → Fixed")
        elif status != now:
            notes.append(f"缺陷 {d} 状态 {status} → {now}")
    for d in sorted(set(cur_d) - set(base_d)):
        notes.append(f"新登记缺陷 {d}（{cur_d[d]}）")

    return {"regressions": regressions, "improvements": improvements, "notes": notes}


# ---------- 快照 ----------


def load_config_item(root, ci_id):
    data = json.loads((root / "config-items.json").read_text(encoding="utf-8"))
    items = data["configItems"]
    if ci_id is None:
        return items[0]
    for item in items:
        if item["id"] == ci_id:
            return item
    raise SystemExit(f"未知配置项：{ci_id}（可选 {', '.join(i['id'] for i in items)}）")


def run_tests(binary):
    """运行插桩用例程序；覆盖率数据写到临时目录，不污染 build/ 下的 profraw。"""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, LLVM_PROFILE_FILE=str(pathlib.Path(tmp) / "r.profraw"))
        proc = subprocess.run(
            [str(binary)], capture_output=True, text=True, env=env, check=False
        )
    return proc.stdout


def first_line(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return (out.stdout or out.stderr).splitlines()[0].strip()
    except (FileNotFoundError, IndexError):
        return "unknown"


def take_snapshot(root, item, version):
    binary = root / item["testBinary"]
    cover = root / item["coverageReport"]
    findings = root / item["findings"]
    for path, hint in (
        (binary, "cover.sh full"),
        (cover, "cover.sh full"),
        (findings, "analyze.sh"),
    ):
        if not path.exists():
            raise FileNotFoundError(
                f"缺少 {path.relative_to(root)}，先跑 scripts/{hint}"
            )

    digest = hashlib.sha256()
    for rel in item["sources"] + [item["driver"]]:
        digest.update(rel.encode())
        digest.update((root / rel).read_bytes())

    driver_text = (root / item["driver"]).read_text(encoding="utf-8")
    analyzers = ["clang"] + (["cppcheck"] if shutil.which("cppcheck") else [])
    return {
        "configItem": item["id"],
        "version": version,
        "date": datetime.date.today().isoformat(),
        # 最后一次改动配置项源码 / 用例的提交：与分支、rebase、squash 无关，可在 main 上追溯
        "sourceCommit": first_line(
            ["git", "-C", str(root), "log", "-1", "--format=%h", "--"]
            + item["sources"]
            + [item["driver"]]
        ),
        "sourceDigest": digest.hexdigest(),
        "toolchain": first_line([os.environ.get("CC", "clang"), "--version"]),
        "analyzers": analyzers,
        "findings": sorted(facts.read_entries(findings)),
        "coverage": facts.coverage(cover),
        "tests": parse_test_results(driver_text, run_tests(binary)),
        "defects": facts.defect_statuses(root / item["defectRegister"]),
    }


def version_key(name):
    return tuple(int(n) for n in re.findall(r"\d+", name))


def release_path(item, version):
    return ROOT / "releases" / item["id"] / f"{version}.json"


def load_release(item, version):
    path = release_path(item, version)
    if not path.exists():
        raise FileNotFoundError(f"缺少发布基线 {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def latest_version(item):
    versions = [p.stem for p in (ROOT / "releases" / item["id"]).glob("*.json")]
    if not versions:
        raise FileNotFoundError(f"配置项 {item['id']} 尚无发布基线，先跑 snapshot")
    return max(versions, key=version_key)


def render_report(base, current, result):
    lines = [
        f"# 版本回归报告：{base['configItem']} {base['version']} → {current['version']}",
        "",
        "| 项 | 基线 | 当前 |",
        "|----|------|------|",
        f"| 版本 | {base['version']} | {current['version']} |",
        f"| 源码提交 | `{base.get('sourceCommit', '-')}` | `{current.get('sourceCommit', '-')}` |",
        f"| 源码指纹 | `{base.get('sourceDigest', '-')[:12]}` | `{current.get('sourceDigest', '-')[:12]}` |",
        f"| 工具链 | {base.get('toolchain', '-')} | {current.get('toolchain', '-')} |",
        f"| 用例数 | {len(base['tests'])} | {len(current['tests'])} |",
        "",
    ]
    for title, key in (
        ("回归（判定失败）", "regressions"),
        ("改进", "improvements"),
        ("说明", "notes"),
    ):
        lines += [f"## {title}（{len(result[key])}）", ""]
        lines += [f"- {entry}" for entry in result[key]] or ["- 无"]
        lines.append("")
    verdict = "FAIL" if result["regressions"] else "PASS"
    lines.append(f"**结论：REGRESSION {verdict}**")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    snap = sub.add_parser("snapshot", help="保存当前构建为发布基线")
    snap.add_argument("--version", required=True)
    snap.add_argument("--ci")
    snap.add_argument("--root", default=str(ROOT))
    cmp_ = sub.add_parser("compare", help="与发布基线比对")
    cmp_.add_argument("--ci")
    cmp_.add_argument("--base", help="基线版本，默认最新发布")
    cmp_.add_argument("--current", help="当前版本（已发布快照）；缺省取当前构建")
    args = parser.parse_args()

    item = load_config_item(ROOT, args.ci)
    try:
        if args.cmd == "snapshot":
            root = pathlib.Path(args.root).resolve()
            data = take_snapshot(root, item, args.version)
            out = release_path(item, args.version)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(
                f"快照 {item['id']} {args.version}：{len(data['tests'])} 条用例 / "
                f"{len(data['findings'])} 条静态问题 → {out.relative_to(ROOT)}"
            )
            return 0

        base = load_release(item, args.base or latest_version(item))
        if args.current:
            current = load_release(item, args.current)
        else:
            current = take_snapshot(ROOT, item, "当前构建")
        result = compare(base, current)
    except (FileNotFoundError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2

    report = ROOT / "build" / "regression-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(render_report(base, current, result), encoding="utf-8")
    print(f"== 版本回归：{item['id']} {base['version']} → {current['version']}")
    for title, key, mark in (
        ("回归", "regressions", "✗"),
        ("改进", "improvements", "+"),
        ("说明", "notes", "-"),
    ):
        for entry in result[key]:
            print(f"  {mark} {entry}")
    verdict = "FAIL" if result["regressions"] else "PASS"
    print(
        f"REGRESSION {verdict}（回归 {len(result['regressions'])} / 改进 "
        f"{len(result['improvements'])}）→ build/regression-report.md"
    )
    return 1 if result["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
