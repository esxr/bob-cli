#!/usr/bin/env python3
"""Lint a message to another session: the sender owns the order and never cites the owner. Read-only, stdlib only.

Agents own what they say. A message to another session states the order or ruling in the sender's own voice, first
person, and still says what the owner wants done. It never cites the owner: no quote of the owner's words (with or
without the word "owner"), no "the owner said", "the owner's words", "ORDER from the owner", "his answer was", "he
wants". The owner's exact words stay only in the records kept for them. This lint is for messages (SendMessage
drafts, orders, rulings, relays, whips), never for those records.

ERROR (fails the draft):
  CITE-NAME     the owner / the founder + a speech verb within 3 words ("the owner said", "the owner at 16:50 typed")
  CITE-WORDS    a possessive + an authority noun: "the owner's (own) words", "his answer", "the founder's order",
                "the user's picker answer", "his 16:33 answers"
  CITE-FROM     "ORDER/ANSWERS from the owner", "from the owner", "per the owner", "the owner:", "the owner, 16:33"
  QUOTE-NAME    a quotation right after the owner / the founder ("the owner at 16:50 (line 210): \"...\"")
  VERBATIM      a quoted span that is the owner's recorded words (2+ words), with or without the word "owner"
  VERBATIM-RUN  7+ words in a row of the owner's recorded words, quoted or not
WARN (printed; fails only with --strict):
  CITE-HE       he/she + said/wants/asked/answered/told/wrote/typed/replied/ordered/picked: fine for a third party,
                a citation if "he" is the owner, so rewrite it in your own voice
  VERBATIM-1    a one-word quote equal to one of the owner's one-word answers

Instead of: The owner at 16:50:14: "the work must be complete".
Write:      Deploys are your calls now. I judge you only on complete work: every item PASS.

The owner's recorded words come from quotes the records put next to "the owner" ("the owner, 14:05: \"...\"") in
~/.claude/CLAUDE.md, every memory folder and every personal SKILL.md, plus any --corpus file.

usage: own_words_lint.py [FILE|-] [--strict] [--corpus FILE ...] [--no-records] [--show-corpus N] [--selftest]
exit: 0 = PASS, 1 = FAIL, 2 = usage error
"""
import argparse
import glob
import os
import re
import sys

I = re.I
H = os.path.expanduser("~")
RECORDS = [os.path.join(H, ".claude/CLAUDE.md")]
RECORD_GLOBS = [os.path.join(H, ".claude/projects/*/memory/*.md"), os.path.join(H, ".claude/skills/*/SKILL.md")]

NAME = r"(?:the owner|the founder)"
POSS = r"(?:the owner(?:'s|’s)|the founder(?:'s|’s)|the user(?:'s|’s)|his|her)"
VERBS = (r"(?:said|says|saying|asked|asks|wants|wanted|ordered|orders|told|tells|wrote|writes|typed|types|answered|"
         r"answers|picked|picks|chose|clicked|approved|ruled|confirmed|replied|insists|insisted|instructed|demands|"
         r"demanded|requested|meant|means|put it)")
NOUNS = (r"(?:words?|order|orders|answer|answers|ruling|rulings|instruction|instructions|directive|directives|say-so|"
         r"click|verdict|yes)")
CITES = [
    ("CITE-NAME", re.compile(rf"\b{NAME}\b(?:\s+[^\s.;]+){{0,3}}?\s+{VERBS}\b", I)),
    ("CITE-WORDS", re.compile(rf"\b{POSS}\s+(?:(?:own|exact|latest|new|clicked|picker|typed|[\d:]+)\s+){{0,2}}{NOUNS}\b", I)),
    ("CITE-FROM", re.compile(rf"\b(?:orders?|answers?|ruling|rulings|words|message)\s+from\s+(?:{NAME}|him)\b|"
                             rf"\b(?:from|per)\s+the owner\b(?!['’]s)|\bthe owner\s*:|\bthe owner,\s*\d|\(\s*the owner\b", I)),
]
WARNS = [("CITE-HE", re.compile(r"\b(?:he|she)\s+(?:said|says|wants|wanted|asked|answered|told|wrote|typed|replied|"
                                r"ordered|picked|clicked)\b", I))]
QUOTE = re.compile(r"[\"“]([^\"“”\n]{1,600})[\"”]")
ANCHOR = re.compile(r"\b(?:the owner(?:'s|’s)?|the founder(?:'s)?|he typed|he picked|he answered|he said|his (?:own )?words|"
                    r"his answers?)\b", I)
