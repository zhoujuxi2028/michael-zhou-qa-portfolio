#!/usr/bin/env bash
# 质量门禁：分级阈值 + 基线/豁免治理 + 增量覆盖率 + 缺陷处置
#
# 用法：scripts/gate.sh [--level A|B|C|D] [--coverage-report <json>]
#   --level            覆盖 quality-gates.json 的默认等级
#   --coverage-report  用指定覆盖率产物判定（如 partial，用于验证阈值生效）
# 退出码：0 通过；1 门禁失败；2 环境或参数错误
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LEVEL=""
COVER_REPORT=""

while [ $# -gt 0 ]; do
  case "$1" in
    --level)
      LEVEL="${2:-}"
      shift 2
      ;;
    --coverage-report)
      COVER_REPORT="${2:-}"
      shift 2
      ;;
    -h | --help)
      sed -n '2,10p' "$0"
      exit 0
      ;;
    *)
      echo "未知参数：$1" >&2
      exit 2
      ;;
  esac
done

if [ -z "$LEVEL" ]; then
  LEVEL="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["default"])' \
    "$ROOT/quality-gates.json")" || exit 2
fi

DIFF_TH="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("diffCoverage", 80))' \
  "$ROOT/quality-gates.json")" || exit 2

mkdir -p "$ROOT/build"

echo "== 准备：静态分析与覆盖率产物"
bash "$ROOT/scripts/analyze.sh" > /dev/null || true
if [ -n "$COVER_REPORT" ]; then
  [ -f "$COVER_REPORT" ] || {
    echo "覆盖率产物不存在：$COVER_REPORT" >&2
    exit 2
  }
  echo "   使用指定产物：${COVER_REPORT#"$ROOT/"}"
else
  bash "$ROOT/scripts/cover.sh" full > /dev/null || exit 2
fi

FACTS="$(python3 "$ROOT/scripts/lib/facts.py" "$ROOT" --level "$LEVEL" \
  ${COVER_REPORT:+--full "$COVER_REPORT"} 2> "$ROOT/build/waiver-errors.txt")"
FACTS_EXIT=$?
if [ "$FACTS_EXIT" -ne 0 ]; then
  cat "$ROOT/build/waiver-errors.txt" >&2
  echo "事实计算失败（等级参数或产物异常）" >&2
  exit 2
fi
eval "$FACTS"

if [ "$WAIVER_ERRORS" -gt 0 ]; then
  echo "== 门禁 1/5：豁免治理"
  sed 's/^/  ✗ /' "$ROOT/build/waiver-errors.txt"
  echo "  - 豁免清单不可信，跳过门禁 2~5"
  echo
  echo "失败的门禁：1/5"
  echo "GATE FAIL（等级 ${LEVEL}）"
  exit 1
fi

echo "== 门禁 1/5：豁免治理"
echo "  ✓ 豁免条目 ${WAIVER_COUNT} 条，格式与期限合法"

echo "== 门禁 2/5：新增静态问题"
if [ "$NEW_COUNT" -gt 0 ]; then
  echo "  ✗ 新增 ${NEW_COUNT} 条（基线 ${BASELINE_COUNT} 条，豁免命中 ${WAIVED_COUNT} 条）"
  sed 's/^/    + /' "$ROOT/build/new-findings.txt"
  STATIC_FAIL=1
else
  echo "  ✓ 新增 0 条（基线 ${BASELINE_COUNT} 条，豁免命中 ${WAIVED_COUNT} 条）"
  STATIC_FAIL=0
fi

echo "== 门禁 3/5：覆盖率（等级 ${LEVEL}：行 ≥ ${TH_LINE}% / 分支 ≥ ${TH_BRANCH}% / MC-DC ≥ ${TH_MCDC}%）"
COVER_FAIL=0
for pair in "行:$COVER_LINE:$TH_LINE" "分支:$COVER_BRANCH:$TH_BRANCH" "MC/DC:$COVER_MCDC:$TH_MCDC"; do
  name="${pair%%:*}"
  rest="${pair#*:}"
  actual="${rest%%:*}"
  required="${rest##*:}"
  if awk -v a="$actual" -v r="$required" 'BEGIN { exit !(a + 0 >= r + 0) }'; then
    echo "  ✓ ${name}覆盖：${actual}% ≥ ${required}%"
  else
    echo "  ✗ ${name}覆盖：${actual}% < ${required}%"
    COVER_FAIL=1
  fi
done

echo "== 门禁 4/5：增量覆盖率（改动行覆盖 ≥ ${DIFF_TH}%）"
DIFF_FAIL=0
if [ -n "$COVER_REPORT" ]; then
  echo "  - 跳过（--coverage-report 模式只校验覆盖率阈值）"
elif python3 "$ROOT/scripts/diff-cover.py" --threshold "$DIFF_TH"; then
  :
else
  DIFF_FAIL=1
fi

echo "== 门禁 5/5：缺陷处置（无 Open 的 P1；其余须 Fixed / Accepted / Risk Accepted）"
DEFECT_FAIL=0
if [ "$DEFECT_BLOCKERS" -gt 0 ]; then
  echo "  ✗ 未处置 ${DEFECT_BLOCKERS} 条（台账共 ${DEFECT_COUNT} 条）"
  sed 's/^/    - /' "$ROOT/build/defect-blockers.txt"
  DEFECT_FAIL=1
else
  echo "  ✓ 台账 ${DEFECT_COUNT} 条全部已处置"
fi

if [ "$STATIC_FAIL" -eq 0 ] && [ "$COVER_FAIL" -eq 0 ] && [ "$DIFF_FAIL" -eq 0 ] && [ "$DEFECT_FAIL" -eq 0 ]; then
  echo
  echo "GATE PASS（等级 ${LEVEL}）"
  exit 0
fi

# 机器可读的失败汇总：inject-defect.sh 据此断言「恰好是预期的门禁失败」
FAILED=""
[ "$STATIC_FAIL" -eq 1 ] && FAILED="$FAILED 2/5"
[ "$COVER_FAIL" -eq 1 ] && FAILED="$FAILED 3/5"
[ "$DIFF_FAIL" -eq 1 ] && FAILED="$FAILED 4/5"
[ "$DEFECT_FAIL" -eq 1 ] && FAILED="$FAILED 5/5"

echo
echo "失败的门禁：${FAILED# }"
echo "GATE FAIL（等级 ${LEVEL}）"
exit 1
