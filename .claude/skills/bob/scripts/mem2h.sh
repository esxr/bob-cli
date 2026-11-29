#!/bin/bash
# A release's memory check (references/hosts.md, "Releasing a build the updater takes", step 2, "Memory"; esxr/bob#117): the new build
# idle beside the last release for 2 h in the same load, each headless (`--perf idle`) with its own home, and each one's
# footprint (proc_pid_rusage, phys_footprint, as bin/bob reads it) every 5 min. Bars: "verdict" MET when the run is 2 h or
# more and new MB/h <= 20; "goal bar" MET when 2 h or more and new MB/h <= base MB/h + 0.5; under 2 h both read PARTIAL.
# Guards: a test Bob in front ends the readings; a show window from the menu Bob (a window titled "Bob" or untitled) after a
# launch stops the run. rc54 to rc57 each copied this by hand (fp2h-rc54.sh to fp2h-rc57.sh, only names and shas changed), and
# rc57's first copy named 11c06403c, a build that never made an app. The log's start line names each app's CFBundleVersion,
# and the verdict's names default to them.
# Usage: mem2h.sh NEW_APP BASE_APP [LOG]        MEM2H_MIN minutes of readings (default 121), then the verdict
#        mem2h.sh --verdict LOG [NEW BASE]      the verdict on a finished log (names: the start line's builds, else new, base)
# Exit: 0 both bars met; 1 a bar not met, PARTIAL or too few readings; 2 usage or a missing app; 3 a guard stopped the run.
set -u
verdict() {  # verdict LOG NEW BASE
  /usr/bin/python3 - "$@" <<'PY'
import re, sys
L, new, base = sys.argv[1], sys.argv[2], sys.argv[3]
rows = [l for l in open(L) if re.match(r'\d\d:\d\d:\d\d \+\d+ min: new', l)]
pts = [(int(re.search(r'\+(\d+) min', l).group(1)), re.search(r'new ([\d.]+|gone)', l).group(1), re.search(r'base ([\d.]+|gone)', l).group(1)) for l in rows]
pts = [(m, float(a), float(b)) for m, a, b in pts if a != 'gone' and b != 'gone']
if len(pts) < 2 or pts[-1][0] == pts[0][0]: print(f'verdict: too few readings ({len(pts)})'); sys.exit(1)
(m0, a0, b0), (m1, a1, b1) = pts[0], pts[-1]; h = (m1 - m0) / 60
ga, gb = (a1 - a0) / h, (b1 - b0) / h
print(f'readings {len(pts)}, {m0}-{m1} min ({h:.2f} h): {new} {a0:.1f} -> {a1:.1f} MB = {ga:+.2f} MB/h; {base} {b0:.1f} -> {b1:.1f} MB = {gb:+.2f} MB/h')
part = '' if h >= 2 else f'; PARTIAL: {h:.2f} h of 2'
v, g = h >= 2 and ga <= 20, h >= 2 and ga <= gb + 0.5
print('verdict:', ('MET' if v else 'NOT met') + f' ({new} <= 20 MB/h over >= 2 h)' + part)
print('goal bar:', ('MET' if g else 'NOT met') + f' (>= 2 h and {new} MB/h <= {base} MB/h + 0.5 = {gb + 0.5:+.2f})' + part)
sys.exit(0 if v and g else 1)
PY
}
names() {  # the builds on LOG's last start line, else new, base
  local s; s=$(grep '^== mem2h start ' "$1" | tail -1)
  N=$(printf '%s' "$s" | sed -nE 's/.* new build ([^ ,;]+).*/\1/p'); B=$(printf '%s' "$s" | sed -nE 's/.* base build ([^ ,;]+).*/\1/p')
  N=${N:-new} B=${B:-base}
}
if [ "${1:-}" = --verdict ]; then
  [ -f "${2:-}" ] || { echo "usage: mem2h.sh --verdict LOG [NEW BASE]" >&2; exit 2; }
  names "$2"; verdict "$2" "${3:-$N}" "${4:-$B}"; exit $?
