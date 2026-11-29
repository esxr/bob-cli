#!/bin/bash
# remove_worktrees_patch.sh LIST.tsv BATCH — removes ONLY the worktrees in LIST (rows the owner ticked),
# saving each one's edits first. LIST: group<TAB>abs worktree path[<TAB>anything].
#   LOG_DIR (required): proof folder; edits go to $LOG_DIR/patches/<name>.{info,patch,untracked.tgz},
#   secret-like untracked files are named in <name>.secret-names.txt, never copied.
# Per worktree: .git must be a FILE (a main repo or plain folder is skipped), no process cwd inside,
# no link or LaunchAgent pointing into it (a CLI may run from it: ~/Desktop/bob-main, 10 Nov 2026),
# then `git worktree remove --force --force`. The branch and its commits stay in the main repo.
set -u
L=${1:?LIST.tsv}; B=${2:?BATCH}; P=${LOG_DIR:?set LOG_DIR to the proof folder}; PD=$P/patches; mkdir -p "$PD"
log() { echo "$(date +%T) $*" >> "$P/run-log.md"; }
linked_into() {  # $1 = path. Prints the first link, LaunchAgent or shell/settings file that points into it.
  local p=$1 l t
  while IFS= read -r l; do
    t=$(readlink "$l"); case "$t" in /*) ;; *) t="$(dirname "$l")/$t";; esac
    case "$t" in "$p"|"$p"/*) echo "$l"; return 0;; esac
  done < <(find "$HOME/.local/bin" "$HOME/bin" /usr/local/bin /opt/homebrew/bin "$HOME/.claude" -maxdepth 2 -type l 2>/dev/null)
  grep -lsF -- "$p" "$HOME"/Library/LaunchAgents/*.plist "$HOME/.claude/settings.json" "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.zshenv" 2>/dev/null | head -1 | grep . && return 0
  return 1
}
SECRET='(^|/)(\.env[^/]*|.*\.(pem|key|p12|p8)|credentials[^/]*|secrets?[^/]*)$'
echo "$(date +%T) before batch $B: $(df -H /System/Volumes/Data | tail -1)" >> "$P/df-batches.txt"
lsof -a -d cwd 2>/dev/null | awk 'NR>1{print $NF}' | sort -u > "$PD/.cwd-now"
while IFS=$'\t' read -r g w _; do
  [ -n "$w" ] || continue
  case "$w" in "$HOME"/Desktop/?*|/private/tmp/?*) ;; *) log "SKIP outside: $w"; continue;; esac
  [ -e "$w" ] || { log "gone before rm: $w"; continue; }
  [ -f "$w/.git" ] || { log "SKIP not a worktree (.git is not a file): $w"; continue; }
  if awk -v p="$w" 'index($0,p)==1' "$PD/.cwd-now" | grep -q .; then log "HOLD cwd inside: $w"; continue; fi
  if L_=$(linked_into "$w"); then log "HOLD linked from $L_ (a tool runs from it): $w"; continue; fi
  cd_=$(git -C "$w" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
  [ -n "$cd_" ] || { log "SKIP not git: $w"; continue; }
  n=$(echo "${w#/}" | tr '/' '_')
  { echo "path: $w"; echo "branch: $(git -C "$w" branch --show-current)"; echo "head: $(git -C "$w" rev-parse HEAD)"
    echo "unpushed: $(git -C "$w" log --oneline HEAD --not --remotes | wc -l | tr -d ' ')"; echo "time: $(date '+%F %T')"
    git -C "$w" status --porcelain; } > "$PD/$n.info"
  git -C "$w" diff HEAD --binary > "$PD/$n.patch" 2>/dev/null; [ -s "$PD/$n.patch" ] || rm -f "$PD/$n.patch"
  git -C "$w" ls-files --others --exclude-standard -z 2>/dev/null > "$PD/.u"
  tr '\0' '\n' < "$PD/.u" | grep -iE "$SECRET" > "$PD/$n.secret-names.txt"
  tr '\0' '\n' < "$PD/.u" | grep -viE "$SECRET" | tr '\n' '\0' > "$PD/.u2"
  ub=$(cd "$w" && xargs -0 stat -f '%z' < "$PD/.u2" 2>/dev/null | awk '{t+=$1} END{print t+0}')
  if [ "${ub:-0}" -le 200000000 ] && [ -s "$PD/.u2" ]; then (cd "$w" && tar -czf "$PD/$n.untracked.tgz" --null -T "$PD/.u2" 2>/dev/null)
  elif [ -s "$PD/.u2" ]; then tr '\0' '\n' < "$PD/.u2" > "$PD/$n.untracked-names.txt"; fi
  [ -s "$PD/$n.secret-names.txt" ] || rm -f "$PD/$n.secret-names.txt"
  kb=$(du -skx "$w" 2>/dev/null | cut -f1)
  git --git-dir="$cd_" worktree remove --force --force "$w" 2>>"$P/run-log.md" || log "git refused: $w (left in place)"
  ls -- "$w" >/dev/null 2>&1; e=$?
  after=$( [ -e "$w" ] && du -skx "$w" | cut -f1 || echo 0)
  printf '"%s",%.3f,%.3f,%s,%s,%s\n' "$w" "$(echo "${kb:-0}*1024/1000000000" | bc -l)" "$(echo "$after*1024/1000000000" | bc -l)" "$(date +%T)" "$e" "$B" >> "$P/removed.csv"
done < "$L"
rm -f "$PD/.u" "$PD/.u2" "$PD/.cwd-now"
echo "$(date +%T) after batch $B: $(df -H /System/Volumes/Data | tail -1)" >> "$P/df-batches.txt"
