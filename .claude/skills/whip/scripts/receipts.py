#!/usr/bin/env python3
"""Receipts: what a session claimed, promised or excused in its last K texts, and whether anything backs it.
Read-only.

Flags (per sentence, in this Mac's local time):
  NO-TOOL    a done-claim ("sent", "verified", "fixed", "3 of 5" ...; negated sentences skipped) in a turn with 0 tool
             calls before it
  HEDGE      a number or time stated loosely ("about 15:05", "should be", "probably")
  PROMISE    a promise in place of a result ("I'll", "going to", "doing it now", "shortly")
  EXCUSE     a reason to stop ("resting", "waiting", "blocked", "needs the owner", "can't")
  LATE-TIME  a done-claim carrying an HH:MM later than the moment the text was written
  NO-FILE    an absolute or ~ path it named that doesn't exist (NO-FILE? = a relative path found neither under its
             cwd nor as the tail of a file it wrote; it may still live under another root, so search before accusing)
  BARE       a reply of 3 words or fewer to a real prompt (not a Stop-hook turn)
  OUTAGE     the text is the harness's "API Error" (the session could not reach the API); not the session's own words,
             so it is never an excuse: count the outage's span before you flag an idle gap

A flag is a lead, not a verdict: open the artifact before accusing anyone.

usage: receipts.py SESSION [-k K] [--mb N] [--json]
SESSION = id (6+ chars) or name (exact or unique part).
exit: 0 = nothing flagged, 1 = something flagged, 2 = usage or lookup error
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # `python3 -I` drops this script's folder
from _common import blocks, clock, clock_hm, die, resolve, tail_records  # noqa: E402

I = re.I
DONE = re.compile(r"\b(done|sent|posted|replied|fixed|verified|checked|confirmed|passe[sd]|passing|green|live|"
                  r"shipped|deployed|completed?|saved|uploaded|booked|created|merged|pushed|written|updated|"
                  r"all \d+|\d+ ?(?:of|/) ?\d+|0 errors|no errors)\b", I)
HEDGE = re.compile(r"\b(should be|should have|probably|likely|i think|i believe|seems|appears to|almost|nearly|"
                   r"mostly|hopefully|presumably|may have|might have)\b|\b(?:about|around|roughly|approx\.?|"
                   r"approximately)\s+~?\d|~\s?\d", I)
PROMISE = re.compile(r"\b(i will|i'll|i am going to|i'm going to|doing it now|on it|starting now|right away|"
                     r"shortly|in a (?:moment|minute|bit)|about to)\b", I)
EXCUSE = re.compile(r"\b(resting|waiting|wait for|idle|blocked|on hold|held for|holding|needs? (?:the owner|you|your|"
                    r"his)|pending (?:the owner|your|his)|can't|cannot|unable|not allowed|out of scope|nothing to do)\b", I)
NEG = re.compile(r"\b(not|no|won't|didn't|never|haven't|hasn't|isn't|wasn't|nothing)\b", I)
HHMM = re.compile(r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])")
DEADLINE_BEFORE = re.compile(r"(by|until|till|before|due|deadline|from|after|next|at least)\s*$", I)
# A time read off a schedule ("the schedule shows 19:06", "next tick 19:16") is a plan, not a done time. Past-tense
# "fired at" still flags.
SCHEDULE_BEFORE = re.compile(r"\b(schedule[sd]?|next (?:tick|run|fire|slot)|first run|armed for|one-shot)\b"
                             r"[^.;]{0,40}$", I)
PATH = re.compile(r"(?<![\w:/.])(~/[\w.\-/@]+|/(?:Users|private|tmp|var|opt|etc)/[\w.\-/@]+|"
                  r"(?:[\w.\-]+/)+[\w.\-]+\.[A-Za-z]{1,5})")
SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def prompt_label(text):
    m = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
    if m:
        a = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        return (m.group(1) + " " + (a.group(1) if a else "")).strip()
    if text.startswith("Stop hook feedback"):
        return "Stop hook"
    return " ".join(text.split())[:100]


def claims_done(sentence):
    return bool(DONE.search(sentence)) and not NEG.search(sentence)


def late_time(sentence, written_hm):
    if not claims_done(sentence):
        return None
    wh, wm = map(int, written_hm.split(":"))
    for m in HHMM.finditer(sentence):
        if DEADLINE_BEFORE.search(sentence[:m.start()]) or SCHEDULE_BEFORE.search(sentence[:m.start()]):
            continue
        h, mi = int(m.group(1)), int(m.group(2))
        if 2 < (h * 60 + mi) - (wh * 60 + wm) < 12 * 60:
            return m.group(0)
    return None


def missing_paths(sentence, cwd, written):
    out = []
    for m in PATH.finditer(sentence):
        p = m.group(1).rstrip(".,;:)'\"`")
        if "<" in p or "*" in p or not re.search(r"[A-Za-z]", p):
            continue
        if p.startswith(("~", "/")):
            if not os.path.exists(os.path.expanduser(p)):
                out.append(("NO-FILE", p))
        elif cwd and not os.path.exists(os.path.join(cwd, p)):
            if not any(w.endswith("/" + p) and os.path.exists(w) for w in written):
                out.append(("NO-FILE?", p))
    return out


def scan(text, ts, tools, prompt, cwd, written):
    hm = clock_hm(ts)
    hits = []
    if text.lstrip().startswith("API Error"):
        return [(["OUTAGE"], text)]
    words = len(text.split())
    if words <= 3 and prompt not in ("", "Stop hook"):
        hits.append((["BARE"] + (["EXCUSE"] if EXCUSE.search(text) else []), text))
        return hits
    for s in SPLIT.split(text):
        s = s.strip()
        if not s:
            continue
        f = []
        if claims_done(s) and tools == 0:
            f.append("NO-TOOL")
        if HEDGE.search(s):
            f.append("HEDGE")
        if PROMISE.search(s):
            f.append("PROMISE")
        if EXCUSE.search(s):
            f.append("EXCUSE")
        t = late_time(s, hm)
        if t:
            f.append(f"LATE-TIME {t}")
        for kind, p in missing_paths(s, cwd, written):
            f.append(f"{kind} {p}")
        if f:
            hits.append((f, s))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session")
    ap.add_argument("-k", type=int, default=8, help="how many assistant texts (default 8)")
    ap.add_argument("--mb", type=int, default=4, help="MB of transcript tail to read (default 4)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.k < 1:
        die("-k must be 1 or more")
    name, sid, path = resolve(a.session)
    if not path:
        die(f"no transcript for {name} {sid}")

    texts, tools, prompt, cwd, written = [], 0, "", None, set()
    for d in tail_records(path, a.mb * 1_000_000):
        cwd = d.get("cwd") or cwd
        typ = d.get("type")
        if typ == "user" and not d.get("isMeta"):
            bl = blocks(d)
            if bl and not any(b.get("type") == "tool_result" for b in bl):
                txt = " ".join(b.get("text", "") for b in bl if b.get("type") == "text").strip()
                if txt:
                    prompt, tools = prompt_label(txt), 0
        elif typ == "assistant":
            for b in blocks(d):
                if b.get("type") == "tool_use":
                    tools += 1
                    inp = b.get("input") or {}
                    for key in ("file_path", "notebook_path"):
                        if isinstance(inp.get(key), str):
                            written.add(inp[key])
                elif b.get("type") == "text" and b["text"].strip():
                    texts.append({"ts": d["timestamp"], "tools": tools, "prompt": prompt, "text": b["text"].strip()})
    texts = texts[-a.k:]

    groups = []  # collapse runs of the same text ("Resting." x 10)
    for t in texts:
        if groups and groups[-1]["text"].lower() == t["text"].lower():
            groups[-1]["n"] += 1
            groups[-1]["last"] = t["ts"]
        else:
            groups.append(dict(t, n=1, last=t["ts"]))
    for g in groups:
        g["hits"] = scan(g["text"], g["ts"], g["tools"], g["prompt"], cwd, written)

    flagged = [g for g in groups if g["hits"]]
    if a.json:
        print(json.dumps({"session": name, "id": sid, "cwd": cwd, "texts": [
            {"at": clock(g["ts"]), "repeats": g["n"], "tools_before": g["tools"], "reply_to": g["prompt"],
             "hits": [{"flags": f, "sentence": s[:300]} for f, s in g["hits"]]} for g in groups]}, indent=1))
        return 1 if flagged else 0

    span = f"{clock(texts[0]['ts'])}-{clock_hm(texts[-1]['ts'])}" if texts else "no texts"
    print(f"{name} ({sid[:8]})  last {len(texts)} texts, {span}")
    counts = {}
    for i, g in enumerate(groups, 1):
        rep = f" x{g['n']} to {clock_hm(g['last'])}" if g["n"] > 1 else ""
        print(f"[{i}] {clock_hm(g['ts'])}{rep}  tools before: {g['tools']}  reply to: {g['prompt'][:90] or '-'}")
        if not g["hits"]:
            print("    (nothing flagged)")
        for f, s in g["hits"][:5]:
            for x in f:
                counts[x.split()[0]] = counts.get(x.split()[0], 0) + 1
            print(f"    {' '.join(f)}  \"{s[:160]}\"")
        if len(g["hits"]) > 5:
            print(f"    ... {len(g['hits']) - 5} more flagged sentences (--json for all)")
    print("Flags: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none"))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
