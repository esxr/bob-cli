#!/usr/bin/env python3
"""Ballots sent, votes cast and the tally, read from the caller's own transcript, as a markdown file.

usage: tally.py --items ITEMS.json --sessions NAMES.txt --ballot TEXT --since HH:MM --quorum N --out OUT.md
                [--me SESSION_ID] [--ballot-host TEXT] [--close HH:MM] [--held HELD.json] [--notes NOTES.md]

ITEMS.json: [{"id": "I1", "title": "..."}, ...]. NAMES.txt: one voter per line, as `bob roster` names it
(a door sender "name (Mac)" counts as name). A ballot is a SendMessage whose text starts with --ballot, or a
`bob tell --host` whose command contains --ballot-host. A vote is a line "I<n> yes|no: reason"; several on one
line split at each "I<n> yes|no", and "I3-I9 ..." ends the one before it. Each vote message is timed by
`bob arrival` on a phrase from a vote line's body, kept only when it names that sender ("-" for the door).
An item passes with yes > half the votes cast, and only when >= --quorum sessions voted on it; silence is absent.
"Fixed" means the absent sessions can't change the result even if all of them vote the same way.
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOB = os.path.join(HERE, "..", "bob")
VOTE = re.compile(r'\bI(\d{1,2})`?:?\s+(yes|no)\b', re.I)
STOP = re.compile(r'\s+I\d{1,2}-I\d{1,2}\b')


def run(script, *args):
    return json.loads(subprocess.check_output([sys.executable, os.path.join(HERE, script), *args]))


def votes(text):
    out = []
    for line in text.splitlines():
        line = line.strip().strip("`")
        starts = list(VOTE.finditer(line))
        for k, m in enumerate(starts):
            seg = line[m.start(): starts[k + 1].start() if k + 1 < len(starts) else len(line)].strip()
            stop = STOP.search(seg)
            if stop:
                seg = seg[:stop.start()].strip()
            out.append((f"I{m.group(1)}", m.group(2).lower(), seg))
    return out


def arrival(text, name, me):
    """`bob arrival` time for a vote message: a phrase from a vote line's body (never the summary, never a
    header other messages share), kept only when the record names this sender."""
    lines = [seg for _, _, seg in votes(text)] or text.splitlines()
    for line in lines:
        cand = re.sub(r'[`"\\]', '', line).strip()
        for p in (cand[8:56], cand[20:68], cand[:48]):
            if len(p.strip()) < 16:
                continue
            r = subprocess.run([BOB, "arrival", p, "--session", me], capture_output=True, text=True)
            m = re.search(r'\((\d{4}-\d\d-\d\dT[\d:.]+)Z UTC\).*from=(.*)$', r.stdout.strip().splitlines()[0] if r.stdout.strip() else "")
            if m and m.group(2).strip() in (name, "-"):
                t = dt.datetime.fromisoformat(m.group(1)) + dt.timedelta(hours=10)
                return t.strftime("%H:%M:%S"), p
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--items", required=True)
    ap.add_argument("--sessions", required=True)
    ap.add_argument("--ballot", required=True, help="first words of the ballot message")
    ap.add_argument("--ballot-host", help="text in the `bob tell --host` command of a ballot to another Mac")
    ap.add_argument("--since", required=True, help="HH:MM, local: when ballots went out")
    ap.add_argument("--quorum", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--me", default=os.environ.get("CLAUDE_SESSION_ID"))
    ap.add_argument("--close", help="HH:MM the vote closes, for the header")
    ap.add_argument("--held", help="JSON {name: why the ballot was held}")
    ap.add_argument("--notes", help="markdown appended at the end (conditions, holds)")
    a = ap.parse_args()
    if not a.me:
        sys.exit("--me SESSION_ID (or $CLAUDE_SESSION_ID): the session that sent the ballots")
    items = {i["id"]: i["title"] for i in json.load(open(a.items))}
    sess = [n.strip() for n in open(a.sessions) if n.strip()]
    held = json.load(open(a.held)) if a.held else {}
    total = len(sess)

    sends = [s for s in run("sends.py", a.me, "--since", a.since, "--json")
             if s["text"].startswith(a.ballot) or (a.ballot_host and s["via"] == "bob tell" and a.ballot_host in s["text"])]
    msgs = run("ledger.py", "--session-id", a.me, "--since", a.since, "--json")

    def who(frm):
        return next((n for n in sess if frm == n or frm.startswith(n + " (")), None)

    cast = {n: {} for n in sess}
    vmsgs = {n: [] for n in sess}
    for r in msgs:
        n = who(r["from"])
        v = votes(r["text"]) if n else []
        if not v:
            continue
        t, phrase = arrival(r["text"], n, a.me)
        vmsgs[n].append({"ledger": r["time"], "arrival": t, "phrase": phrase})
        for iid, yn, seg in v:
            if iid in items:
                cast[n][iid] = (yn, seg, t or r["time"] + " (ledger)")

    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=10))).strftime("%Y-%m-%d %H:%M")
    L = [f"# Votes on {len(items)} items (built {now} AEST by tally.py)", "",
         f"Rule: an item passes with yes from more than half the votes cast, only if ≥ {a.quorum} of the {total} sessions "
         f"vote on it; silence = absent." + (f" Votes close {a.close} AEST." if a.close else ""),
         f"Vote times: `bob arrival <phrase from the vote body> --session {a.me[:8]}`, never typed.", "",
         "## Ballot and vote per session", "",
         "| Session | Ballot sent | Votes arrived (bob arrival) | Items voted | Phrase searched |", "|---|---|---|---|---|"]
    for n in sess:
        b = [s for s in sends if s["to"].split(" [")[0] == n]  # a SendMessage "to" may carry " [ref]"
        bt = ", ".join(s["time"] + ("" if s["ok"] else " FAILED") for s in b) or held.get(n, "not sent")
        at = ", ".join(m["arrival"] or m["ledger"] + " (ledger; bob arrival found nothing)" for m in vmsgs[n]) or "-"
        ph = " / ".join(f'"{m["phrase"]}"' for m in vmsgs[n] if m["phrase"]) or "-"
        L.append(f"| {n} | {bt} | {at} | {len(cast[n])}/{len(items)} | {ph} |")
    voters = [n for n in sess if cast[n]]
    L += ["", f"Sessions that voted: **{len(voters)}/{total}** ({sum(1 for n in sess if len(cast[n]) == len(items))} on all). "
          f"Absent on every item: {', '.join(n for n in sess if not cast[n]) or 'none'}.", "",
          "## Tally", "",
          "`Fixed?` = the absent sessions can't change the result even if all of them vote no, or all yes.", "",
          f"| Item | Yes | No | Absent | Voted | Quorum ≥ {a.quorum} | Result | Fixed? |", "|---|---|---|---|---|---|---|---|"]
    res = {}
    for iid, title in items.items():
        y = sum(1 for n in sess if cast[n].get(iid, ("",))[0] == "yes")
        no = sum(1 for n in sess if cast[n].get(iid, ("",))[0] == "no")
        ab = total - y - no
        q = y + no >= a.quorum
        res[iid] = ("PASS" if y > (y + no) / 2 else "FAIL") if q else "NO QUORUM"
        fixed = q and (y > no + ab or y + ab <= no)
        L.append(f"| {iid} {title} | {y} | {no} | {ab} | {y + no} | {'met' if q else 'not met'} | **{res[iid]}** | {'yes' if fixed else 'no'} |")
    L += ["", f"Passed: {', '.join(i for i in res if res[i] == 'PASS') or 'none'}. "
          f"Failed: {', '.join(i for i in res if res[i] == 'FAIL') or 'none'}. "
          f"No quorum: {', '.join(i for i in res if res[i] == 'NO QUORUM') or 'none'}.", "",
          "## Every vote, quoted", "", "Each line: arrival time, session, the vote line as sent.", ""]
    for iid, title in items.items():
        L += [f"### {iid} {title}: {res[iid]}", ""]
        for t, n, (yn, seg, _) in sorted((cast[n][iid][2], n, cast[n][iid]) for n in sess if iid in cast[n]):
            L.append(f"- {t} **{n}** ({yn}): “{seg}”")
        absent = [n for n in sess if iid not in cast[n]]
        L += [f"- absent ({len(absent)}): {', '.join(absent) or 'none'}", ""]
    if a.notes and os.path.exists(a.notes):
        L += ["", open(a.notes).read().rstrip()]
    with open(a.out, "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"voted {len(voters)}/{total}; " + " ".join(f"{i}={r}" for i, r in res.items()))


if __name__ == "__main__":
    main()
