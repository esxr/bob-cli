#!/bin/bash
# Install TAG on this Mac with Bob's own updater and check that the graph feed moved to the new build (references/hosts.md,
# "Releasing a build the updater takes", step 6; esxr/bob#43, esxr/bob#112). update_when_free.sh does the wait and the
# `Bob --update`; this adds each updater line stamped to the ms and a feed sampler every 0.25 s from 10 s before the updater
# to 60 s after it, then the #43 bar: each old feed pid gone 5 s or less after "swap exchanged"; 1 feed in each of 3 reads at
# +30, +40 and +50 s; 0 processes with a /Applications/.Bob-*.app path in lsof txt at +50 s. Reads only: it ends no process.
# Gaps are taken on HH:MM:SS stamps as the signed difference nearest zero (within 12 h either way), so a swap and a gone line
# either side of 00:00 read right both ways. rc55 and rc56 copied this script by hand (install55.sh, install56.sh), and the
# plain difference read a feed gone 3.5 s after a 23:59:58 swap as -86396.5 s, a false "met".
# Usage: install_release.sh TAG [MAX_S] [--dry-run]     logs: $BOB_INSTALL_LOGS (default ~/Library/Caches/bob-install.noindex)
#        install_release.sh --bar LOG FEEDS "OLD_PIDS"   the bar again on a finished install's logs
#        install_release.sh --feeds                      the feed pids of BOB_APP (default /Applications/Bob.app)
# A feed is a `<BOB_APP>/Contents/MacOS/Bob --watch` process: a test build's feed from another path is not the installed
# Bob's (rc56, 18 Nov 02:38:42: a par job's hb-91p feed started 46 s after the swap, and a match on any `MacOS/Bob --watch`
# read 2 feeds at +50 s where the installed app ran 1).
# Exit: 0 bar met (or dry run), 1 bar not met, else update_when_free.sh's exit (3 never free).
set -u
bar() {  # bar LOG FEEDS OLD_PIDS
  /usr/bin/python3 - "$1" "$2" "$3" <<'PY'
import re, sys
L, F, old = open(sys.argv[1]).read(), open(sys.argv[2]).read().splitlines(), sys.argv[3].split()
def sec(s): h, m, x = s.split(':'); return int(h) * 3600 + int(m) * 60 + float(x)
def gap(a, b): return (sec(a) - sec(b) + 43200) % 86400 - 43200  # a - b, nearest zero
run = ('\n' + L).split('\n== install ')[-1]  # the last run in LOG
sw = [l.split()[0] for l in run.splitlines() if l.endswith('swap exchanged')]
gone = {}
for p in old:
    for l in F:
        if l.split()[:1] and p not in l.split()[2:]:
            gone[p] = l.split()[0]; break
reads = re.findall(r'^\+(\d+) s feeds: (.*)$', run, re.M)
txt = re.findall(r'mapping /Applications/\.Bob-\*\.app: (\d+)', run)
ok = True
if not sw or not old:
    print('NOT met: no "swap exchanged" line or no old feed'); ok = False
else:
    for p in old:
        if p not in gone:
            print(f'NOT met: old feed {p} still runs'); ok = False; continue
        d = gap(gone[p], sw[-1])
        print(f'{"met" if d <= 5 else "NOT met"}: old feed {p} gone {gone[p]}, {d:.2f} s after swap exchanged {sw[-1]} (5 s or less wanted)')
        ok = ok and d <= 5
if len(reads) != 3:
    print(f'NOT met: {len(reads)} feed reads (3 wanted)'); ok = False
for s, f in reads:
    n1 = len(f.split()) == 1
    print(f'{"met" if n1 else "NOT met"}: +{s} s: {len(f.split())} feed (1 wanted)'); ok = ok and n1
print(f'{"met" if txt == ["0"] else "NOT met"}: processes mapping /Applications/.Bob-*.app: {txt[-1] if txt else "?"} (0 wanted)'); ok = ok and txt == ['0']
print('== #43 bar all met' if ok else '== #43 bar NOT met')
sys.exit(0 if ok else 1)
PY
}
APP=${BOB_APP:-/Applications/Bob.app}; EXE=$APP/Contents/MacOS/Bob
feeds() { ps -axo pid=,command= | awk -v exe="$EXE" '$2 == exe && $3 == "--watch" {print $1}' | sort -n | tr '\n' ' '; }
[ "${1:-}" = --feeds ] && { feeds; echo; exit 0; }
if [ "${1:-}" = --bar ]; then
  [ $# -eq 4 ] || { echo 'usage: install_release.sh --bar LOG FEEDS "OLD_PIDS"' >&2; exit 2; }
  bar "$2" "$3" "$4"; exit $?
fi
[ $# -ge 1 ] || { echo "usage: install_release.sh TAG [MAX_S] [--dry-run]" >&2; exit 2; }
TAG=$1; shift; MAX=7200 DRY=
for a in "$@"; do case $a in --dry-run) DRY=1;; *) MAX=$a;; esac; done
D=${BOB_INSTALL_LOGS:-$HOME/Library/Caches/bob-install.noindex}; mkdir -p "$D" || exit 2
L=$D/install-$TAG.log F=$D/install-$TAG-feeds.log STOP=$D/install-$TAG.stop
command rm -f "$STOP"
/usr/bin/python3 - "$F" "$STOP" "$EXE" <<'PY' &
import subprocess, sys, time, re, os
out, stop, exe = sys.argv[1], sys.argv[2], sys.argv[3]; last = None
with open(out, 'w') as f:  # this run only: an older run's lines would mark a pid gone at their time
    while not os.path.exists(stop):
        ps = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout
        cur = ' '.join(sorted((w[0] for w in map(str.split, ps.splitlines()) if len(w) > 2 and w[1] == exe and w[2] == '--watch'), key=int))
        if cur != last:
            t = time.time(); f.write(time.strftime('%H:%M:%S', time.localtime(t)) + '.%03d feeds: %s\n' % (t % 1 * 1000, cur or 'none')); f.flush(); last = cur
        time.sleep(0.25)
