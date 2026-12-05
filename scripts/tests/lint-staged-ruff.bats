#!/usr/bin/env bats
# lint-staged-ruff.sh：按项目选择 ruff 与工作目录（#1010 / PDEF-033，PRC-01~07）
# 桩 ruff 记录「名称|cwd|参数」，不需要安装真实 ruff

SCRIPT="$BATS_TEST_DIRNAME/../lint-staged-ruff.sh"
# TEST_BASH=/bin/bash 可验证 macOS 自带 bash 3.2 兼容性（bats 本身需更高版本）
SH="${TEST_BASH:-bash}"

mkstub() { # <路径> <名称> <版本>
  mkdir -p "$(dirname "$1")"
  cat >"$1" <<EOF
#!/usr/bin/env bash
[ "\$1" = "--version" ] && { echo "ruff $3"; exit 0; }
echo "$2|\$(pwd -P)|\$*" >>"\$RUFF_LOG"
[ -n "\${FAIL_ON:-}" ] && [[ "$2|\$*" == *"\$FAIL_ON"* ]] && exit 1
exit 0
EOF
  chmod +x "$1"
}

setup() {
  TMP="$(mktemp -d)"
  cd "$TMP" || return 1
  git init -q
  REPO="$(pwd -P)"
  export RUFF_LOG="$TMP/ruff.log"
  : >"$RUFF_LOG"
  mkstub venv/bin/ruff root 0.15.6
  mkstub proj-a/venv/bin/ruff a 0.17.6
  mkstub proj-b/.venv/bin/ruff b 0.17.6
}

teardown() {
  rm -rf "$TMP"
}

@test "PRC-01: 有项目 venv ruff → 在项目目录用它检查（check + format --check）" {
  run "$SH" "$SCRIPT" proj-a/tests/t.py
  [ "$status" -eq 0 ]
  grep -qx "a|$REPO/proj-a|check tests/t.py" "$RUFF_LOG"
  grep -qx "a|$REPO/proj-a|format --check tests/t.py" "$RUFF_LOG"
  [[ "$output" == *"ruff 0.17.6 @ proj-a"* ]]
  run grep -q '^root|' "$RUFF_LOG"
  [ "$status" -ne 0 ]
}

@test "PRC-01: 识别 .venv" {
  run "$SH" "$SCRIPT" proj-b/m.py
  [ "$status" -eq 0 ]
  grep -qx "b|$REPO/proj-b|check m.py" "$RUFF_LOG"
}

@test "PRC-01: 嵌套 venv 取最近祖先目录" {
  mkstub proj-a/sub/venv/bin/ruff sub 0.17.6
  run "$SH" "$SCRIPT" proj-a/sub/x/y.py
  [ "$status" -eq 0 ]
  grep -qx "sub|$REPO/proj-a/sub|check x/y.py" "$RUFF_LOG"
}

@test "PRC-02: 无项目 ruff → 回退根 venv，在仓库根运行（与现状一致）" {
  run "$SH" "$SCRIPT" lib/x.py
  [ "$status" -eq 0 ]
  grep -qx "root|$REPO|check lib/x.py" "$RUFF_LOG"
  grep -qx "root|$REPO|format --check lib/x.py" "$RUFF_LOG"
}

@test "PRC-02: 无根 venv → 回退 PATH 中的 ruff" {
  rm -rf venv
  mkstub "$TMP/bin/ruff" path 0.15.6
  PATH="$TMP/bin:$PATH" run "$SH" "$SCRIPT" lib/x.py
  [ "$status" -eq 0 ]
  grep -qx "path|$REPO|check lib/x.py" "$RUFF_LOG"
}

@test "PRC-03: 多项目分组，每组各调用一次" {
  run "$SH" "$SCRIPT" proj-a/1.py lib/x.py proj-b/2.py proj-a/3.py
  [ "$status" -eq 0 ]
  grep -qx "a|$REPO/proj-a|check 1.py 3.py" "$RUFF_LOG"
  grep -qx "b|$REPO/proj-b|check 2.py" "$RUFF_LOG"
  grep -qx "root|$REPO|check lib/x.py" "$RUFF_LOG"
}

@test "PRC-03: 一组失败 → 退出 1，其余组仍执行" {
  FAIL_ON="a|check" run "$SH" "$SCRIPT" proj-a/1.py lib/x.py proj-b/2.py
  [ "$status" -eq 1 ]
  grep -q '^root|.*|check lib/x.py' "$RUFF_LOG"
  grep -q '^b|.*|check 2.py' "$RUFF_LOG"
}

@test "PRC-04: format --check 失败也阻断" {
  FAIL_ON="format" run "$SH" "$SCRIPT" proj-a/1.py
  [ "$status" -eq 1 ]
}

@test "PRC-05: venv 版本与 ruff== 固定版本不一致 → 警告但不阻断" {
  echo "ruff==0.18.0" >proj-a/requirements-dev.txt
  run "$SH" "$SCRIPT" proj-a/1.py
  [ "$status" -eq 0 ]
  [[ "$output" == *"警告"*"0.17.6"*"0.18.0"* ]]
}

@test "PRC-05: 版本一致 → 无警告" {
  printf 'pytest==9.2.0\nruff==0.17.6\n' >proj-a/requirements.txt
  run "$SH" "$SCRIPT" proj-a/1.py
  [ "$status" -eq 0 ]
  [[ "$output" != *"警告"* ]]
}

@test "PRC-07: 绝对路径与相对路径结果一致" {
  run "$SH" "$SCRIPT" "$REPO/proj-a/tests/t.py"
  [ "$status" -eq 0 ]
  grep -qx "a|$REPO/proj-a|check tests/t.py" "$RUFF_LOG"
}

@test "PRC-07: 路径含空格" {
  # shellcheck disable=SC2016 # 桩脚本内容，需原样写入
  printf '#!/usr/bin/env bash\n[ "$1" = "--version" ] && { echo "ruff 0.17.6"; exit 0; }\nprintf "%%s\\n" "$@" >>"$RUFF_LOG"\n' >proj-a/venv/bin/ruff
  run "$SH" "$SCRIPT" "proj-a/my dir/t.py"
  [ "$status" -eq 0 ]
  grep -qx "my dir/t.py" "$RUFF_LOG"
}

@test "无参数 → 退出 0，不调用 ruff" {
  run "$SH" "$SCRIPT"
  [ "$status" -eq 0 ]
  [ ! -s "$RUFF_LOG" ]
}
