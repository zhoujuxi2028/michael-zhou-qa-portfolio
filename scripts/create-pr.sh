#!/usr/bin/env bash
# create-pr.sh — gh pr create 的替代入口：先按 Commit Guard 规则预检 PR 标题，通过后再创建（#1020 / PDEF-034）。
#
# 仓库仅允许 squash merge，PR 标题即 main 上的 commit subject。PDEF-032 的手动预检依赖人记得执行，
# 本脚本把预检变成创建 PR 的必经步骤。参数与 gh pr create 相同：
#
#   bash scripts/create-pr.sh --title "<type>(<scope>): <subject> (#NNN)" --body-file body.md
#
# 拒绝不经显式标题的方式：--fill / --fill-first / --fill-verbose（多 commit 时取分支名，即 PDEF-034）、
# --web、--editor、--recover，以及 -dw 这类合并短参数。
#
# 退出码：0 / gh 的退出码 — 已调用 gh；1 — 标题不合规；2 — 用法错误（缺少或重复标题、禁止的参数）

set -euo pipefail

usage() {
  cat <<'EOF'
Usage: bash scripts/create-pr.sh --title "<PR title>" [gh pr create flags...]
       (also: --title=<PR title> | -t <PR title>)

Checks the title with scripts/check-commit-guard.sh --title, then runs gh pr create with the same arguments.
Rejected: --fill, -f, --fill-first, --fill-verbose, --web, -w, --editor, -e, --recover, combined short flags (-dw).
EOF
}

die() { # <message>
  echo "error: $1" >&2
  echo "" >&2
  usage >&2
  exit 2
}

GUARD="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-commit-guard.sh"
title=""
has_title=0

set_title() {
  [ "$has_title" -eq 0 ] || die "只能给出一个标题（gh 会取最后一个，可能与预检的不是同一个）"
  has_title=1
  title="$1"
}

args=("$@")
i=0
while [ "$i" -lt "${#args[@]}" ]; do
  a="${args[$i]}"
  case "$a" in
    -h|--help)
      usage; exit 0 ;;
    -t|--title)
      [ $((i + 1)) -lt "${#args[@]}" ] || die "$a 缺少取值"
      i=$((i + 1))
      set_title "${args[$i]}" ;;
    --title=*)
      set_title "${a#--title=}" ;;
    -f|--fill|--fill-first|--fill-verbose|-w|--web|-e|--editor|--recover|--recover=*)
      die "不允许 ${a%%=*}：标题必须用 --title 显式给出（PDEF-034：--fill / 网页创建在多 commit 时以分支名为标题）" ;;
    # 取值参数：跳过下一个参数，避免把 --body "-f" 中的值当成参数
    -a|--assignee|-B|--base|-b|--body|-F|--body-file|-H|--head|-l|--label|-m|--milestone|-p|--project|-r|--reviewer|-T|--template|-R|--repo)
      i=$((i + 1)) ;;
    --*) ;;
    -?*)
      [ "${#a}" -eq 2 ] || die "不支持合并写法的短参数 ${a}，请分开写（例如 -d -w）" ;;
  esac
  i=$((i + 1))
done

[ "$has_title" -eq 1 ] || die "缺少 --title：PR 标题必须显式给出并通过预检"

bash "$GUARD" --title "$title" || exit 1

exec gh pr create "$@"
