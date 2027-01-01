#!/usr/bin/env bash
# test-linux.sh — 本地复现 CI Linux 环境（node:<version> 官方镜像，默认 Node.js 22）
# 用途：验证 native 依赖（better-sqlite3 等）在 Linux 上的兼容性
# 触发时机：Dependabot 提 native 包升级 PR 时，合并前本地运行一次
#
# 依赖：Docker / OrbStack
# 用法：bash scripts/test-linux.sh [node-version]
#   node-version 缺省 22（OPT-014）；也可用 NODE_VERSION 环境变量覆盖

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPO_DIR="$(cd "$PROJECT_DIR/../../.." && pwd)"
PROJECT_REL="${PROJECT_DIR#"$REPO_DIR"/}"
NODE_VERSION="${1:-${NODE_VERSION:-22}}"

echo "=== Linux 兼容性测试（node:${NODE_VERSION}）==="
echo "项目路径: $PROJECT_DIR"
echo ""

docker run --rm \
  --platform linux/amd64 \
  -v "$REPO_DIR":/workspace \
  -w "/workspace/$PROJECT_REL" \
  "node:${NODE_VERSION}" \
  bash -c "
    set -e
    if ! command -v lsof >/dev/null 2>&1; then
      echo '--- 安装 lsof（server.sh 测试依赖）---'
      apt-get update -qq
      apt-get install -y -qq --no-install-recommends lsof >/dev/null
    fi
    echo '--- 安装依赖 ---'
    npm ci
    echo ''
    echo '--- 运行单元测试（含 coverage）---'
    npm run test:coverage
    echo ''
    echo '✅ Linux 兼容性测试通过'
  "
