#!/usr/bin/env bash
# 汇编视角看 MC/DC：输出 gw_classify 的汇编，对照源码三条件 && 的短路跳转
#
# 用法：scripts/asm-view.sh [--opt O0|O2] [--target <triple>]
#   --opt     优化级别，默认 O0（与 cover.sh 的覆盖率构建一致）
#   --target  目标三元组，如 aarch64-linux-gnu；默认本机
# 只编译 gw_classify 一个函数（不含头文件依赖），交叉目标无需 sysroot。
# 退出码：0 成功；2 参数或编译错误
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CC="${CC:-clang}"
OPT="O0"
TARGET=""

while [ $# -gt 0 ]; do
  case "$1" in
    --opt)
      OPT="${2:-}"
      shift 2
      ;;
    --target)
      TARGET="${2:-}"
      shift 2
      ;;
    -h | --help)
      sed -n '2,8p' "$0"
      exit 0
      ;;
    *)
      echo "未知参数：$1" >&2
      exit 2
      ;;
  esac
done

case "$OPT" in
  O0 | O1 | O2 | O3 | Os) ;;
  *)
    echo "--opt 只接受 O0 / O1 / O2 / O3 / Os" >&2
    exit 2
    ;;
esac

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

{
  echo 'typedef enum { GW_ALLOW = 0, GW_BLOCK = 1 } gw_verdict;'
  awk '/^gw_verdict gw_classify/,/^}/' "$ROOT/src/gateway_log.c"
} > "$TMP/classify.c"

grep -q 'gw_classify' "$TMP/classify.c" || {
  echo "未在 src/gateway_log.c 找到 gw_classify" >&2
  exit 2
}

if ! "$CC" ${TARGET:+--target="$TARGET"} -S "-$OPT" -o "$TMP/classify.s" "$TMP/classify.c"; then
  echo "编译失败（目标 ${TARGET:-本机}）" >&2
  exit 2
fi

echo "== gw_classify  -$OPT  目标 ${TARGET:-本机}（$("$CC" --version | head -1)）"
# 只保留函数体，去掉调试与 CFI 指令
awk '/^_?gw_classify:/,/\.cfi_endproc|^\.Lfunc_end/' "$TMP/classify.s" \
  | grep -v -E '\.cfi_|^\.Lfunc_end|^[[:space:]]*(##|//|;)|^\s*\.loc'

BRANCHES="$(awk '/^_?gw_classify:/,/\.cfi_endproc|^\.Lfunc_end/' "$TMP/classify.s" \
  | grep -c -E '^[[:space:]]+(j(le|l|g|ge|e|ne|a|b)|b\.(le|lt|gt|ge|eq|ne))[[:space:]]')"
echo "== 条件跳转指令数：${BRANCHES}"
