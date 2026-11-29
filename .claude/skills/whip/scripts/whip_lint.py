#!/usr/bin/env python3
"""Lint a whip draft before it is sent. Read-only, stdlib only.

First whip (default) must have:
  FACT        a quote of what the session said or what disk shows ("..." or `...`)
  WHY         the word "Why"
  EVIDENCE    a demand for a receipt (path, command, output, md5, line count, screenshot, exit code, record, log)
  DEADLINE    "by HH:MM" (this Mac's clock) or "within N min", at most 20 min from now and not in the past
  CONSEQUENCE what happens next, and only what the sender can do: "I report this session"
  FIRST-PERSON I / me / my
Every whip (first or --followup) must not have:
  SOFTENER    please, thanks, sorry, appreciate, no rush, hope, kindly, just checking, hi/hey ...
  HEDGE       maybe, perhaps, might, possibly, I think, I guess, seems, kind of, a bit, probably ...
  INSULT      swearing or name-calling (liar, idiot, lazy ...). Name the act ("you claimed X; disk says Y"), not the agent
  NAME        "the owner", "the founder", "the boss" (speak as yourself)
  CITE        citing the owner without the word: "his answer/words/order", "he said/wrote/wants", "the answer was"
  VERBATIM    the owner's recorded words, quoted (2+ words) or a 7-word run (own_words_lint.py)
  LENGTH      first: <= 6 lines and <= 120 words; follow-up: <= 3 lines and <= 50 words
A follow-up (--followup) must contain "Why".

OWN VOICE (the default): before linting, citations of the owner are rewritten into the sender's own
first-person command voice, and the fixed text is written back to FILE (or printed, for stdin) ready to send:
  "The owner said/says/wrote/typed/stated" -> "I assert"     "The owner/he/she/they want(s)" -> "I want"
  "The owner asked for/requested"          -> "I demand"     "The owner ordered/told you to" -> "I order (you to)"
  "The owner decided/ruled/requires/insists/approved/refused/warned" -> "I have decided/I rule/I require/I insist/
  I approve/I refuse/I warn"
  "The owner's/his/her answer/words/order/call/decision/ruling/say-so" -> "my ..."   "the answer was" -> "My call:"
  "ORDER from the owner (...):" -> "My order:"   "per/according to the owner" -> dropped
A quoted string right after a rewritten verb loses its quotes (never quote the owner). Whatever can't be rewritten safely
(a bare "The owner", "The owner's phone") still FAILs on NAME, so fix it by hand.
--no-fix: lint as written, change nothing.   --relay: own-voice fix + NAME/CITE check only (relays, check-ins,
rulings: any message to a session that isn't a whip).

usage: whip_lint.py [FILE|-] [--followup] [--relay] [--no-fix] [--now HH:MM] [--selftest]
exit: 0 = PASS, 1 = FAIL, 2 = usage error
"""
import argparse
import datetime as dt
import os
import re
import sys

I = re.I

