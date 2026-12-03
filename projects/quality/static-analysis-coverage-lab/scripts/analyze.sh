#!/usr/bin/env bash
# 静态分析：编译器严格告警 + cppcheck（可选），归一化为可对比的 findings 清单
#
# 用法：scripts/analyze.sh [src_dir]
# 输出：build/findings.txt（稳定标识，供 gate.sh 与 baseline 比对）
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="${1:-$ROOT/src}"
OUT="$ROOT/build"
CC="${CC:-clang}"
mkdir -p "$OUT"

WARN_FLAGS=(
  -std=c11 -Wall -Wextra -Wpedantic
  -Wconversion -Wsign-conversion -Wshadow -Wcast-qual
  -Wshift-sign-overflow -Wstrict-prototypes -Wmissing-prototypes
  -Wformat=2 -Wundef
)

echo "== 1/3 编译器严格告警 ($("$CC" --version | head -1))"
: > "$OUT/compiler.txt"
while IFS= read -r -d '' f; do
  "$CC" "${WARN_FLAGS[@]}" -I "$ROOT/src" -fsyntax-only "$f" 2>> "$OUT/compiler.txt" || true
done < <(find "$SRC" -name '*.c' -print0)

grep -E "warning:" "$OUT/compiler.txt" > "$OUT/compiler-warnings.txt" || true

echo "== 2/3 cppcheck"
if command -v cppcheck > /dev/null 2>&1; then
  cppcheck --enable=warning,style,portability --std=c11 --quiet \
    --template='{file}:{line}: [{severity}/{id}] {message}' \
    "$SRC" 2> "$OUT/cppcheck.txt" || true
  grep -E "\[(error|warning|style|portability)/" "$OUT/cppcheck.txt" > "$OUT/cppcheck-findings.txt" || true
else
  : > "$OUT/cppcheck-findings.txt"
  echo "   跳过：未安装 cppcheck（brew install cppcheck 或 CI 镜像预装）"
fi

echo "== 3/3 归一化 + 带行号清单"
# 带行号清单：供 SARIF 导出（归一化后的 findings.txt 主动去掉行号，不适合定位）
{
  sed -nE 's#^([^:]+):([0-9]+):([0-9]+): warning: (.*) \[(-W[a-z0-9-]+)\]$#\1\t\2\t\3\t\5\t\4#p' "$OUT/compiler-warnings.txt"
  sed -nE 's#^([^:]+):([0-9]+): \[([a-z]+)/([a-zA-Z]+)\] (.*)$#\1\t\2\t1\t\4\t\5#p' "$OUT/cppcheck-findings.txt"
} | sed "s#$ROOT/##g" | sort -u > "$OUT/findings-located.tsv"

# 归一化：文件 + 规则 ID + 消息摘要（去掉行号列号与平台括号说明，避免误报）
# - 去掉行号/列号：行漂移不误报
# - 去掉 "aka '...'"：抹平 macOS/Linux 类型别名差异（如 size_t aka unsigned long）
# - 保留变量名/类型名：同文件同规则的新实例仍可识别
{
  sed -nE 's#^([^:]+):[0-9]+:[0-9]+: warning: (.*) \[(-W[a-z0-9-]+)\]$#\1 :: \3 :: \2#p' "$OUT/compiler-warnings.txt"
  sed -nE 's#^([^:]+):[0-9]+: \[[a-z]+/([a-zA-Z]+)\] (.*)$#\1 :: \2 :: \3#p' "$OUT/cppcheck-findings.txt"
} \
  | sed -E "s/\(aka '[^']*'\)//g" \
  | sed -E 's/[[:space:]]+/ /g; s/[[:space:]]+$//; s/^ //' \
  | sed "s#$ROOT/##g" \
  | sort -u > "$OUT/findings.txt"

echo
echo "静态问题（归一化后共 $(wc -l < "$OUT/findings.txt" | tr -d ' ') 条）："
sed 's/^/  - /' "$OUT/findings.txt"
echo
echo "明细：build/compiler-warnings.txt / build/cppcheck-findings.txt"
echo "带行号清单：build/findings-located.tsv（供 scripts/sarif.py 导出 SARIF）"
