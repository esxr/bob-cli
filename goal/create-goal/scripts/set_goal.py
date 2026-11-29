#!/usr/bin/env python3
"""Set a verified GOAL file as the /goal of the session that runs this script, so it starts on it.

The owner, 2026-10-21: "sets the /goal after creating the goal and starts doing it (if not direct
claude cli then cmux)".

A session can't run /goal itself (the Skill tool refuses "goal", and a peer's "/goal" message is
plain text), and keys typed into its prompt work only between its turns. So this script finds the
claude process it runs under and starts a watcher. The watcher waits until that session is idle,
types "/goal " as keys, the goal as a paste and Enter, and passes only when the transcript shows
"Goal set:" with the goal's text. A typed /goal starts a turn at once (20 Oct 2026: "Goal set."
19 s after the command, then the work), so the session starts on the goal by itself.

Routes, in this order:
  claude  a `claude --bg` session: `claude attach` in a hidden pty (start_goal_session.type_goal)
  cmux    a session in a cmux tab ($CMUX_WORKSPACE_ID + $CMUX_SURFACE_ID): `cmux send` to its own surface
  none    neither (a plain terminal tab): exit 4 and print the step for the person
Neither route takes focus. The watcher logs the front-app pid before and after it types.

Usage:
  set_goal.py GOAL-<slug>.md [--wait SECONDS] [--dry-run]
Then end the turn: the watcher types at the session's next idle moment.
Exit codes: 0 watcher started (or the --dry-run plan); 2 bad usage; 3 the goal fails
verify_goal.py; 4 no route. Log: ~/.claude/goal-watch/<session id>.log, whose last line
says SET or why not.
"""
import argparse, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import start_goal_session as sgs  # noqa: E402  agents, transcript, type_goal, clean_env

GOAL_LIMIT = 4000
LOGDIR = os.path.expanduser('~/.claude/goal-watch')
CMUX = shutil.which('cmux') or '/Applications/cmux.app/Contents/Resources/bin/cmux'


def norm(s):
    return ' '.join(s.split())


def front_pid():
    asn = subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()
    out = subprocess.run(['lsappinfo', 'info', '-only', 'pid', asn], capture_output=True, text=True).stdout
    m = re.search(r'=\s*(\d+)', out)
    return m.group(1) if m else '?'


