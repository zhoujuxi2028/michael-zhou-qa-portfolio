#!/usr/bin/env bash
# lint-staged *.py：按项目运行各自固定版本的 ruff（#1010 / PDEF-033）
#
# 用法：bash scripts/lint-staged-ruff.sh <file>...（由 lint-staged 传入暂存文件）
#
# 每个文件从所在目录向上查找（不含仓库根）首个含 venv/bin/ruff 或 .venv/bin/ruff 的目录：
#   找到   → 在该项目目录用其 ruff 检查（与项目 CI 一致：版本、配置、第一方模块识别）
#   找不到 → 回退原行为：仓库根运行，根 venv → PATH → python3 -m ruff
# 每组执行 ruff check + ruff format --check；任一组失败退出 1（所有组都会执行）。
# 兼容 macOS 自带 bash 3.2（不用关联数组）。
set -uo pipefail

[ $# -eq 0 ] && exit 0

ROOT="$(git rev-parse --show-toplevel)" || exit 2
SEP=$'\t'

# 输出「项目目录<TAB>ruff 路径」；无项目 ruff 时输出空
find_project() {
  local d
  d="$(dirname "$1")"
  while [ "$d" != "$ROOT" ] && [ "${d#"$ROOT"/}" != "$d" ]; do
    for v in venv .venv; do
      if [ -x "$d/$v/bin/ruff" ]; then
        printf '%s%s%s\n' "$d" "$SEP" "$d/$v/bin/ruff"
        return
      fi
    done
    d="$(dirname "$d")"
  done
}

# 每行：组键（项目目录<TAB>ruff，回退组为空）<TAB>文件绝对路径
ENTRIES=""
for f in "$@"; do
  case "$f" in
    /*) abs="$f" ;;
    *) abs="$ROOT/$f" ;;
  esac
  ENTRIES+="$(find_project "$abs")${SEP}${abs}"$'\n'
done

if [ -x "$ROOT/venv/bin/ruff" ]; then
  FALLBACK=("$ROOT/venv/bin/ruff")
elif command -v ruff >/dev/null 2>&1; then
  FALLBACK=(ruff)
else
  FALLBACK=(python3 -m ruff)
fi

# 项目 requirements*.txt 中的 ruff==X（未固定精确版本时为空）
pinned_version() {
  grep -hoE '^ruff==[0-9][0-9A-Za-z.]*' "$1"/requirements*.txt 2>/dev/null | head -1 | cut -d= -f3
}

RC=0
GROUPS_SEEN=""
while IFS= read -r line; do
  [ -n "$line" ] || continue
  key="${line%"$SEP"*}"
  case "$GROUPS_SEEN" in *"<$key>"*) continue ;; esac
  GROUPS_SEEN+="<$key>"

  if [ -n "$key" ]; then
    dir="${key%%"$SEP"*}"
    ruff=("${key#*"$SEP"}")
  else
    dir="$ROOT"
    ruff=("${FALLBACK[@]}")
  fi

  files=()
  while IFS= read -r l2; do
    [ -n "$l2" ] || continue
    [ "${l2%"$SEP"*}" = "$key" ] || continue
    abs="${l2##*"$SEP"}"
    files+=("${abs#"$dir"/}")
  done <<<"$ENTRIES"

  version="$("${ruff[@]}" --version 2>/dev/null | awk '{print $2}')"
  label="${dir#"$ROOT"}"
  label="${label#/}"
  [ -n "$label" ] || label=". (回退：仓库根)"
  echo "→ ruff ${version:-?} @ ${label}（${#files[@]} 个文件）"

  if [ -n "$key" ]; then
    pin="$(pinned_version "$dir")"
    if [ -n "$pin" ] && [ "$pin" != "$version" ]; then
      echo "⚠ 警告：${label} venv 中 ruff 为 ${version:-?}，requirements 固定 ${pin}；请在项目 venv 中重新 pip install -r" >&2
    fi
  fi

  (cd "$dir" && "${ruff[@]}" check "${files[@]}" && "${ruff[@]}" format --check "${files[@]}") || RC=1
done <<<"$ENTRIES"

exit "$RC"
