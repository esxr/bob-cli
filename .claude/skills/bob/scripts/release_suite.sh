#!/bin/bash
# A release build's full suite and the unlocked rerun of its lock-skipped sections (references/hosts.md, "Releasing a build
# the updater takes", step 2; esxr/bob#123). rc55 to rc57 each copied the last release's suite and rerun scripts by hand
# (suite57.sh; ul55.sh, ul55r2.sh, ul57.sh; ulwatch55.sh, ulwatch55r2.sh, ulwatch57.sh), and the copies missed KNOWN,
# SUITE_SHA and SUITE_APP and counted one of the two lock-skip wordings (esxr/bob#121). Both verbs read the build through
# the skill's own suite_verify.sh (beside this file), with KNOWN and ALLOW_SKIP_FILE from env.
#   run SHA APP WORKTREE LOG     WORKTREE must be a clean, full checkout at SHA (2 rows read proofs/mac-graphs/spread.py).
#                                With no helper/.venv/bin/dmgbuild there, run makes that venv as helper/build.sh does, with
#                                its pin (esxr/bob#131: a fresh worktree has none, so "dmg window" skipped), else exit 7.
#                                The full suite with BOB_TEST_RELEASE=1 BOB_TEST_APP=APP at nice 10 into LOG, ended at once
#                                when a test app (a path under WORKTREE, /tmp, /var/folders or ~/Library/Caches)
#                                comes to the front; then suite_verify.sh LOG [KNOWN] with SUITE_SHA and SUITE_APP. When the
#                                run had lock skips, the checker prints the rerun's BOB_TEST_ONLY pattern.
#   unlocked SHA APP WORKTREE LOG OUT
#                                Only with the screen unlocked and untouched (front app not loginwindow, idle 120 s or
#                                more), else exit 9 at once: the lock-skipped sections of LOG, rerun into OUT (void, exit 9,
#                                when a test app, by the same paths, takes the front, the screen locks, or the person is
#                                back, idle under 60 s; the menu Bob may be in front: it takes the front for each question,
#                                esxr/bob#128); then
#                                suite_verify.sh LOG [KNOWN] with UNLOCKED_LOG=OUT, SUITE_SHA and SUITE_APP.
#   watch SHA APP WORKTREE LOG OUT
#                                The unlocked verb at each away gap (every BOB_RS_POLL s, default 15: the front app not
#                                loginwindow, its path not a test path, idle 120 s or more, no tests lock BOB_RS_TESTLOCK,
#                                default /tmp/bob-tests.lock), again BOB_RS_RETRY s (60) after each 9, until it exits 0 or
#                                1, or 9 after BOB_RS_WAIT s (21600). BOB_RS_AWAKE=1 holds the display awake (caffeinate -d
#                                -w on this pid) for the whole watch: only on the owner's yes. With RUNQ_LOG, each run
#                                writes "start par RUNQ_NAME HH:MM:SS" and "end par RUNQ_NAME exit N HH:MM:SS" there; the
#                                suite itself gets neither variable
#                                (esxr/bob#129: rc55 and rc57 each wrote this loop by hand, 6 watchers, and the copies drifted).
#   sections LOG                 the BOB_TEST_ONLY pattern of LOG's lock-skipped sections, one line (none: no line), from
#                                suite_verify.sh; runs nothing.
# APP is the build's Bob.app or its binary. BOB_RS_PROBE names a file whose one line "FRONT IDLE PATH" stands in for the
# front app, the idle seconds and the front app's path (the rows only).
# Exit: 0 suite_verify.sh passed (unlocked: also with no lock skips to rerun); 1 it did not; 2 usage; 7 the worktree, the
#       app or LOG is wrong; 8 (run) the front guard ended the suite; 9 (unlocked) not away, or the rerun was void;
#       (watch) no rerun passed or failed in BOB_RS_WAIT s.
set -u
V=${1:-}; [ "$V" = run ] && [ $# = 5 ] || { { [ "$V" = unlocked ] || [ "$V" = watch ]; } && [ $# = 6 ]; } || { [ "$V" = sections ] && [ $# = 2 ]; } \
  || { echo "usage: release_suite.sh run SHA APP WORKTREE LOG | unlocked|watch SHA APP WORKTREE LOG OUT | sections LOG" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd); SV=$HERE/suite_verify.sh; LOCK='the screen is locked|a locked screen'
pattern() { bash "$SV" "$1" 2>/dev/null | sed -nE "s/.*rerun them unlocked with BOB_TEST_ONLY='(.*)' and pass that log as UNLOCKED_LOG\$/\1/p" | sed "s/'\\\\''/'/g"; }
if [ "$V" = sections ]; then [ -s "$2" ] || { echo "no suite log at $2" >&2; exit 7; }; pattern "$2"; exit 0; fi
m=MacOS; APP=${3%/}; case $APP in *.app) APP=$APP/Contents/$m/Bob;; esac
W=${4%/}; LOG=$5; OUT=${6:-}; T=tests; T=$T/run.sh
[ -x "$APP" ] || { echo "no app binary at $APP" >&2; exit 7; }
SHA=$(git -C "$W" rev-parse --verify -q "$2^{commit}") || { echo "no commit $2 in $W" >&2; exit 7; }
probe() {  # FRONT IDLE PATH
  if [ -n "${BOB_RS_PROBE:-}" ]; then cat "$BOB_RS_PROBE"; return; fi
  local a p; a=$(lsappinfo front); p=$(lsappinfo info -only pid "$a" | tr -dc '0-9')
  printf '%s %s %s\n' "$(lsappinfo info -only name "$a" | tr -d '\n' | sed 's/.*="//;s/"$//' | tr ' ' '_')" \
    "$(ioreg -c IOHIDSystem | awk '/HIDIdleTime/ {print int($NF/1000000000); exit}')" "$(ps -o comm= -p "${p:-0}" 2>/dev/null | tr ' ' '_')"
}
testp() { case "$1" in "$W"/*|/tmp/*|/private/tmp/*|/var/folders/*|/private/var/folders/*|"$HOME"/Library/Caches/*) return 0;; esac; return 1; }
suite() {  # ONLY OUTLOG GUARD: the suite in WORKTREE, polled every 0.5 s; GUARD run: a test app in front; unlocked: a test app in front or idle < 60
  # Every BOB_TEST_* the caller has goes (an inherited BOB_TEST_ONLY made a "full" run a section run, BOB_TEST_PART skips
  # the section filter, BOB_TEST_REPO tests another tree: gate123, 18 Nov 2026); then this run's own, one word each.
  # RUNQ_LOG and RUNQ_NAME go too: the rc59 rerun's own rows got them and wrote "end par ul59" into the queue log, so a
  # hold took the run as ended (19 Nov 2026 03:45).
  local u=() e=() v; for v in $(compgen -e); do case $v in BOB_TEST_*|RUNQ_LOG|RUNQ_NAME) u+=(-u "$v");; esac; done
  [ -z "$1" ] || e=("BOB_TEST_ONLY=$1")
  ( cd "$W" && exec perl -e 'setpgrp(0,0); exec @ARGV' env ${u[@]+"${u[@]}"} ${e[@]+"${e[@]}"} BOB_TEST_REPO="$W" BOB_TEST_RELEASE=1 \
      BOB_TEST_APP="$APP" nice -n 10 bash $T ) > "$2" 2>&1 &
  local pid=$! why="" f i p
  # the first look waits 0.5 s too: a look at once killed a guarded run before the suite wrote a line, so its rows read 8
  # starts of 9 under load (gate129 k2 env:0, 18 Nov 2026 12:08)
  while sleep 0.5; kill -0 $pid 2>/dev/null; do
    read -r f i p <<< "$(probe)"
    # a test app by its path in both modes; by its name ("Bob") the unlocked rerun also voided on the menu Bob, which takes
    # the front for each question while the owner is away (18 Nov 2026: 10 question windows, so rc57's rerun never ran; #128)
    testp "$p" && why="a test app is in front ($f, $p)"
    [ "$3" = unlocked ] && [ -z "$why" ] && [ "${i:-0}" -lt 60 ] && why="the person is back (front $f, idle ${i}s)"
    # the screen can lock mid-run (auto-lock about 20 min after the last touch: 18 Nov 10:55:40, 18 s into rc57's rerun):
    # rows behind a lock print lock skips, so the run is void, not failed
    [ "$3" = unlocked ] && [ -z "$why" ] && [ "$f" = loginwindow ] && why="the screen locked (front loginwindow, idle ${i}s)"
    [ -n "$why" ] && { kill -TERM -$pid 2>/dev/null; sleep 1; kill -KILL -$pid 2>/dev/null; break; }
  done
  wait $pid; local code=$?
  [ -z "$why" ] || { echo "VOID $(date +%T): $why; the run was stopped"; return 99; }
  echo "suite exit $code $(date +%T): $(grep -cE '^ok ' "$2") ok, $(grep -cE '^FAIL' "$2") FAIL, $(grep -c '^skip' "$2") skip, $(grep '^skip' "$2" | grep -cE "$LOCK") lock skips; $(grep -E '^[0-9]+ passed' "$2" | tail -1)"
}
verify() {  # suite_verify.sh on LOG with the build and env files
  SUITE_SHA=$SHA SUITE_APP=$APP bash "$SV" "$LOG" ${KNOWN:+"$KNOWN"}; local e=$?; echo "suite_verify.sh exit $e"; return $e
}
if [ "$V" = run ]; then
  [ -z "$(git -C "$W" status --porcelain)" ] || { echo "$W has changes: the suite runs only on a clean checkout" >&2; exit 7; }
  [ "$(git -C "$W" rev-parse HEAD)" = "$SHA" ] || { echo "$W is at $(git -C "$W" rev-parse --short HEAD), not $SHA" >&2; exit 7; }
  [ "$(git -C "$W" config --bool core.sparseCheckout 2>/dev/null)" != true ] && [ -f "$W/proofs/mac-graphs/spread.py" ] \
    || { echo "$W is a sparse checkout or lacks proofs/mac-graphs/spread.py (2 rows read it): run git sparse-checkout disable" >&2; exit 7; }
  # esxr/bob#131: helper/.venv is in .gitignore and only helper/build.sh makes it (the first time it builds a DMG), so a fresh
  # worktree has none and the "dmg window" rows skip after the whole suite (rc58, 18 Nov 2026: 49 min, 3031 ok, then
  # suite_verify's one FAIL). Make it here as helper/build.sh does, with build.sh's own pin, before the suite starts.
  pin=$(grep -oE 'dmgbuild==[0-9.]+' "$W/helper/build.sh" 2>/dev/null | head -1)
  if [ -n "$pin" ] && [ ! -x "$W/helper/.venv/bin/dmgbuild" ]; then
    echo "making $W/helper/.venv as helper/build.sh does ($pin)"
    { python3 -m venv "$W/helper/.venv" && "$W/helper/.venv/bin/pip" install -q "$pin"; } >&2 && [ -x "$W/helper/.venv/bin/dmgbuild" ] \
      || { echo "could not make $W/helper/.venv with $pin (pip needs the network once), so the dmg window rows would skip" >&2; exit 7; }
  fi
  read -r f i p <<< "$(probe)"
  echo "== release_suite run $(date '+%F %T'): $SHA, app $APP, worktree $W, front $f, idle ${i}s$([ "$f" = loginwindow ] && echo '; the screen is locked, so AX rows print lock skips for the unlocked verb')"
  suite "" "$LOG" run; [ $? = 99 ] && exit 8
  verify; exit $?
fi
[ -s "$LOG" ] || { echo "no suite log at $LOG" >&2; exit 7; }
if [ "$V" = watch ]; then
  TL=${BOB_RS_TESTLOCK:-/tmp/bob-tests.lock}; end=$(( $(date +%s) + ${BOB_RS_WAIT:-21600} )); n=0; e=9; said=; cf=
  if [ "${BOB_RS_AWAKE:-0}" = 1 ]; then caffeinate -d -w $$ & cf=$!; echo "caffeinate -d -w $$: pid $cf (BOB_RS_AWAKE=1)"; fi
  echo "== release_suite watch $(date '+%F %T'): $SHA, poll ${BOB_RS_POLL:-15} s, retry ${BOB_RS_RETRY:-60} s, until $(date -r $end +%T)"
  while [ "$(date +%s)" -lt $end ]; do
    read -r f i p <<< "$(probe)"
    if [ "$f" != loginwindow ] && ! testp "$p" && [ "${i:-0}" -ge 120 ] && [ ! -e "$TL" ]; then
      n=$((n + 1)); said=; echo "away $(date +%T): front $f ($p), idle ${i}s; run $n"
      [ -z "${RUNQ_LOG:-}" ] || echo "start par ${RUNQ_NAME:-unlocked} $(date +%T)" >> "$RUNQ_LOG"
      bash "$0" unlocked "$2" "$3" "$4" "$5" "$6"; e=$?
      [ -z "${RUNQ_LOG:-}" ] || echo "end par ${RUNQ_NAME:-unlocked} exit $e $(date +%T)" >> "$RUNQ_LOG"
      echo "run $n exit $e $(date +%T)"; [ $e = 9 ] || break; sleep "${BOB_RS_RETRY:-60}"
    else
      [ "$said" = "$f $p" ] || { said="$f $p"; echo "$(date +%T) no gap: front $f ($p), idle ${i}s$([ -e "$TL" ] && echo ', tests lock held')"; }
      sleep "${BOB_RS_POLL:-15}"
    fi
  done
  [ -z "$cf" ] || kill $cf 2>/dev/null
  [ $e = 9 ] && echo "== no rerun passed or failed in ${BOB_RS_WAIT:-21600} s ($n runs)"
  exit $e
fi
read -r f i p <<< "$(probe)"
{ [ "$f" != loginwindow ] && [ "${i:-0}" -ge 120 ]; } || { echo "not away $(date +%T): front $f, idle ${i}s (the rerun needs the screen unlocked and untouched)"; exit 9; }
pat=$(pattern "$LOG")
[ -n "$pat" ] || { echo "no lock skips in $LOG: nothing to rerun"; verify; exit $?; }
echo "== release_suite unlocked $(date '+%F %T'): $SHA, sections $pat, front $f, idle ${i}s"
suite "$pat" "$OUT" unlocked; [ $? = 99 ] && exit 9
echo "lock skips left in the rerun: $(grep '^skip' "$OUT" | grep -cE "$LOCK") (0 wanted)"
UNLOCKED_LOG=$OUT verify; exit $?