BANS = [
    ("SOFTENER", re.compile(r"\b(please|pls|thanks|thank you|thx|sorry|apologi[sz]e|appreciate|no worries|no rush|"
                            r"when you (?:get a chance|can)|if you (?:could|can|don't mind)|would you mind|kindly|"
                            r"gentle|friendly reminder|just checking|quick question|hope|happy to|feel free|"
                            r"if possible|at your convenience|great (?:job|work)|nice (?:job|work)|well done|"
                            r"good (?:job|work))\b|^\s*(?:hi|hey|hello)\b", I | re.M)),
    ("HEDGE", re.compile(r"\b(maybe|perhaps|might|possibly|i think|i guess|i believe|seems?|kind of|sort of|"
                         r"a bit|a little|somewhat|probably|hopefully|if that's ok)\b", I)),
    ("INSULT", re.compile(r"\b(fuck\w*|shit\w*|damn\w*|crap\w*|bullshit|idiot\w*|stupid\w*|moron\w*|dumb\w*|"
                          r"pathetic|incompetent|lazy|liar|useless agent|worthless)\b", I)),
    ("NAME", re.compile(r"\b(the owner|the founder|the boss|your boss)\b", I)),
    ("CITE", re.compile(r"\b(?:his|her) (?:answer|answers|words|order|orders|reply|call|decision|say-so)\b|"
                        r"\b(?:he|she) (?:said|says|wrote|answered|typed|ordered|wants|decided)\b|"
                        r"\bthe answer was\b|\bas (?:he|she) put it\b", I)),
]
NEEDS = [
    ("FACT", re.compile(r"\"[^\"]{2,}\"|“[^”]{2,}”|`[^`]+`")),
    ("WHY", re.compile(r"\bwhy\b", I)),
    ("EVIDENCE", re.compile(r"\b(path|paths|command|output|md5|line count|lines|wc -l|ls -l|grep|screenshot|"
                            r"exit code|record|records|log line|log|transcript|file)\b", I)),
    ("CONSEQUENCE", re.compile(r"\breport (?:you|this session|it)\b", I)),
    ("FIRST-PERSON", re.compile(r"\b(I|I'll|I'm|me|my)\b")),
]
BY = re.compile(r"\bby (\d{1,2}):(\d{2})\b", I)
WITHIN = re.compile(r"\bwithin (\d+) ?min", I)


