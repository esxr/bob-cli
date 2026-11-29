"""Transcript helpers for receipts.py: find a session's transcript and read its tail. Read-only, stdlib only."""
import datetime as dt
import glob
import json
import os
import subprocess
import sys


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def _local(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()


def clock(ts):
    """A record's timestamp in this Mac's local time, with its day."""
    return _local(ts).strftime("%d %b %H:%M:%S")


def clock_hm(ts):
    return _local(ts).strftime("%H:%M")


def blocks(record):
    """A record's content blocks. A plain string counts as one text block."""
    content = (record.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content or [] if isinstance(b, dict)]


def tail_records(path, size):
    """The JSON records in the last `size` bytes of a transcript, oldest first."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        start = max(0, f.tell() - size)
        f.seek(start)
        data = f.read()
    lines = data.split(b"\n")
    for line in lines[1:] if start else lines:  # a cut read starts inside a line
        try:
            yield json.loads(line)
        except ValueError:
            continue


def _transcript(sid):
    hits = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}*.jsonl"))
    return hits[0] if len(hits) == 1 else None


def _roster():
    try:
        out = subprocess.run(["bob", "roster", "--json"], capture_output=True, text=True, timeout=30).stdout
        return [r for r in json.loads(out) if r.get("session_id")]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def resolve(session):
    """(name, session id, transcript path) for a name in `bob roster` (exact, or a unique part) or a 6+ character id."""
    rows = _roster()
    exact = [r for r in rows if r.get("name") == session]
    part = [r for r in rows if session.lower() in (r.get("name") or "").lower()]
    for found in (exact, part):
        if len(found) == 1:
            sid = found[0]["session_id"]
            return found[0]["name"], sid, _transcript(sid)
    if len(part) > 1:
        die(f"{session} names {len(part)} sessions: " + ", ".join(r["name"] for r in part))
    if len(session) >= 6:
        path = _transcript(session)
        if path:
            sid = os.path.basename(path)[:-len(".jsonl")]
            return next((r["name"] for r in rows if r["session_id"] == sid), "?"), sid, path
    die(f"no session named {session} in `bob roster`, and no one transcript with that id")
