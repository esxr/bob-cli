#!/bin/bash
# Read a release run's tests/run.sh log before `gh release create` (beside release_verify.sh). The rc53 suite
# (2bc5e00d2, 15 Nov 2026) read "1735 passed, 1 failed" with BOB_TEST_APP unset: 41 app sections printed "skip" and
# never ran. Checks: a count line; 0 skip lines, except a section named in ALLOW_SKIP_FILE (one exact section name per
# line, the text between "skip  " and its first ":", at most 3; each one is printed, and a section skipped at a locked
# screen must pass in an unlocked run before the release is Latest); every FAIL is in KNOWN (FAIL lines judged by hand; with no KNOWN there must be no FAIL), and the
# count line's "N failed" equals the FAIL rows.
# The build (esxr/bob#113): the log's header, `# bob tests in DIR (DATE, SHA, app PATH, release 0|1)`, ties it to a build.
# With SUITE_SHA set, the header's commit must be the start of SUITE_SHA; with SUITE_APP set (the BOB_TEST_APP binary
# path), the header's app must be SUITE_APP and the run a release run. Before #113 a log from another commit or another
# app passed (rc53 to rc57 each trusted a hand-picked full-rcNN.log). With neither set, one note line says so.
# Prints one ok/FAIL line per check and exits 1 on any FAIL.
# Lock skips (esxr/bob#114): a run at a locked screen prints its AX rows as skip lines with "the screen is locked" or
# "a locked screen" (#121). With
# UNLOCKED_LOG set (a BOB_TEST_ONLY rerun of those sections with the screen unlocked), each lock skip's "## " section must
# have 1 or more ok rows, 0 FAIL and 0 lock skips there, at the same commit and app as LOG's header; the lock skips then
# don't count as skip lines. With no UNLOCKED_LOG, it prints the BOB_TEST_ONLY pattern for that rerun. Before #114 rc55's
# 11 lock skips passed only by hand-written publish logic and a hand-run ul56.log.
# A full run (esxr/bob#116): a BOB_TEST_ONLY run prints "# only: ..." under its header, and LOG must have no such line.
# Before #116 a section run with BOB_TEST_RELEASE=1 and the right app ("44 passed, 0 failed") passed as the release suite.
# UNLOCKED_LOG may be a section run.
# Usage: [ALLOW_SKIP_FILE=FILE] [SUITE_SHA=SHA] [SUITE_APP=PATH] [UNLOCKED_LOG=FILE] suite_verify.sh LOG [KNOWN]
set -u
[ $# -ge 1 ] || { echo "usage: suite_verify.sh LOG [KNOWN]" >&2; exit 2; }
L=$1 K=${2:-} F=0
check() { if [ "$2" = 0 ]; then echo "ok    $1"; else echo "FAIL  $1"; F=1; fi; }
n=$(grep -E '^[0-9]+ passed, [0-9]+ failed' "$L" | tail -1)
[ -n "$n" ]; check "count line: ${n:-none}" $?
h=$(grep -m1 '^# bob tests in ' "$L")
hs=$(printf '%s' "$h" | sed -nE 's/^# bob tests in .* \([^,]+, ([0-9a-f]{7,40})[,)].*/\1/p')
ha=$(printf '%s' "$h" | sed -nE 's/.*, app (.*), release [01]\)$/\1/p'); hr=$(printf '%s' "$h" | sed -nE 's/.*, release ([01])\)$/\1/p')
if [ -n "${SUITE_SHA:-}" ]; then
  [ -n "$hs" ] && { [ "${SUITE_SHA#"$hs"}" != "$SUITE_SHA" ] || { [ ${#SUITE_SHA} -ge 7 ] && [ "${hs#"$SUITE_SHA"}" != "$hs" ]; }; }; check "suite ran at ${hs:-no commit in the header} (SUITE_SHA ${SUITE_SHA:0:12})" $?
fi
if [ -n "${SUITE_APP:-}" ]; then
  [ -n "$ha" ] && [ "$ha" = "$SUITE_APP" ]; check "suite ran app ${ha:-none named in the header} (SUITE_APP $SUITE_APP)" $?
  [ "$hr" = 1 ]; check "release run: ${hr:-not in the header} (BOB_TEST_RELEASE=1 wanted)" $?
fi
o=$(grep -m1 '^# only: ' "$L")
if [ -z "$o" ]; then check "full run: no \"# only:\" line" 0; else check "full run: a section run ($(printf '%s' "${o#\# }" | cut -c1-140))" 1; fi
[ -n "${SUITE_SHA:-}${SUITE_APP:-}" ] || echo "note  the build was not checked: set SUITE_SHA and SUITE_APP (header: ${h:-none})"
[ -z "${ALLOW_SKIP:-}" ] || { echo "FAIL  ALLOW_SKIP (a pattern) is gone: name sections in ALLOW_SKIP_FILE"; exit 1; }
s=$(grep '^skip' "$L")
if [ -n "${ALLOW_SKIP_FILE:-}" ]; then
  a=$(grep -v '^[[:space:]]*$' "$ALLOW_SKIP_FILE"); na=$(printf '%s' "$a" | grep -c .)
  [ "$na" -le 3 ]; check "allowed skip sections: $na (at most 3)" $?
  ok=$(printf '%s\n' "$s" | while IFS= read -r l; do sec=${l#skip  }; sec=${sec%%:*}
    printf '%s\n' "$a" | grep -qxF -- "$sec" && printf '%s\n' "$l"; done)
  no=$(printf '%s' "$ok" | grep -c .); [ "$no" -le 3 ]; check "allowed skip lines: $no (at most 3)" $?
  [ "$no" = 0 ] || printf '%s\n' "$ok" | cut -c1-150 | sed 's/^/      allowed: /'
  s=$(comm -23 <(printf '%s\n' "$s" | sort) <(printf '%s\n' "$ok" | sort))
fi
# esxr/bob#121: a lock skip says "the screen is locked" or "a locked screen" (dhax, shax, settings-scroll: 29 of rc57's 75)
LOCK='the screen is locked|a locked screen'
lk=$(awk -v lp="$LOCK" '/^## / { sec = substr($0, 4); next } /^skip/ && $0 ~ lp { print (sec == "" ? "(setup)" : sec) }' "$L" | awk '!seen[$0]++')
if [ -n "$lk" ]; then
  nl=$(grep '^skip' "$L" | grep -cE "$LOCK"); ns=$(printf '%s\n' "$lk" | grep -c .)
  if [ -n "${UNLOCKED_LOG:-}" ]; then
    U=$UNLOCKED_LOG; uh=$(grep -m1 '^# bob tests in ' "$U" 2>/dev/null)
    us=$(printf '%s' "$uh" | sed -nE 's/^# bob tests in .* \([^,]+, ([0-9a-f]{7,40})[,)].*/\1/p'); ua=$(printf '%s' "$uh" | sed -nE 's/.*, app (.*), release [01]\)$/\1/p')
    [ -n "$us" ] && [ "$us" = "$hs" ] && [ "$ua" = "$ha" ]; check "unlocked run at the suite's build: commit ${us:-none} app ${ua:-none} (suite: ${hs:-none} ${ha:-none})" $?
    while IFS= read -r sec; do
      read -r o f k <<< "$(awk -v s="$sec" -v lp="$LOCK" '/^## / { in_ = (substr($0, 4) == s); next }
        in_ && /^ok / { o++ } in_ && /^FAIL/ { f++ } in_ && /^skip/ && $0 ~ lp { k++ } END { printf "%d %d %d", o, f, k }' "$U" 2>/dev/null)"
      [ "$o" -ge 1 ] && [ "$f" = 0 ] && [ "$k" = 0 ]; check "unlocked run passes \"$sec\": ok $o, FAIL $f, lock skips $k" $?
    done <<< "$lk"
    s=$(printf '%s\n' "$s" | grep -vE "$LOCK"); echo "      $nl lock skip lines in $ns sections go to the unlocked run"
  else
    # each name up to its first ": tests/run.sh's filter names a section only that far (its name() cuts the source line
    # there) and matches by prefix, so a full name with a quote never selected it (rc57's "hey bob", esxr/bob#130)
    p=$(printf '%s\n' "$lk" | grep -vxF '(setup)' | sed 's/".*//' | grep . | awk '!seen[$0]++' | sed 's/[]\[\\.*^$+?(){}|]/\\&/g' | paste -sd'|' - | sed "s/'/'\\\\''/g")  # ERE-escaped, then shell-quoted
    echo "      $nl lock skip lines in $ns sections: rerun them unlocked with BOB_TEST_ONLY='$p' and pass that log as UNLOCKED_LOG"
  fi
fi
c=$(printf '%s' "$s" | grep -c '^skip'); [ "$c" = 0 ]; check "skip lines not allowed: $c" $?
[ "$c" = 0 ] || printf '%s\n' "$s" | cut -c1-150 | sed 's/^/      /'
nf=$(grep -c '^FAIL' "$L"); cf=$(printf '%s' "$n" | sed -E 's/.* ([0-9]+) failed.*/\1/')
[ -n "$n" ] && [ "$nf" = "$cf" ]; check "FAIL rows $nf = count line's ${cf:-?} failed" $?
x=$(comm -13 <( [ -n "$K" ] && cut -c1-90 "$K" | sort -u) <(grep '^FAIL' "$L" | cut -c1-90 | sort -u))
nx=$(printf '%s' "$x" | grep -c .); [ "$nx" = 0 ]; check "FAILs not in ${K:-KNOWN (none given, so every FAIL)}: $nx" $?
[ -z "$x" ] || printf '%s\n' "$x" | sed 's/^/      /'
exit $F
