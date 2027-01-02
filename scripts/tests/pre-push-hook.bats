#!/usr/bin/env bats
# .husky/pre-push：performance-testing-platform 路径检测回归测试（PDEF-042）
# 仓库实际路径为 projects/platform/performance-testing-platform/，
# 旧实现按顶层 performance-testing-platform/ 匹配，导致质量门控永不触发。

HOOK="$BATS_TEST_DIRNAME/../../.husky/pre-push"

setup() {
  TMP_REPO="$(mktemp -d)"
  git -C "$TMP_REPO" init -q
  git -C "$TMP_REPO" config user.email "test@example.com"
  git -C "$TMP_REPO" config user.name "test"
  echo base > "$TMP_REPO/README.md"
  git -C "$TMP_REPO" add README.md
  git -C "$TMP_REPO" commit -q -m "chore: base"
  BASE_SHA="$(git -C "$TMP_REPO" rev-parse HEAD)"

  # 桩命令：避免真实执行 npm / bats
  mkdir -p "$TMP_REPO/bin"
  printf '#!/bin/sh\necho "stub $(basename "$0") $*"\n' > "$TMP_REPO/bin/npm"
  cp "$TMP_REPO/bin/npm" "$TMP_REPO/bin/bats"
  chmod +x "$TMP_REPO/bin/npm" "$TMP_REPO/bin/bats"
}

teardown() {
  rm -rf "$TMP_REPO"
}

run_hook() {
  local local_sha="$1"
  printf 'refs/heads/test %s refs/heads/test %s\n' "$local_sha" "$BASE_SHA" > "$TMP_REPO/input.txt"
  TEST_TMP="$TMP_REPO" TEST_HOOK="$HOOK" \
    bash -c 'cd "$TEST_TMP" && PATH="$TEST_TMP/bin:$PATH" sh "$TEST_HOOK" origin "https://example.invalid/repo.git" < "$TEST_TMP/input.txt"'
}

@test "pre-push: 变更 projects/platform/performance-testing-platform 触发质量门控" {
  mkdir -p "$TMP_REPO/projects/platform/performance-testing-platform"
  echo change > "$TMP_REPO/projects/platform/performance-testing-platform/sample.txt"
  git -C "$TMP_REPO" add projects/platform/performance-testing-platform/sample.txt
  git -C "$TMP_REPO" commit -q -m "test: touch perf"
  LOCAL_SHA="$(git -C "$TMP_REPO" rev-parse HEAD)"

  run run_hook "$LOCAL_SHA"

  [ "$status" -eq 0 ]
  [[ "$output" == *"pre-push: performance-testing-platform 质量门控"* ]]
}

@test "pre-push: 未变更 perf 项目时跳过质量门控" {
  echo doc > "$TMP_REPO/docs.txt"
  git -C "$TMP_REPO" add docs.txt
  git -C "$TMP_REPO" commit -q -m "docs: touch other"
  LOCAL_SHA="$(git -C "$TMP_REPO" rev-parse HEAD)"

  run run_hook "$LOCAL_SHA"

  [ "$status" -eq 0 ]
  [[ "$output" != *"质量门控"* ]]
}
