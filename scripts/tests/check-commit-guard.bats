#!/usr/bin/env bats
# check-commit-guard.sh --title：开 PR 前本地校验 PR 标题（PDEF-032）
# 规则与 .github/workflows/commit-guard.yml 一致：格式 / ≤ 72 / 无末尾句号

SCRIPT="$BATS_TEST_DIRNAME/../check-commit-guard.sh"

@test "title: 合规标题通过" {
  run bash "$SCRIPT" --title "feat(quality): add rule mapping, waiver independence and demo script"
  [ "$status" -eq 0 ]
  [[ "$output" == *"PR title passes"* ]]
}

@test "title: 恰好 72 字符通过" {
  t="docs(x): $(printf 'a%.0s' $(seq 1 63))"
  [ "${#t}" -eq 72 ]
  run bash "$SCRIPT" --title "$t"
  [ "$status" -eq 0 ]
}

@test "title: 73 字符失败（PDEF-032 复现）" {
  run bash "$SCRIPT" --title "feat(quality): rule mapping, waiver approver independence and demo script"
  [ "$status" -eq 1 ]
  [[ "$output" == *"长度 73 > 72"* ]]
}

@test "title: 非 Conventional Commits 格式失败" {
  run bash "$SCRIPT" --title "Initial plan"
  [ "$status" -eq 1 ]
  [[ "$output" == *"不符合 Conventional Commits"* ]]
}

@test "title: 末尾英文句号失败" {
  run bash "$SCRIPT" --title "docs(quality): fix typo."
  [ "$status" -eq 1 ]
  [[ "$output" == *"末尾带英文句号"* ]]
}

@test "title: 末尾中文句号失败" {
  run bash "$SCRIPT" --title "docs(quality): 修正错别字。"
  [ "$status" -eq 1 ]
  [[ "$output" == *"末尾带中文句号"* ]]
}

@test "title: 缺少参数返回 2" {
  run bash "$SCRIPT" --title
  [ "$status" -eq 2 ]
}

@test "未知选项返回 2，不得静默通过（旧版把 --title 当成 BASE 后退出 0）" {
  run bash "$SCRIPT" --no-such-option
  [ "$status" -eq 2 ]
  [[ "$output" == *"未知选项"* ]]
}
