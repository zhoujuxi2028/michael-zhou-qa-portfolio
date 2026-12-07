#!/usr/bin/env bash
# suggest-pr-title.sh — 从 PR 的 commit subject 中选出合规的 PR 标题（#1020 / PDEF-034，CPR-12）。
# Commit Guard 在 PR 打开时用它自动修正不合规的标题（例如网页创建时默认取的分支名）。
#
# 输入：stdin 每行一个 subject，最早的在前（git log --reverse --format=%s）。
# 规则：只考虑通过 check-commit-guard.sh --title 的 subject；优先级 feat > fix > 其他 > docs；同一优先级取最早。
# 输出：选中的标题；没有合规的 subject 时退出 1。subject 只作为数据处理，不会被执行。

set -euo pipefail

GUARD="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-commit-guard.sh"
best=""
best_rank=99

while IFS= read -r s || [ -n "$s" ]; do
  s="${s%$'\r'}"
  [ -n "$s" ] || continue
  bash "$GUARD" --title "$s" >/dev/null 2>&1 || continue
  case "$s" in
    feat[\(!:]*) rank=0 ;;
    fix[\(!:]*) rank=1 ;;
    docs[\(!:]*) rank=3 ;;
    *) rank=2 ;;
  esac
  if [ "$rank" -lt "$best_rank" ]; then
    best="$s"
    best_rank="$rank"
  fi
done

[ -n "$best" ] || exit 1
printf '%s\n' "$best"
