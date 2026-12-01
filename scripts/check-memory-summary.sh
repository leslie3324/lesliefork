#!/usr/bin/env bash
# 检查 Codex 记忆摘要是否超出预算，并把该删的条目列出来。
# 用法：check-memory-summary.sh [摘要文件路径]
set -uo pipefail

FILE="${1:-$HOME/.codex/memories_v2/memory_summary.md}"
MAX_CHARS="${MAX_CHARS:-2500}"
MAX_ID_LINES="${MAX_ID_LINES:-6}"

if [ ! -f "$FILE" ]; then
  echo "missing: $FILE"
  exit 2
fi

chars=$(python3 -c 'import sys; print(len(open(sys.argv[1], encoding="utf-8").read()))' "$FILE")
lines=$(wc -l < "$FILE" | tr -d ' ')
bullets=$(grep -c '^- ' "$FILE" || true)
id_lines=$(grep -cE '[0-9a-f]{40}|merge_requests/[0-9]+|thread_id=' "$FILE" || true)

status=OK
if [ "$chars" -gt "$MAX_CHARS" ] || [ "$id_lines" -gt "$MAX_ID_LINES" ]; then
  status=OVER
fi

echo "file=$FILE"
echo "chars=$chars limit=$MAX_CHARS lines=$lines bullets=$bullets"
echo "id_lines=$id_lines limit=$MAX_ID_LINES"
echo "status=$status"

if [ "$status" = OVER ]; then
  echo "--- 建议先删的条目（完整 SHA / MR 链接 / thread_id）"
  grep -nE '[0-9a-f]{40}|merge_requests/[0-9]+|thread_id=' "$FILE" | cut -c1-160
  exit 1
fi
