#!/usr/bin/env bash
# 本地复现 CI 门禁：Ubuntu 24.04 + 固定版本 clang/llvm + cppcheck
#
# 用法：
#   bash scripts/verify-linux.sh                  # 首次自动构建工具链镜像，之后秒起
#   bash scripts/verify-linux.sh --rebuild        # 强制重建工具链镜像
#   HTTP_PROXY=http://192.168.1.104:7890 bash scripts/verify-linux.sh   # 需要代理时
#
# 缓存策略：
#   - 工具链装在本地镜像 static-analysis-coverage-lab:verify-llvm<MAJOR> 里，只下载一次
#   - 变更 Dockerfile.verify、LLVM_MAJOR 或 APT_MIRROR 后需 --rebuild
#
# 边界：
#   - CI（.github/workflows/static-analysis-ci.yml）使用 archive.ubuntu.com
#   - 本脚本默认走国内镜像（APT_MIRROR）以避免限速，只做本地预演，不改变 CI 行为
#   - 不覆盖 GitHub Actions 专有部分：checkout、artifact 上传、paths/concurrency 触发
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LLVM_MAJOR="${LLVM_MAJOR:-18}"
LEVEL="${LEVEL:-B}"
APT_MIRROR="${APT_MIRROR:-http://mirrors.aliyun.com/ubuntu}"
PROXY="${HTTP_PROXY:-}"
IMAGE="${VERIFY_IMAGE:-static-analysis-coverage-lab:verify-llvm${LLVM_MAJOR}}"

REBUILD=0
for arg in "$@"; do
  case "$arg" in
    --rebuild) REBUILD=1 ;;
    -h|--help) sed -n '2,18p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "未知参数：${arg}（可用：--rebuild）" >&2; exit 2 ;;
  esac
done

command -v docker > /dev/null || {
  echo "需要 Docker（OrbStack / Docker Desktop）" >&2
  exit 2
}

if [ "$REBUILD" -eq 1 ] || ! docker image inspect "$IMAGE" > /dev/null 2>&1; then
  echo "== 0/6 构建工具链镜像 ${IMAGE}（仅首次需要，下载数百 MB）"
  BUILD_ARGS=(--build-arg "LLVM_MAJOR=$LLVM_MAJOR" --build-arg "APT_MIRROR=$APT_MIRROR")
  if [ -n "$PROXY" ]; then
    BUILD_ARGS+=(--build-arg "HTTP_PROXY=$PROXY" --build-arg "HTTPS_PROXY=$PROXY")
    echo "使用代理：$PROXY"
  fi
  docker build -t "$IMAGE" -f "$ROOT/scripts/Dockerfile.verify" "${BUILD_ARGS[@]}" "$ROOT/scripts"
else
  echo "== 0/6 命中工具链镜像 ${IMAGE}（重建用 --rebuild）"
fi

DOCKER_ARGS=(--rm -v "$ROOT":/w -w /w -e LLVM_MAJOR="$LLVM_MAJOR" -e LEVEL="$LEVEL")
if [ -n "$PROXY" ]; then
  DOCKER_ARGS+=(-e HTTP_PROXY="$PROXY" -e HTTPS_PROXY="$PROXY")
fi

docker run "${DOCKER_ARGS[@]}" "$IMAGE" bash -c '
set -euo pipefail

echo "== 1/6 版本"
clang --version | head -1
llvm-cov --version | head -1
cppcheck --version

echo "== 2/6 静态分析"
bash scripts/analyze.sh

echo "== 3/6 覆盖率（full）与门禁（等级 ${LEVEL}）"
bash scripts/cover.sh full
bash scripts/gate.sh --level "$LEVEL"

echo "== 4/6 覆盖率缺口守护（partial）"
bash scripts/cover.sh partial > /dev/null
python3 - <<"PY"
import json
import sys

with open("build/coverage-partial-report.json", encoding="utf-8") as f:
    data = json.load(f)

summary = None
for entry in data.get("data", []):
    for item in entry.get("files", []):
        if item.get("filename", "").endswith("src/gateway_log.c"):
            summary = item["summary"]
if summary is None:
    sys.exit("未找到 src/gateway_log.c 的覆盖率数据")

line = summary.get("lines", {}).get("percent", 0.0)
mcdc = summary.get("mcdc", {}).get("percent", 0.0)
print(f"partial: line={line:.2f}% mcdc={mcdc:.2f}%")
if not (line < 90 and mcdc < 75):
    sys.exit("partial 模式未出现预期缺口，用例集可能被意外补全")
PY

echo "== 5/6 报告一致性"
bash scripts/report.sh --check --level "$LEVEL"

echo "== 6/6 汇总"
echo
echo "LOCAL LINUX VERIFY: PASS"
'