def caller_claude():
    """Pid of the claude process this script runs under, or None."""
    pid = os.getppid()
    for _ in range(15):
        if pid <= 1:
            return None
        args = subprocess.run(['ps', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout.split()
        if args and os.path.basename(args[0]) == 'claude':
            return pid
        out = subprocess.run(['ps', '-o', 'ppid=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
        pid = int(out or 0)
    return None


def other_shells(claude_pid):
    """Pids of shells under claude besides the one running this script: run_in_background Bash tasks.
    While any runs, `claude agents` reads "busy" between turns, so the watcher never sees idle (21 Oct 2026)."""
    mine, pid = set(), os.getpid()
    while pid > 1 and pid != claude_pid:
        mine.add(pid)
        pid = int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(pid)], capture_output=True, text=True).stdout.strip() or 0)
    out = subprocess.run(['ps', '-A', '-o', 'pid=,ppid=,comm='], capture_output=True, text=True).stdout
    return [int(p) for p, pp, c in (l.split(None, 2) for l in out.splitlines() if l.strip())
            if int(pp) == claude_pid and int(p) not in mine and os.path.basename(c) in ('zsh', 'bash', 'sh')]


def entry(sid):
    return next((a for a in sgs.agents() if a.get('sessionId') == sid), None)


def idle(a):
    """Idle and not parked by `bob pause`: a frozen session's file still reads idle, and the typed /goal would go to
    its stopped tab (bob repo, proofs/pause/design.md row 9)."""
    paused = a and os.path.exists(os.path.expanduser(f'~/.local/state/bob/paused/{a.get("sessionId")}.json'))
    return bool(a) and not paused and (a.get('status') or a.get('state')) == 'idle'


def goals_set(path, offset=0):
    """Each "Goal set:" text in a transcript from a byte offset on. Only the /goal command's own output
    counts: a tool result that quotes the pattern or a goal (a cat of a transcript, this file) does not."""
    out = []
    with open(path, 'rb') as f:
        f.seek(offset)
        for line in f:
            if b'Goal set:' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            c = d.get('message', {}).get('content')
            if d.get('type') != 'user' or not isinstance(c, str) or not c.startswith('<local-command-stdout>Goal set: '):
                continue
            m = re.match(r'<local-command-stdout>Goal set: (.*?)</local-command-stdout>', c, re.S)
            if m:
                out.append(m.group(1))
    return out


def cmux(*args):
    return subprocess.run([CMUX, *args], capture_output=True, text=True, env=dict(os.environ, CMUX_QUIET='1'))


def watch(a):
    """The detached watcher: wait for an idle moment, type the goal, check the transcript."""
    body = open(a.goal, encoding='utf-8').read().strip()

    def say(s):
        with open(a.log, 'a') as f:
            f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {s}\n')

    # --workspace alone types into that workspace's focused surface: with two sessions in one workspace that is
    # the other session (22 Oct 2026, 17:13:41: a goal meant for Feedback Oct 22 was set in Delta: Helper's pane)
    where = ['--workspace', a.target, '--surface', a.surface]
    path = sgs.transcript(a.session)
    start = os.path.getsize(path) if path else 0
    say(f'waiting for an idle moment to set {a.goal} ({len(body)} chars) by the {a.route} route')
    end = time.time() + a.wait
    while time.time() < end:
        ag = entry(a.session)
        if not ag:
            say('NOT SET: the session is gone')
            return 1
        # a session on an open /goal starts a new turn 2-5 s after each turn ends, so idle must hold for 5 s
        if not idle(ag) or (time.sleep(3) or not idle(entry(a.session))) or (time.sleep(2) or not idle(entry(a.session))):
            time.sleep(1)
            continue
        before = front_pid()
        if a.route == 'claude':
            ok, tail = sgs.type_goal(ag['id'], a.session, body, sgs.clean_env())
            if not ok:
                say(f'NOT SET: typed through claude attach and no "Goal set:" came; screen: {tail[-300:]}')
                return 1
        else:
            r = cmux('send', *where, '/goal ')
            if r.returncode:  # a draft or a dialog: never type over it
                say(f'cmux send refused ({(r.stderr or r.stdout).strip()[:120]}); trying again in 30 s')
                time.sleep(30)
                continue
            time.sleep(0.5)
            cmux('send', *where, '--force', '--paste', '--', body)
            time.sleep(1.5)
            cmux('send', *where, '--force', '\\r')
        after = front_pid()
        until = time.time() + 90
        while time.time() < until:
            path = path or sgs.transcript(a.session)
            if path and any(norm(g) == norm(body) for g in goals_set(path, start)):
                say(f'SET: the transcript has "Goal set:" with the goal text; front app pid {before} -> {after}')
                return 0
            time.sleep(2)
        tail = cmux('read-screen', *where, '--lines', '8').stdout if a.route == 'cmux' else ''
        say(f'NOT SET: typed and no matching "Goal set:" in 90 s; front app pid {before} -> {after}; screen:\n{tail}')
        return 1
    say(f'NOT SET: the session was not idle for 5 s within {a.wait} s')
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('goal')
    ap.add_argument('--wait', type=int, default=3600, help='seconds to wait for an idle moment (default 3600)')
    ap.add_argument('--dry-run', action='store_true', help='print the plan; start no watcher')
    ap.add_argument('--watch', action='store_true', help=argparse.SUPPRESS)
    for x in ('--session', '--route', '--target', '--surface', '--log'):
        ap.add_argument(x, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.watch:
        sys.exit(watch(a))

    if not os.path.isfile(a.goal):
        sys.exit(f'no such goal file: {a.goal}')
    goal = os.path.abspath(a.goal)
    body = open(goal, encoding='utf-8').read().strip()
    if len(body) >= GOAL_LIMIT:
        print(f'REFUSED: the goal is {len(body)} chars; /goal takes under {GOAL_LIMIT}.', file=sys.stderr)
        sys.exit(3)
    v = subprocess.run([sys.executable, os.path.join(HERE, 'verify_goal.py'), goal], capture_output=True, text=True)
    if v.returncode != 0:
        print(v.stdout + v.stderr, file=sys.stderr)
        print('REFUSED: the goal fails verify_goal.py. Fix it with /create-goal first.', file=sys.stderr)
        sys.exit(3)

    pid = caller_claude()
    info = {}
    if pid and os.path.exists(os.path.expanduser(f'~/.claude/sessions/{pid}.json')):
        info = json.load(open(os.path.expanduser(f'~/.claude/sessions/{pid}.json')))
    sid = info.get('sessionId')
    ag = entry(sid) if sid else None
    if not ag:
        sys.exit(f'no running claude session found above this process (claude pid {pid}, session {sid}); '
                 'run set_goal.py from the session whose /goal it sets')
    ws, sf = os.environ.get('CMUX_WORKSPACE_ID'), os.environ.get('CMUX_SURFACE_ID')
    route, target = ('claude', ag['id']) if ag.get('kind') == 'background' else ('cmux', ws) if ws and sf else ('none', None)
    path = sgs.transcript(sid)
    prev = goals_set(path)[-1:] if path else []
    plan = {'session': ag.get('name'), 'session_id': sid, 'pid': pid, 'route': route, 'target': target,
            'surface': sf if route == 'cmux' else None,
            'goal_file': goal, 'chars': len(body),
            'previous_goal_set': prev[0].splitlines()[0][:120] if prev else None,
            'log': os.path.join(LOGDIR, f'{sid}.log'),
            'background_shells': other_shells(pid)}
    if plan['background_shells']:
        print(f'WARNING: {len(plan["background_shells"])} background shell(s) under this session '
              f'(pids {plan["background_shells"]}) keep it "busy" between turns, so the /goal is never typed. '
              'Stop them (TaskStop), end the turn, then start them again after "Goal set".', file=sys.stderr)
    if route == 'none':
        print(json.dumps(plan, indent=2))
        print(f'NO ROUTE: this session is neither a `claude --bg` session nor in a cmux surface ($CMUX_WORKSPACE_ID '
              f'and $CMUX_SURFACE_ID). The person types '
              f'"/goal " and pastes {goal} at the prompt.', file=sys.stderr)
        sys.exit(4)
    if a.dry_run:
        print(json.dumps(plan, indent=2))
        return
    os.makedirs(LOGDIR, exist_ok=True)
    # started from inside cmux, the detached watcher keeps access to the cmux socket after this shell exits
    subprocess.Popen([sys.executable, os.path.abspath(__file__), goal, '--watch', '--session', sid, '--route', route,
                      '--target', target, '--surface', plan['surface'] or '', '--log', plan['log'], '--wait', str(a.wait)],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    print(json.dumps({**plan, 'watcher': 'started: end this turn now; the /goal is typed at the next idle moment'},
                     indent=2))


if __name__ == '__main__':
    main()
