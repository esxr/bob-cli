#!/usr/bin/env bash
# Run a verified GOAL file as a headless subagent whose /goal is that goal.
# the owner, 2026-10-08: subagents only when EXTREMELY necessary; /create-goal first,
# the goal set as the subagent's /goal, auto-compact for subagents at 300k tokens.
#
# Usage (run it with Bash run_in_background so you are notified when it ends):
#   run_goal_subagent.sh GOAL-<slug>.md --mode <permission-mode> [--cwd DIR]
#                        [--model M] [--budget USD] [--out FILE] [--dry]
#   --mode    the permission mode your own session runs in, never a higher one
#             (default | acceptEdits | plan | bypassPermissions)
#   --budget  optional --max-budget-usd cap for the child
set -euo pipefail

GOAL=${1:-}; [ -n "$GOAL" ] && shift || true
MODE=""; CWD=$PWD; MODEL=""; BUDGET=""; OUT=""; DRY=0
while [ $# -gt 0 ]; do
  case $1 in
    --mode) MODE=$2; shift 2 ;;
    --cwd) CWD=$2; shift 2 ;;
    --model) MODEL=$2; shift 2 ;;
    --budget) BUDGET=$2; shift 2 ;;
    --out) OUT=$2; shift 2 ;;
    --dry) DRY=1; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -f "$GOAL" ] || { echo "usage: $0 GOAL-<slug>.md --mode <permission-mode> [...]" >&2; exit 2; }
[ -n "$MODE" ] || { echo "--mode is required: your own session's permission mode, never higher" >&2; exit 2; }

HERE=$(cd "$(dirname "$0")" && pwd)
# The goal must come from /create-goal and pass its checker. A headless child
# cannot run /loop, so the wiki-loop line is not required here (see SKILL.md).
if ! python3 "$HERE/verify_goal.py" "$GOAL" --no-wiki-loop >/dev/null 2>&1; then
  python3 "$HERE/verify_goal.py" "$GOAL" --no-wiki-loop >&2 || true
  echo "REFUSED: $GOAL does not pass verify_goal.py. Run /create-goal first." >&2
  exit 3
fi

GOAL_ABS=$(cd "$(dirname "$GOAL")" && pwd)/$(basename "$GOAL")
OUT=${OUT:-${GOAL_ABS%.md}.run-$(date +%Y%m%d-%H%M%S).json}
ARGS=(-p --permission-mode "$MODE" --output-format json)
[ "$MODE" = bypassPermissions ] && ARGS+=(--dangerously-skip-permissions)
[ -n "$MODEL" ] && ARGS+=(--model "$MODEL")
[ -n "$BUDGET" ] && ARGS+=(--max-budget-usd "$BUDGET")

# Auto-compact at 300k tokens for the subagent only: the window is set by env for
# this child, and the global 60% override is removed so it doesn't cut 300k to 180k.
if [ $DRY = 1 ]; then
  echo "DRY: cd $CWD && env -u CLAUDE_AUTOCOMPACT_PCT_OVERRIDE CLAUDE_CODE_AUTO_COMPACT_WINDOW=300000 claude ${ARGS[*]} \"/goal <$(wc -c < "$GOAL" | tr -d ' ') chars of $GOAL_ABS>\" > $OUT"
  exit 0
fi
cd "$CWD"
env -u CLAUDE_AUTOCOMPACT_PCT_OVERRIDE CLAUDE_CODE_AUTO_COMPACT_WINDOW=300000 \
  claude "${ARGS[@]}" "/goal $(cat "$GOAL_ABS")" > "$OUT"
python3 - "$OUT" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
print(f"subagent {d.get('session_id')} | {d.get('subtype')} | turns {d.get('num_turns')} | ${d.get('total_cost_usd', 0):.2f} | error {d.get('is_error')}")
print(str(d.get('result', ''))[:3000])
print(f"full output: {sys.argv[1]}")
EOF