PY
SP=$!
old=$(feeds); echo "== install $TAG start $(date '+%F %T') old feeds: $old menu: $(ps -axo pid=,command= | awk -v exe="$EXE" '$2 == exe && $3 == "--menu" {print $1}' | tr '\n' ' ')" >> "$L"
sleep 10
bash "$(dirname "$0")/update_when_free.sh" "$TAG" "$MAX" ${DRY:+--dry-run} 2>&1 | /usr/bin/python3 -u -c '
import sys, time
for l in sys.stdin:
    t = time.time(); print(time.strftime("%H:%M:%S", time.localtime(t)) + ".%03d " % (t % 1 * 1000) + l, end="")' >> "$L"
r=${PIPESTATUS[0]}; echo "== updater exit $r $(date +%T)" >> "$L"
if [ "$r" != 0 ] || [ -n "$DRY" ]; then touch "$STOP"; wait $SP; echo "updater exit $r${DRY:+ (dry run)}: no bar; log $L"; exit $r; fi
t0=$(date +%s)
for s in 30 40 50; do while [ $(( $(date +%s) - t0 )) -lt $s ]; do sleep 1; done; echo "+$s s feeds: $(feeds)" >> "$L"; done
n=$(lsof -nP -d txt -Fn 2>/dev/null | grep -cF "n$(dirname "$APP")/.Bob-"); echo "+50 s processes mapping /Applications/.Bob-*.app: $n" >> "$L"  # the bar reads this label; the folder is APP's
while [ $(( $(date +%s) - t0 )) -lt 60 ]; do sleep 1; done; touch "$STOP"; wait $SP
bar "$L" "$F" "$old" | tee -a "$L"; exit "${PIPESTATUS[0]}"
