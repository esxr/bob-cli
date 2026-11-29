#!/bin/bash
# Move this Mac's Bob to TAG with its own updater (references/hosts.md, "Releasing a build the updater takes", step 6),
# only when Bob is not the front app and no question waits in a Bob window, on 2 checks 5 s apart: `Bob --update`
# quits the running Bob (which owns any open Bob window) and refuses while a question waits (Update.swift question()).
# A waiting question is a *.json in ~/.local/state/bob/decide/<session>/ with questions, a live pid (or none) and no
# <id>.answer beside it (BOB_DECIDE_DIR for another folder). Logs the front app before and after, every updater line
# and CFBundleVersion before and after. Checks every 5 s, up to MAX_S (default 7200). --dry-run waits the same way,
# then prints the command instead of running it. Exit 0 updated (or dry run), 3 never free, else the updater's exit.
# Rewritten by hand for rc18, rc20, rc22 and rc23 (27-28 Oct 2026) before it lived here.
# Usage: update_when_free.sh TAG [MAX_S] [--dry-run]
set -u
[ $# -ge 1 ] || { echo "usage: update_when_free.sh TAG [MAX_S] [--dry-run]" >&2; exit 2; }
TAG=$1; shift; MAX=7200 DRY=0
for a in "$@"; do case $a in --dry-run) DRY=1;; *) MAX=$a;; esac; done
APP=${BOB_APP:-/Applications/Bob.app}
name() { lsappinfo info -only name "$(lsappinfo front)" 2>/dev/null | sed 's/.*=//; s/"//g'; }
waits() { python3 - <<'EOF'
import json, os
root = os.environ.get('BOB_DECIDE_DIR') or os.path.expanduser('~/.local/state/bob/decide')
n = 0
for sid in (sorted(os.listdir(root)) if os.path.isdir(root) else []):
    d = os.path.join(root, sid)
    for f in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
        if not f.endswith('.json'):
            continue
        try:
            r = json.load(open(os.path.join(d, f)))
        except (OSError, ValueError):
            continue
        if not isinstance(r, dict) or not r.get('questions') or os.path.exists(os.path.join(d, f"{r.get('id')}.answer")):
            continue
        pid = r.get('pid') or 0
        if pid > 0:
            try:
                os.kill(pid, 0)
            except PermissionError:
                pass
            except OSError:
                continue
        n += 1
print(n)
EOF
}
free() { [ "$(name)" != Bob ] && [ "$(waits)" = 0 ]; }
ver() { defaults read "$APP/Contents/Info" CFBundleVersion 2>/dev/null; }
echo "# $(date '+%F %T') before: CFBundleVersion $(ver), front $(name), $(waits) waiting"
end=$((SECONDS + MAX))
while [ $SECONDS -lt $end ]; do
  if free; then
    /bin/sleep 5
    if free; then
      echo "# $(date '+%T') front $(name) $(lsappinfo front), 0 waiting: $APP/Contents/MacOS/Bob --update --tag $TAG"
      [ $DRY = 1 ] && { echo "# dry run: not run"; exit 0; }
      "$APP/Contents/MacOS/Bob" --update --tag "$TAG" 2>&1; rc=$?
      echo "# $(date '+%T') Bob --update exit $rc"
      /bin/sleep 3
      echo "# $(date '+%T') front after: $(name) $(lsappinfo front)"
      echo "# $(date '+%F %T') after: CFBundleVersion $(ver)"
      exit $rc
    fi
  fi
  /bin/sleep 5
done
echo "# $(date '+%F %T') not free in $MAX s; not updated"; exit 3
