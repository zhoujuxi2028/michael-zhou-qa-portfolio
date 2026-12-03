#!/usr/bin/env bash
# 覆盖率：语句 / 分支 / MC/DC（clang source-based coverage）
#
# 用法：scripts/cover.sh [full|partial]
#   full    —— 达标用例集
#   partial —— 故意缺用例，用于演示未覆盖分析与缺口
# 输出：build/coverage-<mode>-summary.txt / -detail.txt / -report.json
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-full}"
OUT="$ROOT/build"
CC="${CC:-clang}"

LLVM_COV="$(command -v llvm-cov || xcrun --find llvm-cov 2> /dev/null || true)"
LLVM_PROFDATA="$(command -v llvm-profdata || xcrun --find llvm-profdata 2> /dev/null || true)"
if [ -z "$LLVM_COV" ] || [ -z "$LLVM_PROFDATA" ]; then
  echo "缺少 llvm-cov / llvm-profdata（macOS: xcode-select --install；Debian: apt install llvm）" >&2
  exit 2
fi

mkdir -p "$OUT"
BIN="$OUT/gw_test"

case "$MODE" in
  full | partial) ;;
  *)
    echo "未知模式：${MODE}（可选 full | partial）" >&2
    exit 2
    ;;
esac

echo "== 构建（$($CC --version | head -1)）"
if ! "$CC" -std=c11 -O0 -g \
  -fprofile-instr-generate -fcoverage-mapping -fcoverage-mcdc \
  -I "$ROOT/src" \
  "$ROOT/src"/*.c "$ROOT/tests/driver.c" \
  -o "$BIN" 2> "$OUT/build-warnings.txt"; then
  echo "构建失败：" >&2
  cat "$OUT/build-warnings.txt" >&2
  exit 1
fi
if [ -s "$OUT/build-warnings.txt" ]; then
  echo "   构建告警 $(grep -c 'warning:' "$OUT/build-warnings.txt" | tr -d ' ') 条（明细：build/build-warnings.txt）"
fi

echo "== 执行用例（mode=${MODE}）"
rm -f "$OUT/gw.profraw"
if [ "$MODE" = "partial" ]; then
  LLVM_PROFILE_FILE="$OUT/gw.profraw" "$BIN" --partial
else
  LLVM_PROFILE_FILE="$OUT/gw.profraw" "$BIN"
fi

echo "== 生成报告"
"$LLVM_PROFDATA" merge -sparse "$OUT/gw.profraw" -o "$OUT/gw.profdata"

"$LLVM_COV" report "$BIN" -instr-profile="$OUT/gw.profdata" \
  --ignore-filename-regex='tests/' \
  --show-mcdc-summary > "$OUT/coverage-$MODE-summary.txt"
"$LLVM_COV" show "$BIN" -instr-profile="$OUT/gw.profdata" --show-mcdc \
  --ignore-filename-regex='tests/' \
  > "$OUT/coverage-$MODE-detail.txt"
"$LLVM_COV" export "$BIN" -instr-profile="$OUT/gw.profdata" --summary-only \
  --ignore-filename-regex='tests/' \
  > "$OUT/coverage-$MODE-report.json"
# 逐行命中（lcov 格式）：供增量覆盖率（scripts/diff-cover.py）判断新增行是否被覆盖
"$LLVM_COV" export "$BIN" -instr-profile="$OUT/gw.profdata" -format=lcov \
  --ignore-filename-regex='tests/' \
  > "$OUT/coverage-$MODE.lcov"

echo
cat "$OUT/coverage-$MODE-summary.txt"
echo
echo "明细：build/coverage-$MODE-detail.txt（含每条条件/分支的命中情况）"
echo "逐行命中：build/coverage-$MODE.lcov"
