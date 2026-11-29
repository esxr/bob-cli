#!/usr/bin/env python3
"""clone-ux check: the census CSV against a Figma read-back (read.js), before and after the build.

  check.py CENSUS.csv READ.json [READ2.json ...] [--id-re '[A-Z]\\d{3}'] [--out REPORT.json] [--no-cards]

CENSUS.csv needs the columns id, view; optional: reachable (yes/no, default yes), reason, kind, result_view.
READ.json is the use_figma return of read.js (a JSON object, or a list of them when the map was paged); several
files are merged, so pass every part of a paged read (read.js `next`). Prints one line per check and exits 0 only when
every check passes:

  rows      ids unique, every unreachable row has a reason
  frames    every view of a reachable row has a top-level frame (name = view, or view + " " / " · " suffix)
  ann       every reachable id sits in at least one annotation; no annotation id missing from the census
  cards     every reachable id has a card "card <id>"; each card's link resolves and that node's annotation names
            the same id (skip with --no-cards when the map uses annotations only)
  rx        every reachable row whose result_view differs from its view (kind key, click or hover) has a reaction
            from its view's frame to the result view's frame
  parts     the parts of a paged read cover every top-level child: each part's from..next, up to childTotal

The script reads only the census and the read files; it prints ids and counts, never cell text, so it is safe on masked data.
"""
import argparse
import csv
import json
import re
import sys

YES = {'', 'yes', 'y', 'true', '1', 'reachable'}


def load_reads(paths):
    merged = {'frames': [], 'ann': [], 'cards': [], 'rx': [], 'errors': [], 'spans': []}
    for p in paths:
        data = json.load(open(p))
        for obj in data if isinstance(data, list) else [data]:
            if isinstance(obj, str):  # a result saved as a JSON string
                obj = json.loads(obj)
            merged['errors'] += obj.get('errors', [])
            if 'next' in obj:  # a part of a paged read: it read the top-level children from..next
                merged['spans'].append((obj.get('from') or 0, obj['next'], obj.get('childTotal') or 0))
            for k in ('frames', 'ann', 'cards', 'rx'):
                v = obj.get(k, '')
                merged[k] += [x for x in (v.split(';') if isinstance(v, str) else v) if x]
    return merged


def gaps(spans):
    """the top-level child ranges no part read: each part reads [from, next), or to childTotal when next is null"""
    out, pos, total = [], 0, max(t for _, _, t in spans)
    for f, n, t in sorted(spans, key=lambda x: x[0]):
        if f > pos:
            out.append((pos, f))
        pos = max(pos, t if n is None else n)
    if pos < total:
        out.append((pos, total))
    return out


def frame_names(frames):
    return [f.split('|')[1] if '|' in f else f for f in frames]  # id|name[|other page]


def has_frame(view, names):
    v = view.strip().lower()
    return any(n.lower() == v or n.lower().startswith(v + ' ') or n.lower().startswith(v + ' ·') for n in names)