fi
[ $# -ge 2 ] || { echo "usage: mem2h.sh NEW_APP BASE_APP [LOG] | mem2h.sh --verdict LOG [NEW BASE]" >&2; exit 2; }
NEW=${1%/} BASE=${2%/} L=${3:-${BOB_MEM2H_LOGS:-$HOME/Library/Caches/bob-mem2h.noindex}/mem2h-$(date +%Y%m%d-%H%M%S).log}
mkdir -p "$(dirname "$L")"; O=${L%.log}
for a in "$NEW" "$BASE"; do [ -x "$a/Contents/MacOS/Bob" ] || { echo "no app binary in $a" >&2; exit 2; }; done
ver() { /usr/libexec/PlistBuddy -c 'Print CFBundleVersion' "$1/Contents/Info.plist" 2>/dev/null || echo unknown; }
wins() {  # layer-0 windows of a pid (CGWindowList, a read): the count, then the titles as JSON
  osascript -l JavaScript - "$1" all 2>/dev/null <<'JS'
ObjC.import('CoreGraphics'); ObjC.import('Foundation');
function run(argv) {
  var pid = parseInt(argv[0]); var all = argv[1] === 'all';
  var opt = all ? $.kCGWindowListOptionAll : $.kCGWindowListOptionOnScreenOnly;
  var a = ObjC.castRefToObject($.CGWindowListCopyWindowInfo(opt, 0)); var n = 0, names = [];
  for (var i = 0; i < a.count; i++) { var w = a.objectAtIndex(i);
    if (w.objectForKey('kCGWindowOwnerPID').js !== pid) continue;
    if (w.objectForKey('kCGWindowLayer').js !== 0) continue;
    n++; var nm = w.objectForKey('kCGWindowName'); names.push(nm ? nm.js : '?'); }
  return n + ' ' + JSON.stringify(names);
}
JS
}
# The menu Bob by its command start: rc59's run (19 Nov 2026 03:42) took a zsh -c whose text held the path as the menu Bob,
# so the show-window guard read a shell's windows (0).
m=MacOS; MENU=$(pgrep -f "^/Applications/Bob.app/Contents/$m/Bob --menu" | head -1); MENU=${MENU:-0}
frontpid() { lsappinfo info -only pid "$(lsappinfo front)" | tr -dc '0-9'; }
front() { lsappinfo info -only name "$(lsappinfo front)" | tr -d '\n' | sed 's/.*="//;s/"$//'; }
fp() { /usr/bin/python3 -c "
import ctypes, sys
lib = ctypes.CDLL('/usr/lib/libproc.dylib')
buf = (ctypes.c_uint64 * 64)()  # rusage_info_v4 as bin/bob reads it (phys_footprint is word 9)
print(f'{buf[9]/1048576:.1f}' if lib.proc_pid_rusage(int(sys.argv[1]), 4, buf) == 0 else 'gone')" $1; }
PID_new= PID_base= HOME_new= HOME_base=
stop() { kill $PID_new $PID_base 2>/dev/null; sleep 2; rm -rf "$HOME_new" "$HOME_base"; }
trap stop EXIT
echo "== mem2h start $(date +%T): new build $(ver "$NEW"), base build $(ver "$BASE"); new $NEW, base $BASE, front $(front), load $(sysctl -n vm.loadavg)" >> "$L"
for t in new base; do
  w0=$(wins $MENU); h=$(mktemp -d -t bob-mem2h-$t); [ $t = new ] && { A=$NEW; HOME_new=$h; } || { A=$BASE; HOME_base=$h; }
  env HOME=$h CFFIXED_USER_HOME=$h BOB_NO_BEACON=1 SHELL=/bin/sh BOB_PERF_QUIET=1 nice -n 10 "$A/Contents/MacOS/Bob" --perf idle --secs 7500 > "$O-$t.json" 2> "$O-$t.err" &
  [ $t = new ] && PID_new=$! || PID_base=$!; echo "$t pid $! home $h" >> "$L"
  sleep 10; w1=$(wins $MENU); echo "menu Bob $MENU windows before $t: $w0; 10 s after: $w1" >> "$L"
  if [ "${w1%% *}" -gt "${w0%% *}" ] 2>/dev/null; then
    new=$(/usr/bin/python3 -c "import json,sys; a=json.loads(sys.argv[1].split(' ',1)[1]); b=json.loads(sys.argv[2].split(' ',1)[1])
for x in a: b.remove(x) if x in b else None
print(json.dumps(b))" "$w0" "$w1")
    case "$new" in *'"Bob"'*|*'""'*) echo "$(date +%T) GUARD: the menu Bob opened $new after the $t launch: the run stops; the window is left as it is" >> "$L"; exit 3;;
      *) echo "$(date +%T) the menu Bob has new question windows $new (other sessions' pickers, not a show): the run goes on" >> "$L";; esac
  fi
done
sleep 50; s0=$(date +%s); last=-1; toolh=-1
while :; do
  mi=$(( ($(date +%s) - s0) / 60 ))
  fr=$(front); f_=$(frontpid); if [ "$f_" = "$PID_new" ] || [ "$f_" = "$PID_base" ]; then echo "$(date +%T) +${mi} min: GUARD: a test Bob ($f_) is in front: the readings end here" >> "$L"; break; fi
  if [ $(( mi / 5 )) != $last ]; then last=$(( mi / 5 ))
    echo "$(date +%T) +${mi} min: new $(fp $PID_new) MB base $(fp $PID_base) MB; windows new $(wins $PID_new | cut -d' ' -f1) base $(wins $PID_base | cut -d' ' -f1) menu $(wins $MENU | cut -d' ' -f1); front $fr" >> "$L"
    hh=$(( mi / 60 )); if [ $(( mi % 60 )) -lt 5 ] && [ $hh != $toolh ]; then toolh=$hh
      echo "tool +$hh h new: $(footprint $PID_new 2>/dev/null | grep -m1 -iE 'footprint' | tr -s ' ')" >> "$L"
      echo "tool +$hh h base: $(footprint $PID_base 2>/dev/null | grep -m1 -iE 'footprint' | tr -s ' ')" >> "$L"; fi
  fi
  [ $mi -ge ${MEM2H_MIN:-121} ] && break
  kill -0 $PID_new 2>/dev/null && kill -0 $PID_base 2>/dev/null || { echo "$(date +%T) a Bob ended early: new $(tail -c 200 "$O-new.err") base $(tail -c 200 "$O-base.err")" >> "$L"; break; }
  sleep 20
done
names "$L"; verdict "$L" "$N" "$B" >> "$L"; r=$?
tail -3 "$L"; exit $r
