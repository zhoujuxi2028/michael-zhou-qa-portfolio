#!/usr/bin/env bash
# 缺陷注入演练（门禁自测）：每道门禁各注入一次 → 断言「恰好是预期的门禁失败」→ 自动恢复
#
# 用法：
#   scripts/inject-defect.sh                      # 跑全部场景，结束后恢复
#   scripts/inject-defect.sh --scenario static    # 只跑一个场景
#   scripts/inject-defect.sh --scenario static --keep   # 保留注入状态（现场演示用）
#
# 场景（等级 / 注入 / 期望失败的门禁）：
#   waiver   B  豁免到期日改为过去           -> 1/5
#   approver B  豁免批准角色改为测评方       -> 1/5（独立性：测评方不能批准豁免）
#   static   B  已覆盖的行旁加常量窄化转换   -> 2/5（不影响覆盖率，故 3/5、4/5 必须通过）
#   diff     B  加一条走不到的分支           -> 4/5（全局覆盖率仍 ≥ 95%，只有增量覆盖率能拦）
#   coverage A  同上，等级 A 阈值 100%       -> 3/5 4/5
#   defect   B  台账 DEF-005 改回 Open       -> 5/5
#
# 只断言「失败了」不够：环境坏了也会失败。这里比对 gate.sh 输出的「失败的门禁」集合，
# 多一道或少一道都算演练失败。
#
# 退出码：0 演练通过；1 演练失败；2 前置条件或参数错误
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="src/gateway_log.c"
WAIVERS="baseline/waivers.txt"
REGISTER="docs/qa/defects/register.md"
ALL_SCENARIOS="waiver approver static diff coverage defect"
SCENARIOS="$ALL_SCENARIOS"
KEEP=0

while [ $# -gt 0 ]; do
  case "$1" in
    --scenario)
      SCENARIOS="${2:-}"
      shift 2
      ;;
    --keep)
      KEEP=1
      shift
      ;;
    -h | --help)
      sed -n '2,19p' "$0"
      exit 0
      ;;
    *)
      echo "未知参数：$1" >&2
      exit 2
      ;;
  esac
done

for s in $SCENARIOS; do
  case " $ALL_SCENARIOS " in
    *" $s "*) ;;
    *)
      echo "未知场景：$s（可用：$ALL_SCENARIOS）" >&2
      exit 2
      ;;
  esac
done
if [ "$KEEP" -eq 1 ] && [ "$(echo "$SCENARIOS" | wc -w)" -ne 1 ]; then
  echo "--keep 只能配合单个 --scenario 使用" >&2
  exit 2
fi

if [ -n "$(git -C "$ROOT" status --porcelain -- src tests scripts baseline quality-gates.json docs/qa/defects 2> /dev/null)" ]; then
  echo "工作区存在未提交改动，演练会污染状态。请先提交或 stash 后重试。" >&2
  exit 2
fi

BACKUP="$(mktemp -d)"
for f in "$SRC" "$WAIVERS" "$REGISTER"; do
  mkdir -p "$BACKUP/$(dirname "$f")"
  cp "$ROOT/$f" "$BACKUP/$f"
done

restore() {
  for f in "$SRC" "$WAIVERS" "$REGISTER"; do
    cp "$BACKUP/$f" "$ROOT/$f"
  done
}
cleanup() {
  [ "$KEEP" -eq 0 ] && restore
  rm -rf "$BACKUP"
}
trap cleanup EXIT INT TERM

# 在 gw_clamp_score 的 `if (score < 0) {` 前插入一段代码（该函数已被用例覆盖）
insert_in_clamp() {
  SNIPPET="$1" python3 - "$ROOT/$SRC" << 'PY'
import os, sys
path = sys.argv[1]
text = open(path, encoding="utf-8").read()
anchor = "    if (score < 0) {\n"
if text.count(anchor) != 1:
    sys.exit("注入锚点 `if (score < 0) {` 不唯一或不存在，需同步更新演练脚本")
open(path, "w", encoding="utf-8").write(text.replace(anchor, os.environ["SNIPPET"] + anchor))
PY
}

