#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "=== LLM Evaluator Integration Tests ==="
echo "Project: $PROJECT_DIR"
echo ""

# ---- Load .env if present ----
ENV_FILE="$PROJECT_DIR/.env"
if [ -f "$ENV_FILE" ] && [ -z "${OPENAI_API_KEY:-}" ]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

# ---- Prerequisite Check ----
if [ -z "${OPENAI_API_KEY:-}" ]; then
    echo "ERROR: OPENAI_API_KEY not set."
    echo "Create the shared ai-lab/.env and link it (see .env.example):"
    echo "  cp .env.example ../.env && ln -s ../.env .env"
    echo "  then set OPENAI_API_KEY / OPENAI_BASE_URL / LLM_MODEL in ai-lab/.env"
    exit 1
fi
echo "✓ API key configured: ${OPENAI_API_KEY:0:8}..."
echo ""

cd "$PROJECT_DIR"

# ---- Activate venv ----
if [ -d venv ]; then
    source venv/bin/activate
fi

# ---- Run Integration Tests ----
echo "=== Running unit tests (no API key required) ==="
python -m pytest tests/ -m "not integration" -v --tb=short --no-header -q
UNIT_EXIT=$?
echo ""

echo "=== Running LLM integration tests (API key required) ==="
python -m pytest tests/integration/ -m integration -v --tb=short --no-header
INT_EXIT=$?
echo ""

# ---- Summary ----
echo "=== Results ==="
echo "Unit tests (no LLM): $([ $UNIT_EXIT -eq 0 ] && echo 'PASS' || echo 'FAIL')"
echo "LLM integration:     $([ $INT_EXIT -eq 0 ] && echo 'PASS' || echo 'FAIL')"

if [ $UNIT_EXIT -ne 0 ] || [ $INT_EXIT -ne 0 ]; then
    exit 1
fi
echo ""
echo "All tests PASSED."
