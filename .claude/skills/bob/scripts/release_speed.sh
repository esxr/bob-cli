#!/bin/bash
# A release's speed check (references/hosts.md, "Releasing a build the updater takes", step 2, "Speed"; esxr/bob#124): the new
# build's idle rows against the last release's, 30 s each, at the lock screen, where no input or window reaches them.
# rc53 to rc57d each copied the last release's bench script by hand (rc53-rel-lock5.sh to rc57d-rel-lock5.sh in the bench
# cache: 6 copies, called by 8 chains), with only the name, the two apps and a log line changed, and the verdict tool
# (gate_rows.py) sat on a local branch never pushed. This is that script with its parts beside it: the row driver
# (drive_run_locked.py, from proofs/app-speed/occlusion), the 1 s watchdog (the bench's lib.sh timed() and buildwhy()) and
# the verdict (speed_rows.py, a copy of gate_rows.py).
#   run NAME NEW_APP BASE_APP  rows into DATA/NAME-new.jsonl and DATA/NAME-base.jsonl, new and base turn about, until
#                              BOB_SPEED_ROWS (default 5) count on each side; rows already in the files count (a run resumes).
#                              A row counts with no error, the same front app at both ends and 20 or fewer pointer events.
#                              Before each row: the lock screen in front and, for 20 s, no other bench (a test Bob, xctrace,
#                              look_check, a suite run), no build, no hold file and Spotlight under 50% CPU. During a row, a
#                              build, a hold, another bench or a front change voids it: the row's lines are cut and the
#                              reason goes to DATA/void.log. A side with 10 rows and too few counted stops the run (the
#                              copies looped on: their stop needed 10 rows on both sides).
#   verdict NAME [NAME...]     the table (speed_rows.py): a measure fails when the new median is 10% or more above base and
#                              the gap is wider than either side's spread (max - min); fewer than 3 counted a side is no verdict.
# DATA is BOB_SPEED_DATA (default ~/Library/Caches/bob-release-speed.noindex/data). The hold file is BOB_SPEED_HOLD (default
# ~/Library/Caches/bob-speed.noindex/hold, the bench lanes' own). BOB_SPEED_WAIT (else RL_WAIT, default 0) is how many
# seconds run waits for a locked, clear screen before a row. BOB_SPEED_PROBE, BOB_SPEED_DRIVE and BOB_SPEED_CLEAR are for the
# rows (tests/release_speed_rows.sh): a file "FRONT MDS BUILD [OTHERS]" read in place of lsappinfo, Spotlight's CPU, the
# build check and ps (FRONT "lock" is the lock screen); a stand-in driver; and the clear check's count and gap (default "10 2").
# BOB_SPEED_PS (the rows): a folder whose files "comm" and "command" stand in for `ps -axo comm=` and `ps -axo command=`.
# Exit: run 0 rows done; 2 usage, a missing app, or both apps one build; 3 deferred (no locked, clear screen within the
#       wait); 5 stopped (a side has 10 rows with too few counted). verdict 0 pass; 1 a measure fails; 4 no verdict; 2 usage.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
DATA=${BOB_SPEED_DATA:-$HOME/Library/Caches/bob-release-speed.noindex/data}; export BOB_SPEED_DATA=$DATA
usage() { echo "usage: release_speed.sh run NAME NEW_APP BASE_APP | release_speed.sh verdict NAME [NAME...]" >&2; exit 2; }
case ${1:-} in
  verdict) shift; [ $# -ge 1 ] || usage; exec /usr/bin/python3 "$HERE/speed_rows.py" "$@";;
  run) [ $# = 4 ] || usage;;
  *) usage;;
esac
F=$2; N=${3%/}; H=${4%/}
case $F in ''|*/*|*' '*) usage;; esac
for a in "$N" "$H"; do [ -x "$a/Contents/MacOS/Bob" ] || { echo "no app binary in $a" >&2; exit 2; }; done
ver() { /usr/libexec/PlistBuddy -c 'Print CFBundleVersion' "$1/Contents/Info.plist" 2>/dev/null || echo unknown; }
VN=$(ver "$N"); VH=$(ver "$H")
[ "$VN" != "$VH" ] || { echo "new and base are one build ($VN): nothing to compare" >&2; exit 2; }
HOLD=${BOB_SPEED_HOLD:-$HOME/Library/Caches/bob-speed.noindex/hold}; NW=${BOB_SPEED_ROWS:-5}
WAIT=${BOB_SPEED_WAIT:-${RL_WAIT:-0}}; DRIVE=${BOB_SPEED_DRIVE:-$HERE/drive_run_locked.py}
read -r CN CG <<< "${BOB_SPEED_CLEAR:-10 2}"
KILLPAT="$H/Contents/MacOS/Bob|$N/Contents/MacOS/Bob"
# 21 Nov 2026 03:1x (Bob: Dev Lane Perf): another bench is a program, never text in an argument. The old grep of each
# whole command line matched ~30 tmux and claude processes of fix sessions whose goal text names tests/run.sh, and the
# rc63 speed rows deferred at 03:03:49. otherbench COMMS COMMANDS: a test Bob by its program path (not /Applications,
# not the two apps here); xctrace record, a shell running tests/run.sh, or python running look_check*.py by the start.
otherbench() { grep -E '/Bob\.app/Contents/MacOS/Bob$' "$1" | grep -v -E '^/Applications/' | grep -v -F "$N/" | grep -v -F "$H/"
  grep -E '^[^ ]*xctrace record|^(/[^ ]*/)?(ba|z)?sh (\./)?([^ ]*/)?tests/run\.sh( |$)|^([^ ]*/)?[Pp]ython[0-9.]* ([^ ]*/)?look_check[^ ]*\.py' "$2"; }