# 用 Python 做替换：sed -i 在 macOS / Linux 行为不一致
replace_once() {
  python3 - "$ROOT/$1" "$2" "$3" << 'PY'
import sys
path, old, new = sys.argv[1:4]
text = open(path, encoding="utf-8").read()
if text.count(old) != 1:
    sys.exit(f"注入锚点 {old!r} 在 {path} 中不唯一或不存在，需同步更新演练脚本")
open(path, "w", encoding="utf-8").write(text.replace(old, new))
PY
}

inject() {
  case "$1" in
    waiver) replace_once "$WAIVERS" "左移溢出 | 研制方/演示代表 | 2027-06-30" "左移溢出 | 研制方/演示代表 | 2020-01-01" ;;
    approver) replace_once "$WAIVERS" "左移溢出 | 研制方/演示代表 | 2027-06-30" "左移溢出 | 测评方/Michael Zhou | 2027-06-30" ;;
    static) insert_in_clamp "    char narrow = 300; /* 演练注入：常量窄化转换 */
    (void)narrow;
" ;;
    diff | coverage) insert_in_clamp "    if (score == 12345) { /* 演练注入：没有用例能走到 */
        return 7;
    }
" ;;
    defect) replace_once "$REGISTER" "| **Fixed** | 入口加" "| **Open** | 入口加" ;;
  esac
}

level_of() { [ "$1" = coverage ] && echo A || echo B; }

expected_of() {
  case "$1" in
    waiver | approver) echo "1/5" ;;
    static) echo "2/5" ;;
    diff) echo "4/5" ;;
    coverage) echo "3/5 4/5" ;;
    defect) echo "5/5" ;;
  esac
}

# 失败原因的关键字：集合对了还要原因对
evidence_of() {
  case "$1" in
    waiver) echo "过期" ;;
    approver) echo "测评方不能批准" ;;
    static) echo "-Wconstant-conversion" ;;
    diff | coverage) echo "未覆盖的新增行" ;;
    defect) echo "DEF-005" ;;
  esac
}

FAILURES=0
for s in $SCENARIOS; do
  level="$(level_of "$s")"
  expected="$(expected_of "$s")"
  echo "== 场景 ${s}（等级 ${level}，期望失败：${expected}）"
  if ! inject "$s"; then
    echo "  ✗ 注入失败" >&2
    FAILURES=$((FAILURES + 1))
    restore
    continue
  fi

  output="$(bash "$ROOT/scripts/gate.sh" --level "$level" 2>&1)"
  code=$?
  actual="$(printf '%s\n' "$output" | sed -n 's/^失败的门禁：//p')"
  evidence="$(evidence_of "$s")"

  if [ "$code" -eq 1 ] && [ "$actual" = "$expected" ] && printf '%s' "$output" | grep -q -- "$evidence"; then
    echo "  ✓ 退出码 1，失败门禁 = ${actual}，命中「${evidence}」"
  else
    echo "  ✗ 退出码 ${code}，失败门禁 = ${actual:-（无）}，期望 ${expected} 且命中「${evidence}」" >&2
    printf '%s\n' "$output" | sed 's/^/    | /' >&2
    FAILURES=$((FAILURES + 1))
  fi

  if [ "$KEEP" -eq 1 ]; then
    echo
    echo "已保留注入状态（--keep）。恢复：git checkout -- $SRC $WAIVERS $REGISTER"
    exit "$([ "$FAILURES" -eq 0 ] && echo 0 || echo 1)"
  fi
  restore
done

echo "== 恢复后复验（期望 PASS）"
if ! bash "$ROOT/scripts/gate.sh" --level B > /dev/null 2>&1; then
  echo "  ✗ 恢复后门禁仍失败，请检查工作区" >&2
  exit 1
fi
echo "  ✓ GATE PASS"

echo
if [ "$FAILURES" -gt 0 ]; then
  echo "INJECTION DRILL: FAIL（${FAILURES} 个场景未按预期拦截）" >&2
  exit 1
fi
echo "INJECTION DRILL: PASS（$(echo "$SCENARIOS" | wc -w | tr -d ' ') 个场景均按预期拦截，恢复后门禁通过）"
