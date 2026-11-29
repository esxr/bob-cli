#!/bin/bash
# bob-gate: the only program a controller's key may run on this Mac. bob-host.sh install writes each key
# into ~/.ssh/authorized_keys as `restrict,command="/bin/bash '<this file>'" <key>`, so sshd runs this
# instead of whatever the controller asked for, which arrives in SSH_ORIGINAL_COMMAND.
#
#   bob-ping   prints "bob-gate ok"
#   bob-hello  stdin: by=, at=, from= lines; writes the welcome file Bob shows
#   bob-spawn  stdin: one JSON request (from, by, reason, name, prompt, cwd, mode, model, effort). Bob (the
#              menu bar app) asks the person at this Mac, then Touch ID or their password, and starts the
#              session only on a yes. Prints its JSON answer; exit 0 started, 3 refused or failed.
set -u
support="$HOME/Library/Application Support/Bob Helper"
spool="$support/requests"

case ${SSH_ORIGINAL_COMMAND:-} in
  bob-ping)
    echo "bob-gate ok"
    ;;
  bob-hello)
    mkdir -p "$support"
    LC_ALL=C grep -E '^(by|at|from)=[^`$\\]{1,80}$' | head -3 > "$support/welcome.part"
    mv -f "$support/welcome.part" "$support/welcome"
    echo "bob-gate ok"
    ;;
  bob-spawn)
    mkdir -p "$spool"
    id=$(date +%Y%m%d-%H%M%S)-$$
    head -c 32768 > "$spool/$id.part" && mv -f "$spool/$id.part" "$spool/$id.json"
    # Bob as installed (or the older Bob Helper), started at login (--menu) or by a person; not a --snapshot run
    # BOB_TEST_NO_APP=1: tests/run.sh answers the spool itself; sshd passes no environment, so no caller can set it
    if [ "${BOB_TEST_NO_APP:-}" != 1 ] && ! pgrep -f '/Applications/Bob( Helper)?\.app/Contents/MacOS/Bob( Helper)?( --menu)?( -psn_[0-9_]+)?$' >/dev/null; then
      rm -f "$spool/$id.json"
      echo '{"approved": false, "started": false, "error": "Bob is not running on this Mac, so nobody can approve. Ask its owner to open Bob."}'
      exit 3
    fi
    for _ in $(seq 1 180); do
      if [ -f "$spool/$id.answer" ]; then
        cat "$spool/$id.answer"
        echo
        grep -q '"started" *: *true' "$spool/$id.answer"
        code=$?
        # bob holds a session it started for a controller, so Bob's window draws it with no attach step (bin/bob's
        # door_spawn writes the same row for a door member)
        [ $code = 0 ] && /usr/bin/python3 - "$spool/$id.json" "$HOME/.local/state/bob/registry.jsonl" <<'PY' 2>/dev/null
import json, os, sys, time
r = json.load(open(sys.argv[1]))
row = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'event': 'adopt', 'name': str(r['name']), 'origin': 'bob', 'from_mac': r.get('from')}
row.update({k: r[k] for k in ('group', 'cwd') if r.get(k)})
os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True)
with open(sys.argv[2], 'a') as f:
    f.write(json.dumps(row) + '\n')
PY
        rm -f "$spool/$id".*
        [ $code = 0 ] && exit 0 || exit 3
      fi
      sleep 1
    done
    rm -f "$spool/$id".*
    echo '{"approved": false, "started": false, "error": "nobody answered on this Mac within 3 minutes"}'
    exit 3
    ;;
  *)
    echo "bob-gate: this key may only run bob-ping, bob-hello and bob-spawn" >&2
    exit 1
    ;;
esac