# the text between an anchor and the quote ends like an attribution: a colon, comma, "=" or a speech word
GAP_OK = re.compile(rf"(?:[:,=]|\b{VERBS}|\b{NOUNS})[\s*_]*$", I)
BREAK = re.compile(r"[.!?]\s|\||[\"“”]")


def words(s):
    return re.findall(r"[a-z0-9']+", s.lower().replace("’", "'"))


def his_quotes(text):
    """Quotes the record puts next to the owner: the first right after an attribution, then the ones chained to it."""
    out = []
    for line in text.splitlines():
        if "\"" not in line and "“" not in line:
            continue
        quotes = list(QUOTE.finditer(line))
        taken = set()
        for a in ANCHOR.finditer(line):
            prev = None
            for q in quotes:
                if q.start() < a.end():
                    continue
                gap = line[(prev.end() if prev else a.end()):q.start()]
                if prev is None:
                    if len(gap) > 160 or BREAK.search(gap) or not GAP_OK.search(gap.strip() or ":"):
                        break
                elif len(gap) > 60 or BREAK.search(gap):
                    break
                if q.start() not in taken:
                    taken.add(q.start())
                    out.append(q.group(1))
                prev = q
        for q in quotes:  # picker format: "question"="answer"
            if q.start() > 0 and line[q.start() - 1] == "=" and q.start() not in taken:
                out.append(q.group(1))
    return out


def load_corpus(extra=(), records=True):
    files = list(extra)
    if records:
        files += RECORDS
        for g in RECORD_GLOBS:
            files += sorted(glob.glob(g))
    quotes, n_files = [], 0
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        n_files += 1
        quotes += his_quotes(text)
    return build(quotes), n_files


def build(quotes):
    seqs = {tuple(w) for w in (words(q) for q in quotes) if w}
    grams = set()
    for s in seqs:
        for i in range(len(s) - 6):
            grams.add(s[i:i + 7])
    joined = [" " + " ".join(s) + " " for s in seqs]
    ones = {s[0] for s in seqs if len(s) == 1}
    return {"seqs": seqs, "grams": grams, "joined": joined, "ones": ones}


def lint(text, corpus, strict=False):
    errs, warns = [], []
    for code, rx in CITES:
        for m in rx.finditer(text):
            errs.append(f"{code}: \"{m.group(0).strip()}\"")
    for line in text.splitlines():
        quotes = list(QUOTE.finditer(line))
        for a in re.finditer(rf"\b{NAME}\b", line, I):
            for q in quotes:
                if q.start() < a.end():
                    continue
                gap = line[a.end():q.start()]
                if len(gap) <= 80 and not BREAK.search(gap) and GAP_OK.search(gap.strip() or ":"):
                    errs.append(f"QUOTE-NAME: \"{line[a.start():q.end()].strip()[:120]}\"")
                break
    flagged = set()
    for q in QUOTE.finditer(text):
        w = words(q.group(1))
        if not w:
            continue
        span = " " + " ".join(w) + " "
        if len(w) == 1:
            if w[0] in corpus["ones"]:
                warns.append(f"VERBATIM-1: \"{q.group(1)}\" is one of the owner's one-word answers")
            continue
        hit = any(span in j for j in corpus["joined"]) if len(w) >= 3 else tuple(w) in corpus["seqs"]
        hit = hit or any(len(j.split()) >= 4 and j in span for j in corpus["joined"])
        if hit:
            flagged.add(q.group(1))
            errs.append(f"VERBATIM: \"{q.group(1)[:120]}\" is the owner's recorded words")
    plain = re.sub(r"`[^`]*`", " ", text)
    for q in flagged:
        plain = plain.replace(q, " ")
    w = words(plain)
    runs = sorted({" ".join(w[i:i + 7]) for i in range(len(w) - 6) if tuple(w[i:i + 7]) in corpus["grams"]})
    if runs:
        errs.append(f"VERBATIM-RUN: \"{runs[0]}\" (+{len(runs) - 1} more 7-word runs) is the owner's recorded words")
    for code, rx in WARNS:
        for m in rx.finditer(text):
            warns.append(f"{code}: \"{m.group(0)}\" (a citation if \"he\" is the owner)")
    if strict:
        errs, warns = errs + warns, []
    return errs, warns