PROBE=${BOB_SPEED_PROBE:-}
if [ -n "$PROBE" ]; then
  front() { awk '{print $1; exit}' "$PROBE"; }; LOCK=lock
  mds() { awk '{print $2 + 0; exit}' "$PROBE"; }
  builds() { [ "$(awk '{print $3; exit}' "$PROBE")" = 1 ]; }
  buildwhy() { echo "a stand-in build"; }
  others() { if [ -n "${BOB_SPEED_PS:-}" ]; then otherbench "$BOB_SPEED_PS/comm" "$BOB_SPEED_PS/command"
    else awk '{ $1 = $2 = $3 = ""; sub(/^ +/, ""); if ($0 != "") print; exit }' "$PROBE"; fi; }
  idle() { echo 0; }
else
  front() { lsappinfo front; }
  # 17 Nov 20:1x (Bob: Issues): loginwindow's ASN changes with a restart (0x1001, then 0x2002), so it is read, never fixed
  LOCK="$(lsappinfo find bundleid=com.apple.loginwindow | sed 's/-".*//; s/$/:/')"
  mds() { local p; p=$(pgrep -x mds_stores | head -1); [ -n "$p" ] && ps -o pcpu= -p "$p" | awk '{print int($1)}' || echo 0; }
  builds() { pgrep -f '(/bin/)?bash (\./)?helper/build\.sh' >/dev/null || pgrep -x swift-frontend >/dev/null || { ps -axo command | grep -E '/xcodebuild( |$)' | grep -v -E 'test-without-building|grep' | grep -q . ; }; }
  # buildwhy (Bob: Issues, 18 Nov 08:1x): the process that made builds() true, in its order, with its parent; the old reason
  # printed the first pgrep line, often the iPhone runner's test-without-building xcodebuild
  buildwhy() { local p pp; p=$(pgrep -f '(/bin/)?bash (\./)?helper/build\.sh' | head -1)
    [ -z "$p" ] && p=$(pgrep -x swift-frontend | head -1)
    [ -z "$p" ] && p=$(ps -axo pid=,command= | grep -E '/xcodebuild( |$)' | grep -v -E 'test-without-building|grep' | awk 'NR==1{print $1}')
    [ -z "$p" ] && { echo "gone before the read"; return; }
    pp=$(ps -o ppid= -p "$p" | tr -d ' ')
    echo "$p $(ps -o command= -p "$p" | cut -c1-80) (parent $pp $(ps -o command= -p "${pp:-1}" | cut -c1-60))"; }
  others() { otherbench <(ps -axo comm=) <(ps -axo command=); }
  idle() { ioreg -c IOHIDSystem -d 4 | awk '/HIDIdleTime/ {print int($NF/1e9); exit}'; }
