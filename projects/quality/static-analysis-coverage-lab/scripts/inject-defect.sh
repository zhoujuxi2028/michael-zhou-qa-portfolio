#!/usr/bin/env bash
# 缺陷注入演练：注入 → 门禁拦截 → 自动恢复
#
# 用法：
#   scripts/inject-defect.sh          # 完整演练，结束后恢复源码
#   scripts/inject-defect.sh --keep   # 保留注入状态（现场演示用），手动恢复
#
# 退出码：0 演练通过（拦截成功且恢复后门禁通过）；1 演练失败；2 前置条件不满足
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/src/gateway_log.c"
KEEP=0
[ "${1:-}" = "--keep" ] && KEEP=1

if [ ! -f "$SRC" ]; then
  echo "找不到被测源码：$SRC" >&2
  exit 2
fi

if [ -n "$(git -C "$ROOT" status --porcelain -- src tests scripts baseline quality-gates.json 2> /dev/null)" ]; then
  echo "工作区存在未提交改动，演练会污染状态。请先提交或 stash 后重试。" >&2
  exit 2
fi

BACKUP="$(mktemp)"
cp "$SRC" "$BACKUP"

restore() {
  if [ -f "$BACKUP" ]; then
    cp "$BACKUP" "$SRC"
    rm -f "$BACKUP"
  fi
}
cleanup() {
  if [ "$KEEP" -eq 0 ]; then
    restore
  fi
}
trap cleanup EXIT INT TERM

echo "== 1/3 注入缺陷"
cat >> "$SRC" <<'EOF'

/* 演练注入：常量窄化转换 + 缺失原型，用于验证门禁能拦截新增问题 */
int gw_injected_probe(void)
{
    char narrow = 300;
    return narrow;
}
EOF

echo "== 2/3 运行门禁（期望 FAIL）"
set +e
FAIL_OUTPUT="$(bash "$ROOT/scripts/gate.sh" 2>&1)"
FAIL_EXIT=$?
set -e
if [ "$FAIL_EXIT" -eq 0 ]; then
  echo "门禁未拦截注入缺陷，演练失败" >&2
  echo "$FAIL_OUTPUT" >&2
  exit 1
fi
if ! printf '%s' "$FAIL_OUTPUT" | grep -q -- "-Wconstant-conversion"; then
  echo "门禁失败了，但不是预期原因（未命中 -Wconstant-conversion）" >&2
  echo "$FAIL_OUTPUT" >&2
  exit 1
fi
printf '%s\n' "$FAIL_OUTPUT" | sed -n '1,8p'

if [ "$KEEP" -eq 1 ]; then
  echo
  echo "已保留注入状态（--keep）。恢复命令：git checkout -- src/gateway_log.c"
  exit 0
fi

echo "== 3/3 恢复源码并复验（期望 PASS）"
restore
if ! bash "$ROOT/scripts/gate.sh" > /dev/null 2>&1; then
  echo "恢复后门禁仍失败，请检查工作区" >&2
  exit 1
fi

echo
echo "INJECTION DRILL: PASS（注入被拦截，恢复后门禁通过）"