TEST_CORPUS = ["tell it to do whatever it takes but the work must be complete", "Install now, DND is on",
               "check it 10 times and ask it not to stop for these small things and do these by itself or it "
               "will be replaced", "Keep it, fix my feedback", "check it", "Yes"]
SELFTEST = [
    # (text, strict, should_pass)
    ("The owner at 16:50:14 (questions.md line 210): \"tell it to do whatever it takes but the work must be complete\".",
     False, False),
    ("ORDER from the owner (16:50:14): deploys are yours.", False, False),
    ("His answer was \"Install now, DND is on\".", False, False),
    ("On your picker: \"check it 10 times and ask it not to stop for these small things\".", False, False),
    ("New standing rule, the owner's own words at 16:33:52: tagged revisions are yours.", False, False),
    ("The owner said the work must be complete.", False, False),
    ("A reviewer relayed his 16:33 answers: keep it.", False, False),
    ("Do these yourself: ask it not to stop for these small things and do these by itself.", False, False),
    ("He wants the work complete.", False, True),
    ("He wants the work complete.", True, False),
    ("Deploys, the promote and PITR are your calls now. I judge you only on complete work: every D item PASS.",
     False, True),
    ("Checked. Build 3 is on the owner's iPhone, and the app shows \"Cost not published\" on every card.", False, True),
    ("You wrote \"done\" at 16:12. `ls proof/` shows 0 files. Why?", False, True),
    ("A paid plan goes to the owner through a reviewer. The candidate said she can do Tuesday 14:00.", False, True),
    ("The stop was \"driver error: page.evaluate: Target crashed\", before the goto.", False, True),
    ("Reply \"yes\" when the file is in.", False, True),
]


def selftest():
    corpus = build(TEST_CORPUS)
    bad = 0
    for i, (text, strict, ok) in enumerate(SELFTEST, 1):
        errs, _ = lint(text, corpus, strict)
        if (not errs) != ok:
            bad += 1
            print(f"selftest {i}: expected {'PASS' if ok else 'FAIL'}, got {errs or 'PASS'}")
    # the record parser: quotes after his name are his; agent quotes on the same line are not
    rec = ("| x | **The owner, 16:33:52 (picker)**: \"Keep it, fix my feedback\"; \"Install now, DND is on\"; web key: "
           "\"check it\". A reviewer: the stop \"driver error: Target crashed\" is soft. |\n"
           "The owner's X rule is not triggered. Conditions: stop starts \"driver error: page.evaluate\"\n"
           "- the owner, 2026-10-08: \"use subagents very sparingly\"\n")
    got = his_quotes(rec)
    want = ["Keep it, fix my feedback", "Install now, DND is on", "check it", "use subagents very sparingly"]
    if got != want:
        bad += 1
        print(f"selftest parser: expected {want}, got {got}")
    n = len(SELFTEST) + 1
    print(f"selftest: {n - bad}/{n} ok")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", default="-", help="draft file, or - for stdin (default)")
    ap.add_argument("--strict", action="store_true", help="WARN lines fail the draft too")
    ap.add_argument("--corpus", nargs="*", default=[], help="extra record files that hold the owner's words")
    ap.add_argument("--no-records", action="store_true", help="skip the default records (tests)")
    ap.add_argument("--show-corpus", type=int, metavar="N", help="print the corpus size and N sample quotes, then exit")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    corpus, n_files = load_corpus(a.corpus, not a.no_records)
    if a.show_corpus is not None:
        print(f"corpus: {len(corpus['seqs'])} distinct quotes of the owner from {n_files} files")
        for s in sorted(corpus["seqs"], key=len, reverse=True)[:a.show_corpus]:
            print("  " + " ".join(s)[:150])
        return 0
    try:
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    except OSError as e:
        print(f"can't read {a.file}: {e}", file=sys.stderr)
        return 2
    if not text.strip():
        print("empty draft", file=sys.stderr)
        return 2
    errs, warns = lint(text, corpus, a.strict)
    tag = f"{len(text.split())} words; corpus {len(corpus['seqs'])} quotes from {n_files} files"
    for w in warns:
        print("  WARN " + w)
    if errs:
        print(f"FAIL ({tag})")
        for e in errs:
            print("  " + e)
        print("  Fix: say it as your own order, first person. State the rule or ruling itself, without the owner's name or words.")
        return 1
    print(f"PASS ({tag})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
