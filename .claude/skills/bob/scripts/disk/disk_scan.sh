#!/bin/bash
# disk_scan.sh [OUT.tsv] — READ-ONLY. Finds disk the Mac can likely spare and prints one row per item:
#   group<TAB>abs path<TAB>GB<TAB>why
# Groups (see references/disk-space.md):
#   wt-clean     a git worktree (.git is a FILE) with a clean tree, no commit missing from every remote,
#                not locked, no process cwd inside, no link or LaunchAgent pointing into it,
#                no commit or checkout for 24 h
#   scratch-dead /private/tmp/claude-$UID/<project>/<session-uuid> of a session that is in no
#                `bob roster` row, whose transcript has not grown for 24 h, with no file open inside
#   traces       Instruments files (*.ktrace, xrgpu_aps_*, *.trace) in $TMPDIR or /private/tmp,
#                older than 60 min and not open
# It deletes nothing. Offer the rows in a multiSelect checklist picker; feed only the ticked
# rows to remove_worktrees_patch.sh (wt-clean) or remove_batch.sh (the rest).
# Env: SCAN_ROOTS (default "$HOME/Desktop /private/tmp"), MIN_GB (default 0.2).
set -u
OUT=${1:-/dev/stdout}; MIN_GB=${MIN_GB:-0.2}; ROOTS=${SCAN_ROOTS:-"$HOME/Desktop /private/tmp"}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
gb() { awk -v k="$1" 'BEGIN{printf "%.1f", k*1024/1e9}'; }
big() { awk -v k="$1" -v m="$MIN_GB" 'BEGIN{exit !(k*1024/1e9 >= m)}'; }
linked_into() {  # $1 = path. Prints the first link, LaunchAgent or shell/settings file that points into it.
  local p=$1 l t
  while IFS= read -r l; do
    t=$(readlink "$l"); case "$t" in /*) ;; *) t="$(dirname "$l")/$t";; esac
    case "$t" in "$p"|"$p"/*) echo "$l"; return 0;; esac
  done < <(find "$HOME/.local/bin" "$HOME/bin" /usr/local/bin /opt/homebrew/bin "$HOME/.claude" -maxdepth 2 -type l 2>/dev/null)
  grep -lsF -- "$p" "$HOME"/Library/LaunchAgents/*.plist "$HOME/.claude/settings.json" "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.zshenv" 2>/dev/null | head -1 | grep . && return 0
  return 1
}
lsof -a -d cwd 2>/dev/null | awk 'NR>1{print $NF}' | sort -u > "$T/cwd"
bob roster --json 2>/dev/null | python3 -c 'import json,sys
for s in json.load(sys.stdin): print(s.get("session_id") or "")' > "$T/live" 2>/dev/null || : > "$T/live"
[ -s "$T/live" ] || { echo "disk_scan: bob roster gave no session ids; refusing to judge scratch folders" >&2; NOROSTER=1; }
now=$(date +%s)
{
# 1. worktrees, found from each main repo (a .git FOLDER) under the roots
for root in $ROOTS; do find "$root" -maxdepth 3 -name .git -type d -prune 2>/dev/null; done | sed 's#/\.git$##' | sort -u |
while read -r repo; do
  git -C "$repo" worktree list --porcelain 2>/dev/null | awk -v main="$repo" '
    /^worktree /{w=substr($0,10); lk=0} /^locked/{lk=1} /^$/{if(w!=main && !lk) print w; w=""}
    END{if(w!="" && w!=main && !lk) print w}'
done | sort -u | while read -r w; do
  [ -f "$w/.git" ] || continue                                 # a plain folder reports its parent repo
  awk -v p="$w" 'index($0,p)==1' "$T/cwd" | grep -q . && continue
  linked_into "$w" >/dev/null && continue                      # e.g. ~/.local/bin/bob -> <worktree>/bin/bob
  gd=$(git -C "$w" rev-parse --path-format=absolute --git-dir 2>/dev/null) || continue
  last=$(stat -f %m "$gd/logs/HEAD" 2>/dev/null || stat -f %m "$gd/HEAD")
  [ $((now - last)) -ge 86400 ] || continue
  [ -z "$(git -C "$w" status --porcelain 2>/dev/null | head -1)" ] || continue
  [ -z "$(git -C "$w" log --oneline -1 HEAD --not --remotes 2>/dev/null)" ] || continue
  kb=$(du -skx "$w" 2>/dev/null | cut -f1); big "$kb" || continue
  printf 'wt-clean\t%s\t%s\tclean, pushed, no cwd, last checkout %s\n' "$w" "$(gb "$kb")" "$(date -r "$last" +%F)"
done
# 2. scratch folders of ended sessions
if [ -z "${NOROSTER:-}" ]; then
  for d in /private/tmp/claude-$(id -u)/*/*; do
    id=$(basename "$d"); [[ "$id" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || continue
    grep -qx "$id" "$T/live" && continue
    linked_into "$d" >/dev/null && continue
    tr=$(ls -t "$HOME"/.claude/projects/*/"$id".jsonl 2>/dev/null | head -1)
    [ -n "$tr" ] && [ $((now - $(stat -f %m "$tr"))) -lt 86400 ] && continue
    kb=$(du -skx "$d" 2>/dev/null | cut -f1); big "$kb" || continue
    [ -n "$(lsof +D "$d" 2>/dev/null | awk 'NR>1' | head -1)" ] && continue
    printf 'scratch-dead\t%s\t%s\tsession not in roster, transcript idle 24 h+\n' "$d" "$(gb "$kb")"
  done
fi
# 3. Instruments traces left behind (xctrace record with no --output)
for t in "${TMPDIR:-/tmp}" /private/tmp; do
  find "$t" -maxdepth 2 \( -name '*.ktrace' -o -name 'xrgpu_aps_*' -o -name '*.trace' \) -mmin +60 2>/dev/null
done | sort -u | while read -r f; do
  lsof -- "$f" >/dev/null 2>&1 && continue
  kb=$(du -skx "$f" 2>/dev/null | cut -f1); printf 'traces\t%s\t%s\tInstruments file, %s\n' "$f" "$(gb "$kb")" "$(date -r "$f" +%F)"
done | awk -F'\t' -v m="$MIN_GB" '{n++; s+=$3; r[n]=$0} END{if(s>=m) for(i=1;i<=n;i++) print r[i]}'
} | sort -t$'\t' -k3,3 -rn > "$T/rows"
cat "$T/rows" > "$OUT"
awk -F'\t' '{g[$1]+=$3; n[$1]++} END{for(k in g) printf "%-13s %4d items %7.1f GB\n", k, n[k], g[k] > "/dev/stderr"}' "$T/rows"
echo "disk: $(df -H /System/Volumes/Data | awk 'END{print $3" used, "$4" free"}')" >&2
