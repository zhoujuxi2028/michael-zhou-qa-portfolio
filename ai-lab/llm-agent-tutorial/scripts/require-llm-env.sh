#!/usr/bin/env bash
# 定时集成预检（#1009 / LAT-18）：key / base_url / model 必须非空，否则失败（不 skip）。
# 空字符串的 vars.* 会让 load_config() 得到 ''（RSK-LAT-011）。只输出变量名和非机密值，不输出 key。
set -u
missing=""
for v in OPENAI_API_KEY OPENAI_BASE_URL OPENAI_MODEL; do
  [ -n "${!v:-}" ] || missing="${missing} ${v}"
done
if [ -n "$missing" ]; then
  echo "::error::缺少配置：${missing# }（environment llm-integration 的 secret / variables）"
  exit 1
fi
echo "base_url=${OPENAI_BASE_URL} model=${OPENAI_MODEL}"
