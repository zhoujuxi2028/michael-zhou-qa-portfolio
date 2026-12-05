#!/usr/bin/env bash
# 报告事实区块：从构建产物生成/校验报告与 README 中的数字，防止手写漂移
#
# 用法：
#   scripts/report.sh            # 重写报告 AUTO:facts 区块与 README AUTO:readme 区块
#   scripts/report.sh --check    # 只校验两处，任一不一致退出 1（CI 用）
#   scripts/report.sh --level A  # 指定门禁等级（默认取 quality-gates.json）
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPORT="$ROOT/docs/qa/reports/static-coverage-report.md"
README="$ROOT/README.md"
MODE="write"
LEVEL=""

while [ $# -gt 0 ]; do
  case "$1" in
    --check)
      MODE="check"
      shift
      ;;
    --level)
      LEVEL="${2:-}"
      shift 2
      ;;
    -h | --help)
      sed -n '2,9p' "$0"
      exit 0
      ;;
    *)
      echo "未知参数：$1" >&2
      exit 2
      ;;
  esac
done

[ -f "$REPORT" ] || {
  echo "报告不存在：$REPORT" >&2
  exit 2
}
for artifact in build/findings.txt build/coverage-full-report.json build/coverage-partial-report.json; do
  [ -f "$ROOT/$artifact" ] || {
    echo "缺少产物 $artifact，请先运行 scripts/gate.sh 与 scripts/cover.sh partial" >&2
    exit 2
  }
done

FACTS="$(python3 "$ROOT/scripts/lib/facts.py" "$ROOT" ${LEVEL:+--level "$LEVEL"})" || exit 2
eval "$FACTS"

case "$LEVEL" in
  '' | A | B | C | D) ;;
  *)
    echo "未知门禁等级：$LEVEL" >&2
    exit 2
    ;;
esac

GATE_TEXT="PASS"
[ "$GATE_PASS" -eq 1 ] || GATE_TEXT="FAIL"

BLOCK="$(cat <<EOF
<!-- AUTO:facts -->
> 本节由 \`scripts/report.sh\` 从构建产物生成，请勿手改；漂移会被 CI 拦截。

| 指标 | 值 |
|------|----|
| 用例数（TC-001 ~ TC-0${TC_COUNT}） | ${TC_COUNT} |
| 基线接受条目 | ${BASELINE_COUNT} |
| 豁免条目 | ${WAIVER_COUNT} |
| 新增（基线 + 豁免之外） | ${NEW_COUNT} |
| 门禁等级 / 阈值（行 / 分支 / MC-DC） | ${LEVEL} / ${TH_LINE}% / ${TH_BRANCH}% / ${TH_MCDC}% |
| 门禁结论 | ${GATE_TEXT} |
| full 覆盖率（行 / 分支 / MC-DC） | ${COVER_LINE}% / ${COVER_BRANCH}% / ${COVER_MCDC}% |
| partial 覆盖率（行 / 分支 / MC-DC） | ${PARTIAL_LINE}% / ${PARTIAL_BRANCH}% / ${PARTIAL_MCDC}% |
| 生成方式 | \`bash scripts/report.sh\` |
<!-- /AUTO:facts -->
EOF
)"

BLOCK="$BLOCK" python3 - "$REPORT" "$MODE" <<'PY'
import difflib
import os
import re
import sys

path, mode = sys.argv[1], sys.argv[2]
block = os.environ["BLOCK"].rstrip() + "\n"
text = open(path, encoding="utf-8").read()

pattern = re.compile(r"<!-- AUTO:facts -->.*?<!-- /AUTO:facts -->\n?", re.S)
match = pattern.search(text)
if not match:
    sys.exit("报告缺少 <!-- AUTO:facts --> ... <!-- /AUTO:facts --> 标记")

current = match.group(0)
updated = pattern.sub(lambda _: block, text, count=1)

if mode == "check":
    if current == block:
        print("报告事实区块与产物一致")
        sys.exit(0)
    diff = difflib.unified_diff(
        current.splitlines(),
        block.splitlines(),
        fromfile="报告中的区块",
        tofile="产物计算值",
        lineterm="",
    )
    print("\n".join(diff))
    sys.exit("报告事实区块已过期：请运行 bash scripts/report.sh")

open(path, "w", encoding="utf-8").write(updated)
print("报告事实区块已更新")
PY
REPORT_RC=$?

# README「当前结果」区块（QUAL-REQ-022）：facts 以环境变量传入，与报告同源
README_ARGS=("$README")
[ "$MODE" = "check" ] && README_ARGS+=(--check)
# shellcheck disable=SC2046 # FACTS 为 KEY=VALUE 行，按行拆分作为 env 参数
env $(printf '%s\n' "$FACTS") python3 "$ROOT/scripts/lib/readme_facts.py" "${README_ARGS[@]}"
README_RC=$?

[ "$REPORT_RC" -eq 0 ] && [ "$README_RC" -eq 0 ] && exit 0
[ "$REPORT_RC" -eq 2 ] || [ "$README_RC" -eq 2 ] && exit 2
exit 1
