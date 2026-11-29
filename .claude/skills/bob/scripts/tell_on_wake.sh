#!/bin/bash
# Send one `bob tell` to a session on another Mac that sleeps with dark wakes (references/hosts.md, "The door", a
# sleeping Mac). Such a door shows its advert for under 40 s per wake and takes SSH in only some wakes, so a port poll
# every 15 s misses it. This reads this Mac's beacon.log every 1 s: on a new "heard <Mac> door" or "said hello to <Mac>
# door" line it runs `bob tell` at once, then every 3 s until it lands or that door "stopped announcing". It also tries
# every 60 s while the door's port answers. A try that gets no answer leaves the text in door/outbox/<member id>/, which
# nothing collects by itself, so each failed try's copy (same `to` and text, written since the try began) is removed:
# the session gets the message once. Logs each try with its time and the front app. Written twice by hand on
# 28-29 Oct 2026 (Bob: Cross-Mac Graph) before it lived here.
# Usage: tell_on_wake.sh "<Mac>" "<session>" MSG_FILE [MAX_S]     (MAX_S default 21600)
# Exit 0 sent, 3 not sent in MAX_S, 2 bad input. BOB (default bob) and BOB_BEACON_LOG change the command and the log.
set -u
[ $# -ge 3 ] || { echo "usage: tell_on_wake.sh \"<Mac>\" \"<session>\" MSG_FILE [MAX_S]" >&2; exit 2; }
MAC=$1 TO=$2 MSG=$3 MAX=${4:-21600} BOB=${BOB:-bob}
ST=${BOB_STATE:-$HOME/.local/state/bob} L=${BOB_BEACON_LOG:-${BOB_STATE:-$HOME/.local/state/bob}/beacon.log}
[ -r "$MSG" ] || { echo "no message file: $MSG" >&2; exit 2; }
ID=$(awk -v m="$MAC" '{ n = $0; sub(/^[^ ]+ [^ ]+ [^ ]+ /, "", n) } n == m { print $1; exit }' "$ST/door/members" 2>/dev/null)
read -r HOST PORT < <(python3 -c 'import json,sys; h=json.load(open(sys.argv[1])).get(sys.argv[2] + " door") or {}; print(h.get("host") or "-", h.get("port") or 0)' "$ST/hosts.json" "$MAC" 2>/dev/null || echo "- 0")
G=/usr/bin/grep; end=$((SECONDS + MAX)); seen=$(wc -l < "$L" 2>/dev/null || echo 0); active=0; last_nc=$SECONDS; tries=0
echo "# $(date '+%F %T') to \"$TO\" on \"$MAC\" (member ${ID:-?}, $HOST:$PORT): beacon.log line $seen, for up to $MAX s"
clean() {  # $1: epoch the try began
  [ -n "$ID" ] && [ -d "$ST/door/outbox/$ID" ] || return 0
  python3 - "$ST/door/outbox/$ID" "$1" "$TO" "$MSG" <<'PY'
import json, os, sys
d, t0, to, text = sys.argv[1], float(sys.argv[2]), sys.argv[3], open(sys.argv[4]).read()
for f in sorted(os.listdir(d)):
    p = os.path.join(d, f)
    try:
        r = json.load(open(p))
    except (OSError, ValueError):
        continue
    if os.path.getmtime(p) >= t0 and r.get('to') == to and r.get('text') == text:
        os.remove(p)
        print(f'# removed outbox copy {f}')
PY
}
try() {
  tries=$((tries + 1)); t0=$(date +%s)
  out=$("$BOB" tell --host "$MAC" "$TO" - < "$MSG" 2>&1); rc=$?
  echo "# $(date '+%T') try $tries ($1): exit $rc: $(echo "$out" | tail -1 | cut -c1-200)"
  [ $rc = 0 ] && { echo "# $(date '+%F %T') sent; front $(lsappinfo front 2>/dev/null)"; exit 0; }
  clean "$t0"
}
while [ $SECONDS -lt $end ]; do
  n=$(wc -l < "$L" 2>/dev/null || echo 0); [ "$n" -lt "$seen" ] && seen=$n
  if [ "$n" -gt "$seen" ]; then
    new=$(tail -n +$((seen + 1)) "$L" | head -n $((n - seen))); seen=$n
    if echo "$new" | $G -qF -e "heard $MAC door" -e "said hello to $MAC door"; then
      [ $active = 0 ] && echo "# $(date '+%T') beacon: $MAC door is up"; active=1
    fi
    if echo "$new" | $G -qF "$MAC door stopped announcing"; then
      [ $active = 1 ] && echo "# $(date '+%T') beacon: $MAC door stopped announcing"; active=0
    fi
  fi
  if [ $active = 1 ]; then try beacon; /bin/sleep 3; continue; fi
  if [ "$HOST" != - ] && [ $((SECONDS - last_nc)) -ge 60 ]; then
    last_nc=$SECONDS; nc -z -G 2 "$HOST" "$PORT" 2>/dev/null && try port
  fi
  /bin/sleep 1
done
echo "# $(date '+%F %T') not sent in $MAX s ($tries tries)"; exit 3
