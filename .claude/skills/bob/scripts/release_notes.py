#!/usr/bin/env python3
# Fill a release's notes with its two measured lines (references/hosts.md, "Releasing a build the updater takes", step 2;
# esxr/bob#118). rc55 to rc57 each copied small fillers into the bench cache and edited the names in them (fillspeed55.py,
# fillspeed55_3.py, fillspeed56.py, fillspeed57.py, fillmem57.py; rc56's memory line was typed by hand).
#   --speed FILE  saved `release_speed.sh verdict` output (#124) (new build against the last release). It fills @@SPEED@@
#                 only with a "base N counted of M, new N counted of M" line and "failing measures: 0".
#   --mem LOG     a mem2h.sh log (esxr/bob#117) or an older fp2h log. It fills "@@MEM@@ (from the 2 h check)" (or a bare
#                 @@MEM@@) only when the log reads "verdict: MET" and "goal bar: MET" and its last readings line covers
#                 2.00 h or more. The log's own build names don't matter; --new and --old name the builds in the text.
# Each line is printed. Nothing is written when a verdict doesn't pass or a placeholder is missing (exit 2); otherwise the
# notes are swapped in whole. --dry prints the lines only.
# Usage: release_notes.py NOTES --new NAME --old NAME [--speed FILE] [--mem LOG] [--dry]
import argparse, os, re, sys

ap = argparse.ArgumentParser(prog='release_notes.py')
ap.add_argument('notes'); ap.add_argument('--new', required=True); ap.add_argument('--old', required=True)
ap.add_argument('--speed'); ap.add_argument('--mem'); ap.add_argument('--dry', action='store_true')
a = ap.parse_args()
if not a.speed and not a.mem:
    ap.error('give --speed FILE, --mem LOG or both')


def speed(path):
    out = open(path).read()
    m = re.search(r'base (\d+) counted of \d+, new (\d+) counted of \d+', out)
    f = re.search(r'^failing measures: (\d+)$', out, re.M)
    if not m or int(m.group(1)) == 0 or int(m.group(2)) == 0:
        return None, f'{path}: no counted rows on both sides'
    if not f or f.group(1) != '0':
        return None, f'{path}: failing measures {f.group(1) if f else "line missing"}'
    rows = {}
    for l in out.splitlines():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if l.lstrip().startswith('|') and len(c) == 7 and c[0] not in ('measure',) and not c[0].startswith('-'):
            rows[c[0]] = c
    def part(name, label, unit):
        c = rows.get(name)
        return f'{label} {c[1]} to {c[2]} {unit}' if c else None
    parts = [p for p in (part('CPU ms per s', 'CPU', 'ms per s'), part('wakeups per s', 'wakeups', 'per s'),
                         part('footprint MB', 'memory', 'MB'), part('energy mW', 'energy', 'mW')) if p]
    if not parts:
        return None, f'{path}: no measure rows'
    same = all(c[6] == 'same' for c in rows.values())
    return (f"Speed against {a.old}, screen locked, {m.group(2)} runs of {a.new} and {m.group(1)} of {a.old}, Bob's own "
            f"processes (medians): " + ', '.join(parts) + '. '
            + ("No measure changed by more than the two builds' spread between runs." if same
               else 'No measure is worse past its spread.')), None


def mem(path):
    s = open(path).read()
    if not re.search(r'^verdict: MET', s, re.M) or not re.search(r'^goal bar: MET', s, re.M):
        return None, f'{path}: not MET on both bars'
    m = re.findall(r'^readings (\d+), .*\(([\d.]+) h\): \S+ ([\d.]+) -> ([\d.]+) MB = ([+-][\d.]+) MB/h; '
                   r'\S+ ([\d.]+) -> ([\d.]+) MB = ([+-][\d.]+) MB/h$', s, re.M)
    if not m or float(m[-1][1]) < 2.0:
        return None, f'{path}: no readings line of 2 h or more'
    n, h, x0, x1, xr, y0, y1, yr = m[-1]
    return (f'Memory over 2 h, idle with no window open, beside {a.old} at the same time: {a.new} {x0} to {x1} MB '
            f'({xr} MB/h), {a.old} {y0} to {y1} MB ({yr} MB/h), {n} readings.'), None


t = open(a.notes).read(); bad = []
for flag, fn, holders in (('speed', speed, ['@@SPEED@@']), ('mem', mem, ['@@MEM@@ (from the 2 h check)', '@@MEM@@'])):
    path = getattr(a, flag)
    if not path:
        continue
    line, why = fn(path) if os.path.exists(path) else (None, f'{path}: no such file')
    if why:
        bad.append(why); continue
    print(line)
    ph = next((p for p in holders if t.count(p) == 1), None)
    if ph is None:
        bad.append(f'{a.notes}: no single {holders[-1]}'); continue
    t = t.replace(ph, line)
for b in bad:
    print('not filled:', b)
if bad:
    sys.exit(2)
if not a.dry:
    open(a.notes + '.new', 'w').write(t); os.replace(a.notes + '.new', a.notes)
    print(f'{a.notes}: filled')
