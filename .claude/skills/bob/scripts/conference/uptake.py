#!/usr/bin/env python3
"""Which sessions really use bob's commands: each session's own Bash calls of them, read from its transcript.

usage: uptake.py --since HH:MM [--commands arrival,fires,claims,lint,commit] [--me SESSION_ID] [--json]

Sessions are `bob roster --json` rows with a session id, minus --me (default $CLAUDE_SESSION_ID). A call counts when
an assistant record at or after --since (local) has a Bash tool_use whose command runs `bob <command>`. It counts
calls, not successes, and misses a command run from inside a script. Prints counts only, never the commands.
"""
import argparse, datetime as dt, glob, json, os, re, subprocess

BNE = dt.timezone(dt.timedelta(hours=10))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", required=True, help="HH:MM, local: when the commands landed")
    ap.add_argument("--commands", default="arrival,fires,claims,lint,commit")
    ap.add_argument("--me", default=os.environ.get("CLAUDE_SESSION_ID", ""))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cmds = "|".join(re.escape(c) for c in a.commands.split(","))
    call = re.compile(rf'(?:^|[\s;&|(])(?:~/\.local/bin/|\S*/bin/)?bob ({cmds})\b')
    h, m = map(int, a.since.split(":"))
    since = dt.datetime.now(BNE).replace(hour=h, minute=m, second=0, microsecond=0)
    floor = since.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    names = {r["session_id"][:8]: r["name"] for r in json.loads(subprocess.check_output(["bob", "roster", "--json"]))
             if r.get("session_id") and not r["session_id"].startswith(a.me[:8] or "-")}
    out = {n: {} for n in names.values()}
    for p in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
        sid = os.path.basename(p)[:8]
        if sid not in names or os.path.getmtime(p) < since.timestamp():
            continue
        for line in open(p, errors="replace"):
            if '"tool_use"' not in line or "bob " not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("type") != "assistant" or rec.get("timestamp", "") < floor:
                continue
            for b in (rec.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                    for c in call.finditer((b.get("input") or {}).get("command", "")):
                        out[names[sid]][c.group(1)] = out[names[sid]].get(c.group(1), 0) + 1
    users = {n: c for n, c in out.items() if c}
    if a.json:
        print(json.dumps({"since": a.since, "sessions": len(out), "users": users}, indent=1, ensure_ascii=False))
        return
    for n in sorted(users):
        print(f"{n:28} " + " ".join(f"{k}={v}" for k, v in sorted(users[n].items())))
    print(f"{len(users)} of {len(out)} sessions ran one of {a.commands} since {a.since}, "
          f"{sum(sum(c.values()) for c in users.values())} calls")


if __name__ == "__main__":
    main()