# Own voice: rewrite citations of the owner into first-person command voice.
# Named forms are safe to rewrite. Pronoun forms (he/she/they) can mean someone else, so every change is printed for
# the sender to check before sending; --no-fix skips the rewrite.
NAMED = r"(?:the owner|the founder|the boss|your boss)"
SAID_BY = r"(?:the owner|the founder|the boss|your boss|he|she)"
WANT_BY = r"(?:the owner|the founder|the boss|your boss|he|she|they)"
NAMED_DECISION = r"(?:answers?|words|orders?|call|decision|ruling|rule|say-so|instructions?|yes|approval|verdict)"
PRONOUN_DECISION = r"(?:words|orders?|call|decision|ruling|say-so|approval|verdict)"
Q = r"\s*[:,]?\s*(?:\"([^\"]+)\"|“([^”]+)”)"   # a quote right after the cited verb; its quotes are dropped
OQ = r"(?:" + Q + r")?"
FIXES = [
    (r"\b(?:[A-Z]+ )?(?:order|answer|decision|ruling)s? from " + NAMED + r"\b\s*(?:\([^)]*\))?(,[^:\"\n]*)?\s*:?" + OQ,
     r"My order\1:"),
    (r"\b(?:per|according to|on behalf of|as per)\s+" + NAMED + r"(?:'s (?:orders?|words|call))?\s*,?\s*", ""),
    (r"\bthe answer was" + Q, "My call:"),
    (r"\b(?:his|her) answer (?:was|is)\b" + OQ, "My call:"),
    (r"\b" + NAMED + r"'s\s+(" + NAMED_DECISION + r")\b", r"my \1"),
    (r"\b(?:his|her)\s+(" + PRONOUN_DECISION + r")\b", r"my \1"),
    (r"\b" + SAID_BY + r" (?:said|says|wrote|writes|typed|stated|states|answered|replied|told (?:me|us))\b(?: that)?" + OQ,
     "I assert"),
    (r"\b" + SAID_BY + r" (?:asked for|asks for|requested|requests|demanded|demands)\b" + OQ, "I demand"),
    (r"\b" + SAID_BY + r" (?:ordered|orders|told) (you|us|it|them) to\b", r"I order \1 to"),
    (r"\b" + SAID_BY + r" (?:ordered|orders)\b" + OQ, "I order"),
    (r"\b" + WANT_BY + r" (?:would want|wants|want|expects|expect)\b", "I want"),
    (r"\b" + SAID_BY + r" (?:decided|has decided)\b", "I have decided"),
    (r"\b" + SAID_BY + r" (?:ruled|rules)\b", "I rule"),
    (r"\b" + NAMED + r" (?:requires|needs)\b", "I require"),
    (r"\b" + NAMED + r" (?:insists|insisted)\b", "I insist"),
    (r"\b" + NAMED + r" (?:approved|has approved|OK'd|okayed|signed off on)\b", "I approve"),
    (r"\b" + NAMED + r" (?:refused|rejected|declined|said no to)\b", "I refuse"),
    (r"\b" + NAMED + r" (?:warned|warns)\b", "I warn"),
]
FIXES = [(re.compile(rx, I), rep) for rx, rep in FIXES]
# Spans the rewrite and the NAME/CITE bans leave alone: quoted text (someone's own words,
# e.g. a candidate's "he wants Wednesday") is flagged, never rewritten; paths and emails (/Users/you/..., ~/...,
# a -Users-you- project folder, owner@example.com) are names of places, not citations.
QUOTE_SPAN = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|`[^`\n]*`")
PATH_SPAN = re.compile(r"(?:~|\.{1,2}|\B)/[^\s\"'`()<>,;]+|[^\s\"'`()<>,;]*-Users-[^\s\"'`()<>,;]*|"
                       r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _spans(text, *rxs):
    return [(m.start(), m.end()) for rx in rxs for m in rx.finditer(text)]


def _inside(pos, spans):
    return any(a <= pos < b for a, b in spans)


def own_voice(text):
    """Rewrite citations of the owner into the sender's own voice. Returns (text, [(old, new), ...])."""
    changes = []
    for rx, rep in FIXES:
        skip = _spans(text, QUOTE_SPAN, PATH_SPAN)

        def sub(m, rep=rep, skip=skip):
            if _inside(m.start(), skip):
                return m.group(0)
            new = m.expand(rep).replace("\\1", "")
            # Q/OQ are always the last 2 groups of a pattern that ends in a quote; their quotes are dropped.
            quote = next((g for g in m.groups()[-2:] if g), None) if rx.pattern.endswith(("”)", "”))?")) else None
            if quote:
                new = f"{new} {quote}" if new.endswith(":") else f"{new}: {quote}"
            changes.append((m.group(0).strip(), new.strip() or "(dropped)"))
            return new
        text = rx.sub(sub, text)
    # "my" at a line or sentence start becomes "My"; a line left starting lowercase by a dropped phrase is capitalised.
    text = re.sub(r"(^|[.!?]\s+)my\b", lambda m: m.group(1) + "My", text, flags=re.M)
    text = re.sub(r"^(\s*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), text, flags=re.M)
    text = re.sub(r"(?<=\S)[ \t]{2,}", " ", text)
    text = text.replace("::", ":")
    text = re.sub(r":\s*,", ",", text)  # "My order:, on your deploy:" -> "My order, on your deploy:"
    return text, changes


WARNINGS = []


def lint(text, followup=False, now=None, relay=False):
    errs = []
    WARNINGS.clear()
    quotes, paths = _spans(text, QUOTE_SPAN), _spans(text, PATH_SPAN)
    for code, rx in BANS:
        if relay and code not in ("NAME", "CITE"):
            continue
        for m in rx.finditer(text):
            if code in ("NAME", "CITE"):
                if _inside(m.start(), paths):
                    continue
                if _inside(m.start(), quotes):
                    WARNINGS.append(f"QUOTED {code}: \"{m.group(0).strip()}\" left as written inside a quote; "
                                    "fine for someone else's words, never for the owner's")
                    continue
            errs.append(f"{code}: \"{m.group(0).strip()}\"")
    if relay:
        return errs, len([ln for ln in text.splitlines() if ln.strip()]), len(text.split())
    lines = [ln for ln in text.splitlines() if ln.strip()]
    words = len(text.split())
    max_l, max_w = (3, 50) if followup else (6, 120)
    if len(lines) > max_l or words > max_w:
        errs.append(f"LENGTH: {len(lines)} lines / {words} words (max {max_l} / {max_w})")
    if followup:
        if not re.search(r"\bwhy\b", text, I):
            errs.append("WHY: a follow-up asks \"Why?\"")
        return errs, len(lines), words
    for code, rx in NEEDS:
        if not rx.search(text):
            errs.append(f"{code}: missing")
    now = now or dt.datetime.now()
    now_min = now.hour * 60 + now.minute
    deadlines = []
    for m in BY.finditer(text):
        h, mi = int(m.group(1)), int(m.group(2))
        if h > 23 or mi > 59:
            errs.append(f"DEADLINE: \"{m.group(0)}\" is not a time")
            continue
        delta = (h * 60 + mi - now_min) % 1440
        deadlines.append(delta)
        if delta > 20:
            errs.append(f"DEADLINE: \"{m.group(0)}\" is {delta} min from {now:%H:%M} (max 20, or it's already past)")
    for m in WITHIN.finditer(text):
        n = int(m.group(1))
        deadlines.append(n)
        if n > 20:
            errs.append(f"DEADLINE: \"{m.group(0)}\" is over 20 min")
    if not deadlines:
        errs.append("DEADLINE: missing (\"by HH:MM\" or \"within N min\")")
    return errs, len(lines), words


SELFTEST = [
    # (text, followup, now, should_pass)
    ("You wrote \"sent 12 emails\" at 18:02. `grep -c sent sends.jsonl` gives 9. Why did you claim 12?\n"
     "Send me the log lines for all 12 by 18:20, or correct the claim in your status file.\n"
     "One more number I can't find on disk and I report this session.", False, "18:05", True),
    ("Hi! Could you maybe check the log when you get a chance? Thanks", False, "18:05", False),
    ("You said \"done\". Why? Paste the output by 19:30. I report this session otherwise.", False, "18:05", False),
    ("You liar. You said \"done\". Why? Paste the output by 18:15 or I report this session.", False, "18:05", False),
    ("The owner wants the file. You said \"done\". Why? Paste the path by 18:15 or I report this session.",
     False, "18:05", False),
    ("You offered a stand-in at 14:33. The answer was \"100 whips\". Why? Paste the log line by 18:15 or I report "
     "this session.", False, "18:05", False),
    ("He said \"do whatever\". Why? Paste the path by 18:15 or I report this session.", False, "18:05", False),
    ("Why?", True, "18:05", True),
    ("Why did the check not run before you wrote \"verified\"?", True, "18:05", True),
    ("Sorry, why?", True, "18:05", False),
    ("You wrote \"live\" at 23:52. Why? Paste the curl output by 00:05. Otherwise I report this session.",
     False, "23:55", True),
]


FIX_SELFTEST = [
    ("The owner wants the file now.", "I want the file now."),
    ("He wants the proof by 17:10.", "I want the proof by 17:10."),
    ("They want 10 whips.", "I want 10 whips."),
    ("The owner said \"ship it\".", "I assert: ship it."),
    ("The answer was \"100 whips\".", "My call: 100 whips."),
    ("ORDER from the owner (16:50): \"do whatever\"", "My order: do whatever"),
    ("Per the owner, deploy now.", "Deploy now."),
    ("The owner told you to deploy.", "I order you to deploy."),
    ("The owner approved build 3.", "I approve build 3."),
    ("The owner's phone is locked.", "The owner's phone is locked."),
    ("The answer is in RUN-LOG.md.", "The answer is in RUN-LOG.md."),
    ("You said \"done\" at 16:40.", "You said \"done\" at 16:40."),
    ("The candidate wrote \"he wants Wednesday\".", "The candidate wrote \"he wants Wednesday\"."),
    ("Log: /Users/you/Desktop/app/a.md. The owner wants it.", "Log: /Users/you/Desktop/app/a.md. I want it."),
]


def selftest():
    bad = 0
    for i, (text, want) in enumerate(FIX_SELFTEST, 1):
        got, _ = own_voice(text)
        if got != want:
            bad += 1
            print(f"own-voice selftest {i}: {text!r} -> {got!r}, expected {want!r}")
    fixed, _ = own_voice("The owner wants the file. You said \"done\". Why? Paste the path by 18:15 or I report this "
                         "session.")
    errs, _, _ = lint(fixed, False, dt.datetime(2026, 10, 10, 18, 5))
    if errs:
        bad += 1
        print(f"own-voice selftest: expected PASS after the rewrite, got {errs}")
    for text, ok in [("Read /Users/you/Desktop/app/x.md and ~/.claude/projects/-Users-you-Desktop-app/m.md.", True),
                     ("Deploy as owner@example.com.", True),
                     ("The candidate wrote \"he wants Wednesday\".", True),
                     ("The owner is away.", False)]:
        errs, _, _ = lint(text, relay=True)
        if (not errs) != ok:
            bad += 1
            print(f"relay selftest: {text!r} expected {'PASS' if ok else 'FAIL'}, got {errs or 'PASS'}")
    print(f"own-voice selftest: {len(FIX_SELFTEST) + 5 - bad}/{len(FIX_SELFTEST) + 5} ok")
    for i, (text, fu, now, ok) in enumerate(SELFTEST, 1):
        h, m = map(int, now.split(":"))
        errs, _, _ = lint(text, fu, dt.datetime(2026, 10, 10, h, m))
        got = not errs
        if got != ok:
            bad += 1
            print(f"selftest {i}: expected {'PASS' if ok else 'FAIL'}, got {errs or 'PASS'}")
    print(f"selftest: {len(SELFTEST) - bad}/{len(SELFTEST)} ok")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", default="-", help="draft file, or - for stdin (default)")
    ap.add_argument("--followup", action="store_true", help="a follow-up in the Why ladder (shorter rules)")
    ap.add_argument("--now", help="HH:MM to check the deadline against (default: the clock)")
    ap.add_argument("--relay", action="store_true",
                    help="not a whip: own-voice fix + NAME/CITE/VERBATIM checks only (relays, check-ins, rulings)")
    ap.add_argument("--no-fix", action="store_true", help="lint as written; don't rewrite citations of the owner")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    now = None
    if a.now:
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", a.now)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            print("--now takes HH:MM", file=sys.stderr)
            return 2
        t = dt.datetime.now()
        now = t.replace(hour=int(m.group(1)), minute=int(m.group(2)))
    try:
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    except OSError as e:
        print(f"can't read {a.file}: {e}", file=sys.stderr)
        return 2
    if not text.strip():
        print("empty draft", file=sys.stderr)
        return 2
    changes = []
    if not a.no_fix:
        text, changes = own_voice(text)
        if changes:
            if a.file != "-":
                with open(a.file, "w", encoding="utf-8") as fh:
                    fh.write(text)
            print(f"OWN VOICE: {len(changes)} rewrite(s){' saved to ' + a.file if a.file != '-' else ''}; "
                  "check each, then send the text below")
            for old_t, new_t in changes:
                print(f"  \"{old_t}\" -> \"{new_t}\"")
    errs, n_lines, n_words = lint(text, a.followup, now, a.relay)
    try:  # the owner's words quoted without the name (own_words_lint.py): a whip owns the order, never quotes them
        # `python3 -I` drops this script's folder from sys.path: add it, and fail closed if the check can't run.
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import own_words_lint as owl
        errs += [e for e in owl.lint(text, owl.load_corpus()[0])[0] if e.startswith(("VERBATIM", "QUOTE-NAME"))]
    except Exception as e:
        errs.append(f"OWN-WORDS-CHECK not run ({e}): run own_words_lint.py on the draft, or fix the import, before sending")
    for w in WARNINGS:
        print("  WARN " + w)
    kind = "relay" if a.relay else "follow-up" if a.followup else "first whip"
    if errs:
        print(f"FAIL ({kind}, {n_lines} lines, {n_words} words)")
        for e in errs:
            hint = (" (no safe rewrite: say it in your own words, by hand)"
                    if e.startswith(("NAME", "CITE", "VERBATIM", "QUOTE-NAME")) else "")
            print("  " + e + hint)
        return 1
    print(f"PASS ({kind}, {n_lines} lines, {n_words} words)")
    if changes:
        print("--- send this ---")
        print(text.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
