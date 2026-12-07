#!/usr/bin/env bats
# create-pr.sh：先预检 PR 标题再调用 gh pr create（#1020 / PDEF-034，CPR-01~08）
# 桩 gh 放在 PATH 中，每个参数一行写入 GH_LOG；不需要真实 gh / 网络

SCRIPT="$BATS_TEST_DIRNAME/../create-pr.sh"
# TEST_BASH=/bin/bash 可验证 macOS 自带 bash 3.2 兼容性（bats 本身需更高版本）
SH="${TEST_BASH:-bash}"
OK="ci(repo): add create-pr wrapper (#1020)"

setup() {
  TMP="$(mktemp -d)"
  mkdir -p "$TMP/bin"
  cat >"$TMP/bin/gh" <<'EOF'
#!/usr/bin/env bash
for a in "$@"; do printf '%s\n' "$a"; done >"$GH_LOG"
exit "${GH_EXIT:-0}"
EOF
  chmod +x "$TMP/bin/gh"
  export GH_LOG="$TMP/gh.log"
  export PATH="$TMP/bin:$PATH"
}

teardown() {
  rm -rf "$TMP"
}

gh_not_called() {
  [ ! -e "$GH_LOG" ]
}

@test "CPR-03/06: 标题合规 → 调用 gh pr create，参数原样转发" {
  run "$SH" "$SCRIPT" --title "$OK" --body "line one" --base main
  [ "$status" -eq 0 ]
  [ "$(cat "$GH_LOG")" = "$(printf '%s\n' pr create --title "$OK" --body "line one" --base main)" ]
}

@test "CPR-03: PDEF-034 复现 —— 分支名标题被拒绝，不调用 gh" {
  run "$SH" "$SCRIPT" --title "Feature/llm agent scheduled integration" --body x
  [ "$status" -eq 1 ]
  [[ "$output" == *"不符合 Conventional Commits"* ]]
  gh_not_called
}

@test "CPR-03: 73 字符标题被拒绝（PDEF-032），不调用 gh" {
  run "$SH" "$SCRIPT" --title "feat(quality): rule mapping, waiver approver independence and demo script"
  [ "$status" -eq 1 ]
  [[ "$output" == *"长度 73 > 72"* ]]
  gh_not_called
}

@test "CPR-02: --title=X 写法" {
  run "$SH" "$SCRIPT" "--title=$OK"
  [ "$status" -eq 0 ]
  [ "$(cat "$GH_LOG")" = "$(printf '%s\n' pr create "--title=$OK")" ]
}

@test "CPR-02: -t X 写法；不合规同样被拒绝" {
  run "$SH" "$SCRIPT" -t "$OK"
  [ "$status" -eq 0 ]
  rm -f "$GH_LOG"
  run "$SH" "$SCRIPT" -t "bad title"
  [ "$status" -eq 1 ]
  gh_not_called
}

@test "CPR-02: 缺少标题 → 2，不调用 gh" {
  run "$SH" "$SCRIPT" --body x
  [ "$status" -eq 2 ]
  [[ "$output" == *"--title"* ]]
  gh_not_called
}

@test "CPR-02: --title 后缺少取值 → 2" {
  run "$SH" "$SCRIPT" --title
  [ "$status" -eq 2 ]
  gh_not_called
}

@test "CPR-05: 多个标题 → 2，不调用 gh" {
  run "$SH" "$SCRIPT" --title "$OK" -t "docs(x): another"
  [ "$status" -eq 2 ]
  [[ "$output" == *"只能"* ]]
  gh_not_called
}

@test "CPR-04: 拒绝绕过标题的参数（--fill 系列 / --web / --editor / --recover）" {
  for f in --fill -f --fill-first --fill-verbose --web -w --editor -e "--recover x" "--recover=x"; do
    # shellcheck disable=SC2086
    run "$SH" "$SCRIPT" --title "$OK" $f
    [ "$status" -eq 2 ] || { echo "not rejected: $f"; return 1; }
    [[ "$output" == *"不允许"* ]]
    gh_not_called
  done
}

@test "CPR-04: 拒绝合并写法的短参数（-dw）" {
  run "$SH" "$SCRIPT" --title "$OK" -dw
  [ "$status" -eq 2 ]
  [[ "$output" == *"分开"* ]]
  gh_not_called
}

@test "RSK-1020-3: 取值参数的值以 - 开头时不误判（--body -f / -b --web / -B -t）" {
  run "$SH" "$SCRIPT" --title "$OK" --body -f -b --web -B -t
  [ "$status" -eq 0 ]
  [ "$(cat "$GH_LOG")" = "$(printf '%s\n' pr create --title "$OK" --body -f -b --web -B -t)" ]
}

@test "CPR-06: 含空格、引号、\$ 的参数保持完整" {
  # shellcheck disable=SC2016 # 故意不展开
  body='a "quoted" $HOME `x` b'
  run "$SH" "$SCRIPT" --title "$OK" --body "$body" --label "proj:x y"
  [ "$status" -eq 0 ]
  [ "$(sed -n 6p "$GH_LOG")" = "$body" ]
  [ "$(sed -n 8p "$GH_LOG")" = "proj:x y" ]
}

@test "CPR-06: 允许的布尔参数正常转发（--draft / --dry-run / -d）" {
  run "$SH" "$SCRIPT" --draft --title "$OK" --dry-run -d
  [ "$status" -eq 0 ]
  [ "$(cat "$GH_LOG")" = "$(printf '%s\n' pr create --draft --title "$OK" --dry-run -d)" ]
}

@test "CPR-06: gh 的退出码原样传递" {
  GH_EXIT=4 run "$SH" "$SCRIPT" --title "$OK"
  [ "$status" -eq 4 ]
}

@test "CPR-07: -h / --help 输出用法，退出 0，不调用 gh" {
  for h in -h --help; do
    run "$SH" "$SCRIPT" "$h"
    [ "$status" -eq 0 ]
    [[ "$output" == *"Usage"* ]]
  done
  gh_not_called
}

@test "可在任意目录调用（规则脚本按自身位置定位）" {
  cd "$TMP"
  run "$SH" "$SCRIPT" --title "$OK"
  [ "$status" -eq 0 ]
}
