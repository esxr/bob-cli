#!/usr/bin/env python3
"""Start a full interactive Claude session in the background with a GOAL file as its /goal.

The owner, 2026-10-08: "create claude sessions and populate them with goals in an
automatic fashion, but without subagents and rather a terminal window like this one."

How it works (tested on Claude Code 2.1.293):
  1. `claude --bg -n NAME` starts a normal interactive session with no window, so
     nothing takes focus. It shows in `claude agents` and in ListAgents.
  2. `--bg` drops a first prompt that starts with "/", so the goal can't go in as
     the prompt. Instead this script runs `claude attach` in a hidden pty, types
     "/goal " plus the goal as a bracketed paste, presses Enter, and detaches.
  3. It reads the session's transcript and passes only if "Goal set:" is there
     with the exact goal text.

Open the session in any Warp tab with `claude attach "<name>"` (Ctrl+Z detaches,
the session keeps running), or see all of them with `claude agents`. The script also
writes ~/.warp/launch_configurations/claude-<slug>.yaml, so the session is one pick
away in Warp's Command Palette. It never opens a window itself (no focus taken).

Usage:
  start_goal_session.py GOAL-<slug>.md --name "Alpha: X" --mode <permission-mode>
                        [--cwd DIR] [--model M] [--skip-verify] [--no-warp]
  --cwd   must be a folder Claude already trusts (else `claude --bg` refuses)
  --mode  default | acceptEdits | plan | auto | bypassPermissions. A background
          session that hits a permission prompt waits until someone attaches.
Exit codes: 0 goal set; 2 bad usage; 3 goal fails verify_goal.py; 4 launch or goal failed.
"""
import argparse, glob, json, os, pty, re, select, signal, struct, subprocess, sys, time
import fcntl, termios

HERE = os.path.dirname(os.path.abspath(__file__))
GOAL_LIMIT = 4000


def front_pid():
    try:
        return subprocess.run(
            ['osascript', '-e', 'tell application "System Events" to get unix id of first process whose frontmost is true'],
            capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ''


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE_CODE_CHILD')}
    env['CLAUDE_CODE_FORCE_SESSION_PERSISTENCE'] = '1'
    env.setdefault('TERM', 'xterm-256color')
    return env


def agents():
    out = subprocess.run(['claude', 'agents', '--json'], capture_output=True, text=True).stdout
    try:
        d = json.loads(out)
    except ValueError:
        return []
    return d if isinstance(d, list) else d.get('agents', [])


def find_agent(name):
    return next((a for a in agents() if a.get('name') == name), None)


def screen_text(raw):
    t = re.sub(rb'\x1b\[[0-9;?<>=]*[A-Za-z~]', b' ', raw)
    t = re.sub(rb'\x1b\][^\x07\x1b]*(\x07|\x1b\\)', b'', t)
    return re.sub(r'\s+', ' ', t.decode('utf-8', 'replace'))


def transcript(session_id):
    hits = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{session_id}.jsonl'))
    return hits[0] if hits else None


def goal_set_in(path, body):
    """True when the transcript shows "Goal set:" for exactly this goal text."""
    if not path or not os.path.exists(path):
        return False
    for line in open(path, encoding='utf-8', errors='replace'):
        if 'Goal set:' not in line:
            continue
        try:
            c = json.loads(line).get('message', {}).get('content')
        except ValueError:
            continue
        text = c if isinstance(c, str) else json.dumps(c)
        m = re.search(r'<local-command-stdout>Goal set: (.*?)</local-command-stdout>', text, re.S)
        if m and m.group(1).strip() == body:
            return True
    return False


def type_goal(agent_id, session_id, body, env):
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe('claude', ['claude', 'attach', agent_id], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 50, 160, 0, 0))
    seen = b''

    def pump(seconds, until=None, quiet=None):
        nonlocal seen
        end, last = time.time() + seconds, time.time()
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.3)
            if r:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    return False
                seen += chunk
                last = time.time()
            if quiet and time.time() - last > quiet and time.time() > end - seconds + 4:
                return True
            if until and until():
                return True
        return False

    pump(20, quiet=2.0)                      # let the TUI draw and settle
    os.write(fd, b'/goal ')
    time.sleep(0.5)
    os.write(fd, b'\x1b[200~' + body.encode() + b'\x1b[201~')
    time.sleep(1.5)
    os.write(fd, b'\r')
    ok = pump(45, until=lambda: goal_set_in(transcript(session_id), body))
    os.kill(pid, signal.SIGTERM)             # detach; the background session keeps running
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    return ok, screen_text(seen)[-600:]


