#!/usr/bin/env bash
# 质量门禁：新增静态问题 = 0，且覆盖率不低于阈值
#
# 用法：scripts/gate.sh
# 环境变量：LINE_MIN（默认 90）MCDC_MIN（默认 75）
# 退出码：0 通过；1 门禁失败；2 环境缺失
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LINE_MIN="${LINE_MIN:-90}"
MCDC_MIN="${MCDC_MIN:-75}"
BASE="$ROOT/baseline/findings.baseline"
WAIVER="$ROOT/baseline/waivers.txt"

bash "$ROOT/scripts/analyze.sh" > /dev/null || true
bash "$ROOT/scripts/cover.sh" full > /dev/null || exit 2

CUR="$ROOT/build/findings.txt"
NEW="$ROOT/build/new-findings.txt"
mkdir -p "$ROOT/build"

# 1) 新增问题 = 当前 - 基线，再剔除豁免项
grep -v '^#' "$BASE" 2> /dev/null | sed '/^$/d' | sort -u > "$ROOT/build/baseline.txt" || true
comm -13 "$ROOT/build/baseline.txt" "$CUR" > "$NEW" || true

if [ -s "$WAIVER" ]; then
  while IFS= read -r line; do
    case "$line" in '' | '#'*) continue ;; esac
    pattern="$(printf '%s' "$line" | cut -d'|' -f1 | sed 's/[[:space:]]*$//')"
    [ -z "$pattern" ] && continue
    grep -Fv "$pattern" "$NEW" > "$NEW.tmp" || true
    mv "$NEW.tmp" "$NEW"
  done < "$WAIVER"
fi

echo "== 门禁 1/2：新增静态问题"
if [ -s "$NEW" ]; then
  echo "  失败：$(( $(wc -l < "$NEW" | tr -d ' ') )) 条新增问题"
  sed 's/^/    + /' "$NEW"
  STATIC_FAIL=1
else
  echo "  通过：0 条新增问题（基线 $(wc -l < "$ROOT/build/baseline.txt" | tr -d ' ') 条）"
  STATIC_FAIL=0
fi

echo "== 门禁 2/2：覆盖率（行 ≥ ${LINE_MIN}%，MC/DC ≥ ${MCDC_MIN}%）"
COVER_RESULT="$(python3 - "$ROOT/build/coverage-full-report.json" <<'PY'
import json
import sys

data = json.load(open(sys.argv[1]))
for entry in data.get("data", []):
    for f in entry.get("files", []):
        if not f.get("filename", "").endswith("src/gateway_log.c"):
            continue
        s = f["summary"]
        line = s.get("lines", {}).get("percent", 0.0)
        mcdc = s.get("mcdc", {}).get("percent", 0.0)
        print(f"{line:.2f} {mcdc:.2f}")
        sys.exit(0)
print("0 0")
PY
)"
LINE_PCT="${COVER_RESULT%% *}"
MCDC_PCT="${COVER_RESULT##* }"

COVER_FAIL=0
if python3 -c "import sys; sys.exit(0 if float('$LINE_PCT') >= float('$LINE_MIN') else 1)"; then
  echo "  行覆盖：${LINE_PCT}% ≥ ${LINE_MIN}%"
else
  echo "  行覆盖：${LINE_PCT}% < ${LINE_MIN}% （失败）"
  COVER_FAIL=1
fi
if python3 -c "import sys; sys.exit(0 if float('$MCDC_PCT') >= float('$MCDC_MIN') else 1)"; then
  echo "  MC/DC ：${MCDC_PCT}% ≥ ${MCDC_MIN}%"
else
  echo "  MC/DC ：${MCDC_PCT}% < ${MCDC_MIN}% （失败）"
  COVER_FAIL=1
fi

if [ "$STATIC_FAIL" -eq 0 ] && [ "$COVER_FAIL" -eq 0 ]; then
  echo
  echo "GATE PASS"
  exit 0
fi

echo
echo "GATE FAIL"
exit 1
