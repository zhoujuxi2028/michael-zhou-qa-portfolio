#!/usr/bin/env bats
# suggest-pr-title.sh：从 PR 的 commit subject 中选出合规的 PR 标题（#1020 / PDEF-034，CPR-12）
# stdin 每行一个 subject（最早的在前）；优先级 feat > fix > 其他 > docs，同一优先级取最早

SCRIPT="$BATS_TEST_DIRNAME/../suggest-pr-title.sh"
# TEST_BASH=/bin/bash 可验证 macOS 自带 bash 3.2 兼容性（bats 本身需更高版本）
SH="${TEST_BASH:-bash}"

suggest() { # <subject 行...>
  printf '%s\n' "$@" | "$SH" "$SCRIPT"
}

@test "#1019 真实数据：选最早的 feat" {
  run suggest \
    "docs(llm-agent): design weekly real-LLM integration (#1009)" \
    "feat(llm-agent): add LLM config precheck script (#1009)" \
    "ci(llm-agent): add weekly real-LLM integration workflow (#1009)" \
    "docs(llm-agent): document weekly integration workflow (#1009)"
  [ "$status" -eq 0 ]
  [ "$output" = "feat(llm-agent): add LLM config precheck script (#1009)" ]
}

@test "#1000 真实数据：同为 feat 时取最早的" {
  run suggest \
    "test(quality): add approver-independence drill scenario" \
    "feat(quality): require independent approver role for waivers" \
    "feat(quality): map tool rules to CWE/CERT/MISRA and add demo script" \
    "chore(quality): update injection scenario count to 6"
  [ "$status" -eq 0 ]
  [ "$output" = "feat(quality): require independent approver role for waivers" ]
}

@test "没有 feat 时选 fix（#1014 真实数据）" {
  run suggest \
    "docs(repo): plan per-project ruff in pre-commit (#1010)" \
    "ci(repo): wire per-project ruff hook and bats (#1010)" \
    "fix(repo): run ruff per project in pre-commit (#1010)"
  [ "$status" -eq 0 ]
  [ "$output" = "fix(repo): run ruff per project in pre-commit (#1010)" ]
}

@test "没有 feat / fix 时选最早的非 docs" {
  run suggest "docs(a): one" "test(a): two" "ci(a): three"
  [ "$status" -eq 0 ]
  [ "$output" = "test(a): two" ]
}

@test "只有 docs 时选最早的 docs（#1040 真实数据）" {
  run suggest \
    "docs(llm-agent): record stage 4 results for weekly integration (#1009)" \
    "docs(llm-agent): close out weekly integration (#1009)"
  [ "$status" -eq 0 ]
  [ "$output" = "docs(llm-agent): record stage 4 results for weekly integration (#1009)" ]
}

@test "跳过不合规的 subject（超长 / 非规范 / 句号结尾），即使优先级更高" {
  run suggest \
    "feat(quality): rule mapping, waiver approver independence and demo script" \
    "Initial plan" \
    "fix(a): trailing period." \
    "chore(a): ok"
  [ "$status" -eq 0 ]
  [ "$output" = "chore(a): ok" ]
}

@test "breaking change 写法（feat!: / feat(x)!:）按 feat 处理" {
  run suggest "chore(a): first" "feat(a)!: drop old flag"
  [ "$status" -eq 0 ]
  [ "$output" = "feat(a)!: drop old flag" ]
}

@test "全部不合规 → 退出 1，无输出" {
  run suggest "Initial plan" "WIP" "Update README.md"
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

@test "空输入 → 退出 1" {
  run "$SH" "$SCRIPT" </dev/null
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

@test "CPR-15: 含 \$、反引号、引号的 subject 原样输出，不被执行" {
  # shellcheck disable=SC2016 # 故意不展开
  s='fix(a): handle $(touch PWNED) `id` "q" $HOME'
  cd "$BATS_TEST_TMPDIR"
  run suggest "$s"
  [ "$status" -eq 0 ]
  [ "$output" = "$s" ]
  [ ! -e PWNED ]
}

@test "忽略空行与行尾 \\r" {
  run "$SH" "$SCRIPT" < <(printf '\nInitial plan\r\nfix(a): ok\r\n\n')
  [ "$status" -eq 0 ]
  [ "$output" = "fix(a): ok" ]
}