def write_warp_config(name, cwd):
    """A Warp Launch Configuration whose one tab attaches to the session. It shows in
    Warp's Command Palette ("Launch configuration") and the new-tab menu; the owner opens
    it when he wants (⌘+Enter opens it in the active window). Nothing is opened here."""
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    path = os.path.expanduser(f'~/.warp/launch_configurations/claude-{slug}.yaml')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = json.dumps  # a JSON string is a valid YAML double-quoted scalar
    with open(path, 'w', encoding='utf-8') as f:
        f.write('---\n'
                f'name: {q("Claude: " + name)}\n'
                'windows:\n'
                '  - tabs:\n'
                f'      - title: {q(name)}\n'
                '        layout:\n'
                f'          cwd: {q(cwd)}\n'
                '          commands:\n'
                f'            - exec: {q("claude attach " + q(name))}\n')
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('goal')
    ap.add_argument('--name', required=True)
    ap.add_argument('--mode', required=True,
                    choices=['default', 'acceptEdits', 'plan', 'auto', 'bypassPermissions'])
    ap.add_argument('--cwd', default=os.getcwd())
    ap.add_argument('--model')
    ap.add_argument('--skip-verify', action='store_true', help='allow a goal not written by /create-goal')
    ap.add_argument('--no-warp', action='store_true', help="don't write a Warp launch configuration")
    a = ap.parse_args()

    if not os.path.isfile(a.goal):
        sys.exit(f'no such goal file: {a.goal}')
    body = open(a.goal, encoding='utf-8').read().strip()
    if len(body) > GOAL_LIMIT:
        print(f'REFUSED: goal is {len(body)} chars; /goal takes at most {GOAL_LIMIT}.', file=sys.stderr)
        sys.exit(3)
    if not a.skip_verify:
        v = subprocess.run([sys.executable, os.path.join(HERE, 'verify_goal.py'), a.goal],
                           capture_output=True, text=True)
        if v.returncode != 0:
            print(v.stdout + v.stderr, file=sys.stderr)
            print('REFUSED: the goal fails verify_goal.py. Run /create-goal first, or pass --skip-verify.',
                  file=sys.stderr)
            sys.exit(3)
    if find_agent(a.name):
        sys.exit(f'a session named "{a.name}" already exists (see `claude agents`); pick another --name')

    env = clean_env()
    before = front_pid()
    cmd = ['claude', '--bg', '-n', a.name, '--permission-mode', a.mode]
    if a.mode == 'bypassPermissions':
        cmd.append('--dangerously-skip-permissions')
    if a.model:
        cmd += ['--model', a.model]
    r = subprocess.run(cmd, cwd=a.cwd, env=env, capture_output=True, text=True)
    agent = None
    for _ in range(60):
        agent = find_agent(a.name)
        if agent:
            break
        time.sleep(0.5)
    if not agent:
        print(r.stdout + r.stderr, file=sys.stderr)
        print('FAILED: the background session did not appear in `claude agents`.', file=sys.stderr)
        sys.exit(4)

    ok, tail = type_goal(agent['id'], agent['sessionId'], body, env)
    after = front_pid()
    agent = find_agent(a.name) or agent
    print(f'session  {a.name}  id {agent["id"]}  ({agent.get("status")}/{agent.get("state")})  cwd {a.cwd}')
    print(f'goal     {"SET" if ok else "NOT SET"}: {len(body)} chars from {os.path.abspath(a.goal)}')
    print(f'focus    front app pid {before} -> {after} ({"unchanged" if before == after else "CHANGED"})')
    print(f'open it  claude attach "{a.name}"     (all sessions: claude agents)')
    if not a.no_warp:
        print(f'warp     Command Palette → "Claude: {a.name}"  ({write_warp_config(a.name, a.cwd)})')
    if not ok:
        print(f'last screen: {tail}', file=sys.stderr)
        print('The session is still running without a goal: attach and type /goal yourself, '
              f'or remove it with `claude stop {agent["id"]} && claude rm {agent["id"]}`.', file=sys.stderr)
        sys.exit(4)


if __name__ == '__main__':
    main()
