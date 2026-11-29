#!/usr/bin/env python3
"""Replies that reached a session, with their transcript arrival times (local).

usage: ledger.py [--session-id ID] [--since HH:MM] [--grep TEXT] [--json] [--full]

Reads the session's transcript (~/.claude/projects/*/<id>.jsonl) and lists every
cross-session message (SendMessage) and every door message (`bob tell --host`, other Macs) it was given:
arrival time, sender, first line. The time is the record's own timestamp, never typed.
Default session: $CLAUDE_SESSION_ID, else the newest transcript of the current folder's project.
"""
import argparse, datetime as dt, glob, json, os, re, sys

BNE = dt.timezone(dt.timedelta(hours=10))
XS = re.compile(r'<cross-session-message from="[^"]*" from-name="([^"]*)"[^>]*>\n?(.*?)</cross-session-message>', re.S)
DOOR = re.compile(r'\[bob tell\] from (.+?) on (.+?) at \d\d:\d\d:\d\d:\n(.*?)(?=\nReply with:|</system-reminder>|\Z)', re.S)


def transcript(sid):
    if sid:
        hits = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}*.jsonl"))
    else:
        project = re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())  # Claude Code's folder name for this cwd
        hits = sorted(glob.glob(os.path.expanduser(f"~/.claude/projects/{project}/*.jsonl")), key=os.path.getmtime)[-1:]
    if not hits:
        sys.exit(f"no transcript for {sid!r}")
    return hits[0]


def texts(rec):
    c = rec.get("content")
    if isinstance(c, str):
        yield c
    m = rec.get("message") or {}
    mc = m.get("content")
    if isinstance(mc, str):
        yield mc
    elif isinstance(mc, list):
        for b in mc:
            if isinstance(b, dict) and isinstance(b.get("text"), str):
                yield b["text"]
    att = rec.get("attachment") or {}
    for k in ("content", "stdout", "text"):
        v = att.get(k)
        if isinstance(v, list):  # hook_additional_context: a list of strings
            yield from (x for x in v if isinstance(x, str))
        elif isinstance(v, str):
            yield v


def rows(path):
    seen = set()
    for line in open(path, errors="replace"):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("type") == "assistant":
            continue
        ts = rec.get("timestamp")
        if not ts:
            continue
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(BNE)
        for s in texts(rec):
            for m in XS.finditer(s):
                key = (m.group(1), m.group(2).strip()[:200])
                if key in seen:
                    continue
                seen.add(key)
                yield {"time": t.strftime("%H:%M:%S"), "date": t.strftime("%Y-%m-%d"), "from": m.group(1),
                       "via": "SendMessage", "text": m.group(2).strip()}
            for m in DOOR.finditer(s):
                key = (m.group(1), m.group(3).strip()[:200])
                if key in seen:
                    continue
                seen.add(key)
                yield {"time": t.strftime("%H:%M:%S"), "date": t.strftime("%Y-%m-%d"),
                       "from": f"{m.group(1)} ({m.group(2)})", "via": "door", "text": m.group(3).strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session-id")
    ap.add_argument("--since", help="HH:MM, local")
    ap.add_argument("--grep", help="only messages containing this text")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--full", action="store_true", help="whole text, not the first line")
    a = ap.parse_args()
    out = [r for r in rows(transcript(a.session_id or os.environ.get("CLAUDE_SESSION_ID")))
           if (not a.since or r["time"] >= a.since) and (not a.grep or a.grep in r["text"])]
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    for r in out:
        body = r["text"] if a.full else r["text"].splitlines()[0][:160]
        print(f'{r["time"]}  {r["from"]:28}  {r["via"]:11}  {body}')


if __name__ == "__main__":
    main()