fi
# 17 Nov 22:0x (Bob: Issues): the clear check names what failed, so a deferral is not read as the front app
clear20() { local i; for i in $(seq 1 "$CN"); do why=""; [ -z "$(others)" ] || why="others: $(others | head -1 | cut -c1-120)"; [ "$(mds)" -lt 50 ] || why="$why mds $(mds)"; [ ! -e "$HOLD" ] || why="$why hold"; ! builds || why="$why a build"; [ -z "$why" ] || return 1; sleep "$CG"; done; }
timed() {  # timed OUT CMD...: one row under the 1 s watchdog; the row's exit code when clean, 9 when void
  local out=$1; shift
  local n0=0 f0 why= job k
  [ -f "$out" ] && n0=$(grep -c '' "$out")
  f0=$(front)
  "$@" &
  job=$!
  while kill -0 $job 2>/dev/null; do
    if builds; then why="a build started: $(buildwhy)"
    elif [ -e "$HOLD" ]; then why="a hold came"
    elif [ -n "$(others)" ]; then why="another bench: $(others | head -1 | cut -c1-120)"
    elif [ "$(front)" != "$f0" ]; then why="the front changed: $f0 -> $(front)"
    fi
    if [ -n "$why" ]; then
      pkill -TERM -P $job 2>/dev/null; kill $job 2>/dev/null
      pkill -f "$KILLPAT" 2>/dev/null
      wait $job 2>/dev/null
      if [ -f "$out" ] && [ "$(grep -c '' "$out")" -gt "$n0" ]; then
        # awk, not lib.sh's head -n: macOS head refuses a count of 0, so a void first row was never cut and counted
        awk -v n="$n0" 'NR <= n' "$out" > "$out.cut" && /bin/mv -f "$out.cut" "$out"
      fi
      echo "VOID $(date +%T) ($(basename "$out")): $why; the row's lines were cut" | tee -a "$DATA/void.log" >&2
      return 9
    fi
    for k in 1 2 3 4 5 6 7 8 9 10; do kill -0 $job 2>/dev/null || break; sleep 0.1; done  # the checks run each 1 s; the end shows in 0.1 s
  done
  wait $job
}
valid() { /usr/bin/python3 -c "
import json, sys
n = 0
try:
    for l in open(sys.argv[1]):
        r = json.loads(l)
        n += 'error' not in r and r.get('front_before') == r.get('front_after') and (r.get('effect') or {}).get('pointer_events', 0) <= 20
except FileNotFoundError: pass
print(n)" "$DATA/$F-$1.jsonl"; }
have() { [ -f "$DATA/$F-$1.jsonl" ] || { echo 0; return; }; grep -c . "$DATA/$F-$1.jsonl"; }
mkdir -p "$DATA"
echo "== release_speed start $(date +%T): $F, new build $VN ($N), base build $VH ($H), $NW counted a side, idle rows at the lock screen; front $(front), load $(sysctl -n vm.loadavg)"
last=base
while [ "$(valid base)" -lt "$NW" ] || [ "$(valid new)" -lt "$NW" ]; do
  for s in base new; do
    if [ "$(have $s)" -ge 10 ] && [ "$(valid $s)" -lt "$NW" ]; then
      echo "stopped $(date +%T): $s has $(have $s) rows and $(valid $s) counted, fewer than $NW; rows: base $(valid base) counted of $(have base), new $(valid new) of $(have new)"; exit 5; fi
  done
  w0=$(date +%s); until why=; [ "$(front)" = "$LOCK" ] && clear20 && [ "$(front)" = "$LOCK" ]; do
    [ $(( $(date +%s) - w0 )) -ge "$WAIT" ] && { echo "deferred $(date +%T): front $(front), not the lock screen or not clear (${why:-front}), after $WAIT s; rows so far: base $(valid base) new $(valid new)"; exit 3; }
    sleep 10; done
  nb=$(valid base); nn=$(valid new)
  if [ "$nn" -lt "$nb" ] || { [ "$nn" = "$nb" ] && [ $last = base ]; }; then t=new; B=$N; else t=base; B=$H; fi
  [ "$(valid $t)" -ge "$NW" ] && { [ $t = new ] && t=base B=$H || t=new B=$N; }
  r=$(( $(have $t) + 1 )); last=$t; i0=$(idle)
  timed "$DATA/$F-$t.jsonl" env BOB_PERF_QUIET=1 /usr/bin/python3 "$DRIVE" --bob "$B" --out "$DATA/$F-$t.jsonl" --rounds $r --secs "${BOB_SPEED_SECS:-30}" --only idle > /dev/null 2>&1
  [ $? = 9 ] && { tail -1 "$DATA/void.log"; continue; }
  /usr/bin/python3 -c "
import json, sys
r = [json.loads(l) for l in open(sys.argv[1])][-1]
print(f\"row {sys.argv[2]} {sys.argv[3]}: cpu {r.get('cpu_ms_per_s', 0) / 10:.2f}% wake {r.get('wakeups_per_s', 0):.2f} passes {r.get('busy_n')} frames {r.get('frames')} pointer {(r.get('effect') or {}).get('pointer_events', 0)} load {r.get('load', 0):.1f} front {r.get('front_before')} -> {r.get('front_after')} hid idle at start {sys.argv[4]} s {r.get('error', '')}\")" "$DATA/$F-$t.jsonl" $r "$t $F" "$i0"
  pp=$(pgrep -x PerfPowerServices | head -1); echo "  PerfPowerServices ${pp:-none} cpu $( [ -n "$pp" ] && ps -o pcpu= -p "$pp" | tr -d ' ' || echo 0)% (rows judge Bob's own pids only)"
done
echo "rows $F: base $(valid base) counted of $(have base), new $(valid new) of $(have new)"
echo "== release_speed end $(date +%T): $F rows done; the verdict: release_speed.sh verdict $F"
