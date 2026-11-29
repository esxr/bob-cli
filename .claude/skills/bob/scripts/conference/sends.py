#!/usr/bin/env python3
"""Messages a session sent (SendMessage and `bob tell`), with their transcript times (local).

usage: sends.py SESSION_ID [--since HH:MM] [--to NAME] [--full] [--json]

The time is the assistant record's own timestamp, never typed. A send that the tool
reported as failed is marked FAILED, with the tool's first result line; a `bob tell` counts
only when its output says "queued for".
"""
import argparse, datetime as dt, glob, json, os, re, sys

BNE = dt.timezone(dt.timedelta(hours=10))
TELL = re.compile(r'bob tell(?: --host (?:"[^"]+"|\'[^\']+\'|\S+))? (?:"([^"]+)"|\'([^\']+)\'|(\S+))')


def transcript(sid):
    hits = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}*.jsonl"))
    if not hits:
        sys.exit(f"no transcript for {sid!r}")
    return hits[0]


def rows(path):
    pending, out = {}, []
    for line in open(path, errors="replace"):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        ts = rec.get("timestamp")
        content = (rec.get("message") or {}).get("content")
        if not ts or not isinstance(content, list):
            continue
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(BNE)
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                inp = b.get("input") or {}
                if b.get("name") == "SendMessage" and inp.get("message"):
                    r = {"time": t.strftime("%H:%M:%S"), "to": inp.get("to", ""), "via": "SendMessage",
                         "text": inp["message"], "ok": True}
                elif b.get("name") == "Bash" and "bob tell" in inp.get("command", ""):
                    m = TELL.search(inp["command"])
                    if not m:
                        continue
                    r = {"time": t.strftime("%H:%M:%S"), "to": next(g for g in m.groups() if g), "via": "bob tell",
                         "text": inp["command"], "ok": True}
                else:
                    continue
                out.append(r)
                pending[b.get("id")] = r
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                res = b.get("content")
                if isinstance(res, list):
                    res = " ".join(x.get("text", "") for x in res if isinstance(x, dict))
                res = str(res)
                r = pending[b["tool_use_id"]]
                if r["via"] == "bob tell" and "queued for" not in res:
                    r["drop"] = True  # the command only mentioned bob tell (a heredoc, a grep)
                elif b.get("is_error") or '"success":false' in res:
                    r["ok"] = False
                    r["error"] = res.strip().splitlines()[0][:120] if res.strip() else "error"
    return [r for r in out if not r.get("drop")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("session_id")
    ap.add_argument("--since", help="HH:MM, local")
    ap.add_argument("--to", help="only sends to this name (part match)")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    out = [r for r in rows(transcript(a.session_id))
           if (not a.since or r["time"] >= a.since) and (not a.to or a.to in r["to"])]
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    for r in out:
        body = r["text"] if a.full else r["text"].splitlines()[0][:140]
        flag = "" if r["ok"] else f'  FAILED: {r["error"]}'
        print(f'{r["time"]}  {r["to"][:28]:28}  {r["via"]:11}  {body}{flag}')


if __name__ == "__main__":
    main()
