#!/usr/bin/env python3
"""Pulse of running Claude sessions: are they working, or resting on a blocked /goal?

For each named session it reads `claude agents --json` (status, sessionId) and the tail
of the session's transcript, and counts over one time slot:
  work      tool calls except bookkeeping ones (NOT_WORK)
  writes    Write/Edit/NotebookEdit/MultiEdit calls
  commits   Bash calls that run `git ... commit`
  hooks     "Stop hook feedback" prompts (the /goal check after each turn)
  waiting   1 when the last assistant text reads like "no change / still waiting"
  rest      1 when work == 0, or waiting with no writes or commits and work <= 2
A session missing from `claude agents` is EXITED.

Usage:
  session_pulse.py --names "Eta: Outreach" "Eta: Content" [--minutes 10]
                   [--csv pulse.csv] [--summary]
  --csv      append one row per session (header on first write)
  --summary  read --csv and print slots, active, rest and the longest rest run
Exit code: 0; 3 when any session is resting or exited (handy for a loop or a Monitor).
"""
import argparse, csv, glob, json, os, re, subprocess, sys
from datetime import datetime, timedelta, timezone

NOT_WORK = {'SendMessage', 'ListAgents', 'ToolSearch', 'CronCreate', 'CronList', 'CronDelete',
            'ScheduleWakeup', 'TaskList', 'TaskOutput', 'PushNotification'}
WAIT = re.compile(r'no change|still waiting|waiting on \w+|waiting for \w+|nothing open|'
                  r'goal is still open|next step: the', re.I)
TAIL_BYTES = 40 * 1024 * 1024
HEADER = ['time', 'session', 'status', 'work', 'writes', 'commits', 'hooks', 'rest', 'waiting', 'paths', 'last_text']


def agents():
    out = subprocess.run(['claude', 'agents', '--json'], capture_output=True, text=True).stdout
    d = json.loads(out or '[]')
    return {a.get('name'): a for a in (d if isinstance(d, list) else d.get('agents', []))}


def transcript(session_id):
    hits = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{session_id}.jsonl'))
    return hits[0] if hits else None


def scan(path, since, until):
    """Counts for transcript entries with since <= timestamp < until (aware datetimes)."""
    r = dict(work=0, writes=0, commits=0, hooks=0, paths=[], last='')
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        f.seek(max(0, size - TAIL_BYTES))
        if size > TAIL_BYTES:
            f.readline()
        for raw in f:
            try:
                d = json.loads(raw)
                t = datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00'))
            except (ValueError, KeyError, AttributeError):
                continue
            if not since <= t < until:
                continue
            c = (d.get('message') or {}).get('content')
            if d.get('type') == 'user' and isinstance(c, str) and c.startswith('Stop hook feedback'):
                r['hooks'] += 1
            if d.get('type') != 'assistant' or not isinstance(c, list):
                continue
            for b in c:
                if b.get('type') == 'text' and b.get('text', '').strip():
                    r['last'] = b['text'].strip()
                if b.get('type') != 'tool_use' or b.get('name') in NOT_WORK:
                    continue
                r['work'] += 1
                inp = b.get('input') or {}
                if b.get('name') in ('Write', 'Edit', 'NotebookEdit', 'MultiEdit'):
                    r['writes'] += 1
                    r['paths'].append(os.path.basename(inp.get('file_path', '')))
                if b.get('name') == 'Bash' and re.search(r'\bgit\b[^|;&]*\bcommit\b', inp.get('command', '')):
                    r['commits'] += 1
    return r


def pulse(names, minutes, csv_path):
    now = datetime.now(timezone.utc).astimezone()
    since = now - timedelta(minutes=minutes)
    ag, rows, alarm = agents(), [], False
    for n in names:
        a = ag.get(n)
        if not a:
            rows.append([now.strftime('%H:%M'), n, 'EXITED', 0, 0, 0, 0, 1, 0, '', ''])
            alarm = True
            continue
        p = transcript(a['sessionId'])
        r = scan(p, since, now + timedelta(seconds=1)) if p else dict(work=0, writes=0, commits=0, hooks=0, paths=[], last='')
        waiting = int(bool(WAIT.search(r['last'])))
        rest = int(r['work'] == 0 or (waiting and r['writes'] + r['commits'] == 0 and r['work'] <= 2))
        alarm |= bool(rest)
        rows.append([now.strftime('%H:%M'), n, a.get('status'), r['work'], r['writes'], r['commits'], r['hooks'],
                     rest, waiting, ' '.join(sorted(set(r['paths'])))[:300], r['last'].replace('\n', ' ')[:200]])
    for row in rows:
        print(f'{row[1]}: {row[2]} work={row[3]} writes={row[4]} commits={row[5]} hooks={row[6]} '
              f'rest={row[7]} waiting={row[8]} | {row[10][:110]!r}')
    if csv_path:
        new = not os.path.exists(csv_path)
        with open(csv_path, 'a', newline='') as f:
            w = csv.writer(f)
            if new:
                w.writerow(HEADER)
            w.writerows(rows)
    return 3 if alarm else 0


def summary(names, csv_path):
    rows = list(csv.DictReader(open(csv_path)))
    for n in names or sorted({r['session'] for r in rows}):
        mine = [r for r in rows if r['session'] == n]
        run = best = 0
        for r in mine:
            run = run + 1 if r['rest'] == '1' else 0
            best = max(best, run)
        active = sum(r['rest'] == '0' for r in mine)
        print(f'{n}: slots={len(mine)} active={active} rest={len(mine) - active} max_rest_run={best}')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--names', nargs='*', default=[])
    ap.add_argument('--minutes', type=int, default=10)
    ap.add_argument('--csv')
    ap.add_argument('--summary', action='store_true')
    a = ap.parse_args()
    if a.summary:
        if not a.csv:
            sys.exit('--summary needs --csv')
        sys.exit(summary(a.names, a.csv))
    if not a.names:
        sys.exit('--names is required')
    sys.exit(pulse(a.names, a.minutes, a.csv))
