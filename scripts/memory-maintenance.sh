#!/usr/bin/env bash
# 记忆维护：有变化就打一个本地 git 快照，然后跑一次预算检查，结果写入日志。
# 由 launchd 每小时触发，也可以手动执行。
set -uo pipefail

MEM="${MEM_DIR:-$HOME/.codex/memories_v2}"
CHECK="$HOME/Code/me/lesliefork/scripts/check-memory-summary.sh"
LOG="${MEM_LOG:-$HOME/Library/Logs/memory-maintenance.log}"

mkdir -p "$(dirname "$LOG")"
ts() { date '+%Y-%m-%d %H:%M:%S'; }

if [ -d "$MEM/.git" ] && [ -n "$(git -C "$MEM" status --porcelain)" ]; then
  git -C "$MEM" add -A
  if git -C "$MEM" commit -q -m "memory: snapshot $(date '+%F %H:%M')"; then
    echo "$(ts) committed $(git -C "$MEM" rev-parse --short HEAD)" >> "$LOG"
  else
    echo "$(ts) commit failed" >> "$LOG"
  fi
fi

out=$("$CHECK" 2>&1)
rc=$?
{
  echo "$(ts) check rc=$rc"
  echo "$out"
  echo
} >> "$LOG"

if [ "$rc" -ne 0 ]; then
  osascript -e 'display notification "记忆摘要超出预算，先裁 SHA/MR/thread_id 行" with title "Codex 记忆"' >/dev/null 2>&1 || true
fi

exit 0
