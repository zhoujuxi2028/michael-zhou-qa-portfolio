#!/bin/bash
# 容量测试：串行 preflight → restart:clean → 健康检查 → 后台 collector → k6 (DEF-029)
# 返回 k6 的退出码；任一前置步骤失败则非 0 退出，且不启动 k6

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR" || exit 1

PORT="${PORT:-3000}"
HEALTH_URL="${CAPACITY_HEALTH_URL:-http://localhost:${PORT}/health}"
HEALTH_RETRIES="${CAPACITY_HEALTH_RETRIES:-30}"
PREFLIGHT_CMD="${CAPACITY_PREFLIGHT_CMD:-bash scripts/preflight-check.sh}"
RESTART_CMD="${CAPACITY_RESTART_CMD:-bash scripts/server.sh restart cluster --clean}"
COLLECT_CMD="${CAPACITY_COLLECT_CMD:-bash scripts/server.sh collect 1000 reports/system-metrics.csv}"

COLLECTOR_PID=""
cleanup() {
  if [ -n "$COLLECTOR_PID" ]; then
    kill "$COLLECTOR_PID" 2>/dev/null || true
    wait "$COLLECTOR_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

if ! $PREFLIGHT_CMD; then
  echo "❌ preflight 失败，终止容量测试" >&2
  exit 1
fi

if ! $RESTART_CMD; then
  echo "❌ 服务器重启失败，终止容量测试" >&2
  exit 1
fi

healthy=false
for _ in $(seq 1 "$HEALTH_RETRIES"); do
  if curl -sf "$HEALTH_URL" > /dev/null 2>&1; then
    healthy=true
    break
  fi
  sleep 1
done
if [ "$healthy" != true ]; then
  echo "❌ 服务器健康检查失败 ($HEALTH_URL)，终止容量测试" >&2
  exit 1
fi

mkdir -p reports
$COLLECT_CMD &
COLLECTOR_PID=$!

k6 run --out 'web-dashboard=export=reports/k6-capacity.html' tests/performance/capacity.k6.js
K6_EXIT=$?

cleanup
COLLECTOR_PID=""

if [ "$K6_EXIT" -eq 0 ]; then
  echo "Capacity test complete. Reports in reports/"
else
  echo "❌ Capacity test failed (k6 exit code $K6_EXIT). Reports in reports/" >&2
fi
exit "$K6_EXIT"
