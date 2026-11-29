#!/bin/bash
# remove_batch.sh LIST.tsv BATCH — removes ONLY the paths in LIST (the rows the owner ticked).
#   LIST: group<TAB>abs path[<TAB>anything]; extra columns from disk_scan.sh are ignored.
#   LOG_DIR (required): the proof folder; gets removed.csv (path,GB before,GB after,time,ls exit,batch),
#   df-batches.txt, run-log.md lines and held.tsv (rows skipped because a process had a file open).
# Refuses: paths outside $HOME, /private/tmp, /var/folders; protected paths and their parents
# (skills, bob state, Keychains, Bitwarden, Photos/Mail, transcripts); anything with a file open;
# anything a link in a bin folder, a LaunchAgent or a shell/settings file points into (held.tsv).
# Worktrees go through remove_worktrees_patch.sh instead, so their edits are saved first.
set -u
L=${1:?LIST.tsv}; B=${2:?BATCH}; P=${LOG_DIR:?set LOG_DIR to the proof folder}; mkdir -p "$P"
PROTECT=("$HOME/.claude/skills" "$HOME/.claude/projects" "$HOME/.local/state/bob" "$HOME/Library/Keychains"
  "$HOME/Library/Application Support/Bitwarden" "$HOME/Pictures"
  "$HOME/Library/Mail" "$HOME/Library/Messages" "$HOME/.ssh" "$HOME/.gnupg" "$HOME/.config")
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
echo "$(date +%T) before batch $B: $(df -H /System/Volumes/Data | tail -1)" >> "$P/df-batches.txt"
while IFS=$'\t' read -r g p _; do
  [ -n "$p" ] || continue
  case "$p" in "$HOME"/?*|/private/tmp/?*|/var/folders/?*) ;; *) log "SKIP outside the allowed roots: $p"; continue;; esac
  case "$p" in *..*) log "SKIP path with ..: $p"; continue;; esac
  hit=; for x in "${PROTECT[@]}"; do case "$p/" in "$x"/*) hit=$x;; esac; case "$x/" in "$p"/*) hit=$x;; esac; done
  [ -n "$hit" ] && { log "SKIP protected ($hit): $p"; continue; }
  [ -e "$p" ] || { log "gone before rm: $p"; continue; }
  if L_=$(linked_into "$p"); then log "HOLD linked from $L_: $p"; printf '%s\t%s\n' "$g" "$p" >> "$P/held.tsv"; continue; fi
  if [ -f "$p/.git" ]; then log "SKIP worktree, use remove_worktrees_patch.sh: $p"; continue; fi
  if [ -n "$(lsof +D "$p" 2>/dev/null | awk 'NR>1' | head -1)" ] || { [ -f "$p" ] && lsof -- "$p" >/dev/null 2>&1; }; then
    log "HOLD in use: $p"; printf '%s\t%s\n' "$g" "$p" >> "$P/held.tsv"; continue; fi
  kb=$(du -skx "$p" 2>/dev/null | cut -f1)
  /bin/rm -rf -- "$p"
  ls -- "$p" >/dev/null 2>&1; e=$?
  after=$( [ -e "$p" ] && du -skx "$p" | cut -f1 || echo 0)
  printf '"%s",%.3f,%.3f,%s,%s,%s\n' "$p" "$(echo "${kb:-0}*1024/1000000000" | bc -l)" "$(echo "$after*1024/1000000000" | bc -l)" "$(date +%T)" "$e" "$B" >> "$P/removed.csv"
done < "$L"
echo "$(date +%T) after batch $B: $(df -H /System/Volumes/Data | tail -1)" >> "$P/df-batches.txt"