def frame_of(view, names):
    v = view.strip().lower()
    for n in names:
        if n.lower() == v or n.lower().startswith(v + ' ') or n.lower().startswith(v + ' ·'):
            return n
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('census')
    ap.add_argument('reads', nargs='+')
    ap.add_argument('--id-re', default=r'[A-Z]\d{3}')
    ap.add_argument('--out')
    ap.add_argument('--no-cards', action='store_true')
    a = ap.parse_args()
    id_re = re.compile(r'^' + a.id_re + r'$')

    rows = list(csv.DictReader(open(a.census, newline='')))
    if not rows or 'id' not in rows[0] or 'view' not in rows[0]:
        sys.exit('census needs the columns id and view')
    read = load_reads(a.reads)
    names = frame_names(read['frames'])
    report, ok_all = {}, True

    def put(name, fails, total, extra=None):
        nonlocal ok_all
        ok = not fails
        ok_all &= ok
        report[name] = {'pass': ok, 'total': total, 'fail': len(fails), 'ids': sorted(fails)[:200], **(extra or {})}
        print(f"{'PASS' if ok else 'FAIL'}  {name:6} {total - len(fails)}/{total}" + (f"  e.g. {', '.join(sorted(fails)[:12])}" if fails else ''))

    ids = [r['id'].strip() for r in rows]
    dup = {i for i in ids if ids.count(i) > 1}
    bad_id = {i for i in ids if not id_re.match(i)}
    reach = [r for r in rows if (r.get('reachable') or '').strip().lower() in YES]
    no_reason = {r['id'] for r in rows if r not in reach and not (r.get('reason') or '').strip()}
    put('rows', dup | bad_id | no_reason, len(rows), {'unreachable': len(rows) - len(reach), 'duplicate': sorted(dup), 'bad_id': sorted(bad_id)})

    views = sorted({r['view'].strip() for r in reach if r['view'].strip()})
    put('frames', {v for v in views if not has_frame(v, names)}, len(views))

    ann_ids = set()
    for x in read['ann']:
        parts = x.split('|')
        if len(parts) >= 3:
            ann_ids |= set(filter(None, parts[2].split(',')))
    reach_ids = {r['id'].strip() for r in reach}
    put('ann', reach_ids - ann_ids, len(reach_ids), {'not_in_census': sorted(ann_ids - set(ids))[:200]})
    if ann_ids - set(ids):
        ok_all = False
        report['ann']['pass'] = False
        print(f"FAIL  ann    {len(ann_ids - set(ids))} annotation ids are not in the census, e.g. {', '.join(sorted(ann_ids - set(ids))[:12])}")

    if not a.no_cards:
        cards = {}
        for x in read['cards']:
            p = x.split('|')
            if len(p) >= 5:
                cards.setdefault(p[1], []).append({'node': p[0], 'target': p[2], 'ok': p[3] == '1', 'same': p[4] == '1'})
        missing = reach_ids - set(cards)
        dead = {i for i, cs in cards.items() if not any(c['ok'] for c in cs)}
        unpinned = {i for i, cs in cards.items() if any(c['ok'] for c in cs) and not any(c['same'] for c in cs)}
        put('cards', missing | dead | unpinned, len(reach_ids), {'missing': len(missing), 'dead_link': sorted(dead), 'target_not_annotated': sorted(unpinned)})

    rx = set()
    for x in read['rx']:
        m = re.match(r'^(.*)>(.*)@', x)
        if m:
            rx.add((m.group(1).strip().lower(), m.group(2).strip().lower()))
    want = [r for r in reach if (r.get('result_view') or '').strip() and r['result_view'].strip() != r['view'].strip()
            and (r.get('kind') or 'key').strip().lower() in ('key', 'click', 'hover')]
    miss_rx = set()
    for r in want:
        src, dst = frame_of(r['view'], names), frame_of(r['result_view'], names)
        if not src or not dst or (src.strip().lower(), dst.strip().lower()) not in rx:
            miss_rx.add(r['id'].strip())
    put('rx', miss_rx, len(want), {'reactions_read': len(read['rx'])})

    if read['spans']:
        g, total = gaps(read['spans']), max(t for _, _, t in read['spans'])
        report['parts'] = {'pass': not g, 'total': total, 'parts': len(read['spans']), 'missing': [f'{a}-{b - 1}' for a, b in g]}
        if g:
            ok_all = False
            print(f"FAIL  parts  top-level children {', '.join(report['parts']['missing'][:12])} of {total} are in no part:"
                  f" run read.js with FR = [{g[0][0]}, 1e9]")
        else:
            print(f"PASS  parts  {len(read['spans'])} parts read all {total} top-level children")
    if read['errors']:
        ok_all = False
        print('FAIL  read   ' + '; '.join(read['errors'][:5]))
    report['pass'] = ok_all
    if a.out:
        json.dump(report, open(a.out, 'w'), indent=1)
    print('PASS' if ok_all else 'FAIL')
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()
