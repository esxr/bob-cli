#!/usr/bin/env python3
"""verify_goal.py: check that a GOAL file is objective, measurable and provable.

A goal passes when it:
  - is under --max-chars characters (default 4000), counted on the stripped text;
  - starts with "# GOAL: <title>";
  - has subgoals "## G1: ...", "## G2: ..." numbered without gaps;
  - gives every subgoal a TO-DO, a PROOF and a NOT-PROOF (NOT TO-DO is recommended);
  - names a concrete artifact in every PROOF (screenshot, recording, log, command
    output, test result, API response, dashboard, commit, file...) or a `command`;
  - has a number, threshold or all/none-style check in every subgoal's heading or PROOF;
  - keeps subjective and vague words ("good", "fast", "fun", "etc", "some") out of
    headings and PROOFs (quoted text, `code` and URLs are ignored);
  - has no unfilled placeholders (<Name>, TBD, TODO, XXX, ???);
  - ends with a "Done when" (or "DONE =") line that names the subgoals;
  - warns when the title has a deadline and no "Past the deadline ... keep going" line,
    and when a date in the title or Done line has passed with no "passed" beside it;
  - carries the Wiki and skills block in the header (before G1): `/llm-wiki` outside
    the loop, `/plugin-dev:skill-development` for skill gaps, `/bob knowledge` every 3 h
    to keep the wiki and skills current, and `/bob reframe` every 3 h to re-audit proof
    and drift against the goal (the older 10-min wiki loop and 45-min or `/loop 30m`
    reframe pass with a warning); warns when `skills.md` is missing from the header or
    the Done line (--no-wiki-loop skips this when the requester drops it).

Usage:
  verify_goal.py GOAL.md                # report; exit 0 = PASS, 1 = FAIL, 2 = usage error
  verify_goal.py GOAL.md --fenced       # on PASS, also print the goal in a safe code fence
  verify_goal.py - < GOAL.md            # read stdin
  verify_goal.py GOAL.md --json         # machine-readable report
  verify_goal.py GOAL.md --no-wiki-loop # the requester dropped the Wiki and skills block
  verify_goal.py --selftest             # built-in tests plus the bundled examples

Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

MAX_CHARS = 4000

TITLE_RE = re.compile(r"^#\s+GOAL:\s*(\S.{3,})$")
SUBGOAL_RE = re.compile(r"^##\s+G(\d+)\s*[:.)–—-]\s*(\S.*?)\s*$")
OTHER_HEADING_RE = re.compile(r"^#{1,2}\s+(?!G\d)")
DONE_RE = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?\s*DONE\b", re.IGNORECASE)
MARKER_RE = re.compile(
    r"(?<![A-Za-z-])(NOT[ -]TO-DOS?|TO-DOS?|NOT[ -]PROOFS?|PROOFS?)\**\s*:\**"
)

# Quoted text, inline code and URLs are literal, so the word lint ignores them.
MASK_RE = re.compile(
    r"`[^`\n]*`|\"[^\"\n]*\"|“[^”\n]*”|‘[^’\n]*’|https?://\S+"
)

SUBJECTIVE = [
    "good", "great", "nice", "nicely", "better", "best", "clean", "cleaner",
    "beautiful", "pretty", "elegant", "intuitive", "user-friendly", "polish", "polished",
    "fun", "engaging", "enjoyable", "awesome", "amazing", "cool", "robust",
    "seamless", "seamlessly", "smooth", "smoothly", "fast", "faster", "quick",
    "quickly", "easy", "easily", "simple", "simply", "appropriate",
    "appropriately", "reasonable", "reasonably", "adequate", "sufficient",
    "proper", "properly", "high-quality", "modern", "professional", "optimal",
    "optimized", "optimize", "improve", "improved", "improves", "enhance",
    "enhanced", "significant", "significantly", "efficient", "efficiently",
    "scalable", "stable", "reliable", "responsive", "satisfying", "compelling",
    "attractive", "sleek", "solid", "decent", "perfect", "perfectly", "feels",
    "looks", "look good", "works well",
]
VAGUE = [
    "etc", "and so on", "some", "several", "various", "a few", "many",
    "lots of", "a lot", "maybe", "probably", "hopefully", "ideally", "try to",
    "if possible", "where possible", "as needed", "as appropriate",
    "when needed", "somehow", "stuff", "things like",
]
MODALS = ["should", "could", "might"]
RELATIVE_TIME = [
    "tomorrow", "yesterday", "next week", "next month", "this week",
    "this month", "soon", "later", "asap", "eventually", "someday",
    "in a few days",
]
EVIDENCE = [
    "screenshot", "screen recording", "recording", "video", "clip", "gameplay",
    "playtest", "log", "console", "output", "stdout", "stderr", "exit", "test",
    "passed", "ci", "run", "workflow", "http", "status", "curl", "api",
    "response", "json", "csv", "dashboard", "analytics", "metric", "chart",
    "report", "file", "commit", "sha", "pr", "pull request", "url", "link",
    "email", "inbox", "sent", "thread", "message", "ffprobe", "profiler",
    "microprofiler", "trace", "dump", "query", "row", "table", "database",
    "datastore", "receipt", "transaction", "version", "build", "artifact",
    "page", "preview", "export", "render", "photo", "image", "png", "jpg",
    "mp4", "webm", "gh", "git", "count", "fetch", "snapshot", "readout",
    "event", "invoice", "diff", "counter", "graph", "frame",
]
MEASURABLE_WORDS = re.compile(
    r"(?<![\w-])(all|every|each|none|zero|both|no|only|exactly)(?![\w-])",
    re.IGNORECASE,
)
# The Wiki and skills block: every goal reads the wiki and the skills first, builds
# missing skills with plugin-dev, keeps both current every 3 hours (a recurring CronCreate,
# not `/loop 3h`, whose cloud question would stop an unattended session), and re-audits proof
# and drift with /reframe every 3 hours (each run arms the next with a one-shot cron).
# the owner, 22 Oct 2026 18:28: "runs every 3 hours instead of 30 mins". The older 10-minute
# wiki loop and 45-minute (or `/loop 30m`) reframe still pass with a warning: the session
# runs them every 3 hours. All four live in the
# header (the text before G1); the first-run `/llm-wiki` must appear outside the
# loop command. `/bob knowledge` (the central wiki every bob shares) counts as `/llm-wiki`; since
# 20 Oct 2026 it is the one sessions use.
WIKI_CMD = r"/(?:llm-wiki|bob knowledge)(?![\w-])"
# `/bob reframe` (the reframe skill with bob's record as the census, bob skill 0.8.0) counts as `/reframe`.
REFRAME_CMD = r"/(?:reframe|bob reframe)(?![\w-])"
EVERY_3H = r"[^\n]*?every\s+3\s*h(?:ours?)?\b"
WIKI_3H = WIKI_CMD + EVERY_3H
WIKI_OLD = r"/loop\s+10m\s+" + WIKI_CMD
REFRAME_OLD = r"/loop\s+30m\s+" + REFRAME_CMD + r"|" + REFRAME_CMD + r"[^\n]*every\s+45\s*min"
LOOP_CMD_RE = re.compile(r"/loop\s+\S+\s+" + WIKI_CMD + r"|" + WIKI_3H)
WIKI_LOOP = [
    ("first", re.compile(WIKI_CMD), "`/bob knowledge` (or `/llm-wiki`) before G1", "run `/bob knowledge` on the goal's topic and check the existing skills first"),
    ("any", re.compile(r"/plugin-dev:skill-development(?![\w-])"), "`/plugin-dev:skill-development` before G1", "build or update skills and sub-skills only via `/plugin-dev:skill-development`"),
    ("any", re.compile(WIKI_3H + r"|" + WIKI_OLD), "`/bob knowledge` (or `/llm-wiki`) every 3 h before G1", "add `/bob knowledge unsupervised: ...` every 3 h, a recurring `CronCreate` `m */3 * * *` (not `/loop 3h`), to update the wiki and the skills it touches"),
    ("any", re.compile(REFRAME_CMD + EVERY_3H + r"|" + REFRAME_OLD), "`/bob reframe` every 3 h before G1", "add `/bob reframe the live /goal: ...` every 3 h, each run arming the next with a one-shot `CronCreate` 3 h after it ends"),
]
# Cadences from before 22 Oct 2026: they pass, with a warning to write the 3-hour line.
OLD_CADENCE = [
    (re.compile(WIKI_3H), re.compile(WIKI_OLD), "the wiki loop says `/loop 10m`: since 22 Oct 2026 it runs every 3 h (`/bob knowledge unsupervised: ...` every 3 h, a recurring `CronCreate` `m */3 * * *`)"),
    (re.compile(REFRAME_CMD + EVERY_3H), re.compile(REFRAME_OLD), "the reframe runs every 45 min or 30 min: since 22 Oct 2026 it runs every 3 h (each run arms the next 3 h after it ends)"),
]
WIKI_BLOCK_RE = re.compile(r"^\s*(?:\*\*)?\s*Wiki and skills", re.IGNORECASE | re.MULTILINE)
PLACEHOLDER_RE = re.compile(r"<[A-Za-z][^<>\n]{0,40}>")
TODO_RE = re.compile(r"(?<![\w-])(TBD|TODO|FIXME|XXX)(?![\w-])|\?\?\?|lorem ipsum", re.IGNORECASE)


def term_regex(terms: list[str], plural: bool = False) -> re.Pattern[str]:
    parts = sorted((re.escape(t).replace(r"\ ", r"\s+") for t in terms), key=len, reverse=True)
    suffix = r"(?:e?s)?" if plural else ""
    return re.compile(r"(?<![\w-])(" + "|".join(parts) + r")" + suffix + r"(?![\w-])", re.IGNORECASE)


SUBJECTIVE_RE = term_regex(SUBJECTIVE)
VAGUE_RE = term_regex(VAGUE)
MODAL_RE = term_regex(MODALS)
RELATIVE_RE = term_regex(RELATIVE_TIME)
EVIDENCE_RE = term_regex(EVIDENCE, plural=True)
CODE_RE = re.compile(r"`[^`\n]+`")

KIND = {
    "TO-DO": "TO-DO", "TO-DOS": "TO-DO",
    "NOT TO-DO": "NOT TO-DO", "NOT-TO-DO": "NOT TO-DO", "NOT TO-DOS": "NOT TO-DO", "NOT-TO-DOS": "NOT TO-DO",
    "PROOF": "PROOF", "PROOFS": "PROOF",
    "NOT-PROOF": "NOT-PROOF", "NOT PROOF": "NOT-PROOF", "NOT-PROOFS": "NOT-PROOF", "NOT PROOFS": "NOT-PROOF",
}


@dataclass
class Issue:
    level: str  # ERROR or WARN
    where: str
    line: int
    message: str


@dataclass
class Subgoal:
    id: str
    title: str
    line: int
    markers: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class Report:
    source: str
    chars: int
    max_chars: int
    passed: bool = False
    wiki_checked: bool = True
    subgoals: list[Subgoal] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "ERROR"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "WARN"]


def mask(text: str) -> str:
    return MASK_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


PAST_RE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)(?:[ T](\d{1,2}):(\d\d))?")


def past_dates(seg: str, now: datetime) -> list[str]:
    """ISO dates in seg that are before now (a date with no time counts to 23:59)."""
    out = []
    for m in PAST_RE.finditer(seg):
        y, mo, d, h, mi = m.groups()
        try:
            when = datetime(int(y), int(mo), int(d), int(h) if h else 23, int(mi) if mi else 59)
        except ValueError:
            continue
        if when < now:
            out.append(m.group(0))
    return out


def verify(text: str, source: str = "<goal>", max_chars: int = MAX_CHARS, wiki_loop: bool = True,
           now: datetime | None = None) -> Report:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    body = text.strip()
    rep = Report(source=source, chars=len(body), max_chars=max_chars, wiki_checked=wiki_loop)
    issues = rep.issues

    def add(level: str, where: str, offset_or_line: int, msg: str, is_line: bool = False) -> None:
        ln = offset_or_line if is_line else line_of(text, offset_or_line)
        issues.append(Issue(level, where, ln, msg))

    if not body:
        add("ERROR", "file", 1, "goal is empty", True)
        return rep
    if rep.chars >= max_chars:
        add("ERROR", "length", 1, f"{rep.chars} characters; must be under {max_chars} (cut {rep.chars - max_chars + 1}+)", True)

    lines = text.split("\n")
    offsets = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1
    masked = mask(text)

    first = next((i for i, ln in enumerate(lines) if ln.strip()), 0)
    if not TITLE_RE.match(lines[first].strip()):
        add("ERROR", "title", first + 1, 'first line must be "# GOAL: <outcome>"', True)

    title_masked = masked[offsets[first]:offsets[first] + len(lines[first])]
    for rx, label in ((SUBJECTIVE_RE, "subjective"), (VAGUE_RE, "vague")):
        for m in rx.finditer(title_masked):
            add("ERROR", "title", offsets[first] + m.start(), f'{label} term "{m.group(1)}" in title; state the end state')

    # Locate subgoal headings, other top headings and the Done line.
    heads: list[tuple[int, str, str]] = []
    enders: list[int] = []
    done_line = -1
    in_fence = False
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = SUBGOAL_RE.match(ln)
        if m:
            heads.append((i, m.group(1), m.group(2)))
            continue
        if DONE_RE.match(ln):
            if done_line < 0 or i > done_line:
                done_line = i
            enders.append(i)
        elif OTHER_HEADING_RE.match(ln) and i != first:
            enders.append(i)

    if not heads:
        add("ERROR", "subgoals", 1, 'no subgoals found; use "## G1: <measurable outcome>"', True)
    for n, (i, num, _) in enumerate(heads, start=1):
        if int(num) != n:
            add("ERROR", f"G{num}", i + 1, f"subgoals must run G1..Gn without gaps; expected G{n}, found G{num}", True)

    for idx, (i, num, title) in enumerate(heads):
        gid = f"G{num}"
        end_candidates = [h[0] for h in heads[idx + 1:]] + [e for e in enders if e > i]
        end = min(end_candidates) if end_candidates else len(lines)
        start_off = offsets[i] + len(lines[i]) + 1 if i + 1 < len(lines) else len(text)
        end_off = offsets[end] if end < len(lines) else len(text)
        block = text[start_off:end_off]
        sg = Subgoal(id=gid, title=title, line=i + 1)
        rep.subgoals.append(sg)

        found = list(MARKER_RE.finditer(block))
        segments: list[tuple[str, int, int]] = []  # kind, abs start, abs end
        for k, m in enumerate(found):
            kind = KIND.get(m.group(1).upper().replace("  ", " "), m.group(1).upper())
            seg_end = found[k + 1].start() if k + 1 < len(found) else len(block)
            segments.append((kind, start_off + m.end(), start_off + seg_end))
            sg.markers.setdefault(kind, []).append(block[m.end():seg_end].strip(" \n-*;.").strip())

        for kind in ("TO-DO", "PROOF", "NOT-PROOF"):
            if not any(s.strip() for s in sg.markers.get(kind, [])):
                add("ERROR", gid, i + 1, f"missing {kind}", True)
        if "NOT TO-DO" not in sg.markers:
            add("WARN", gid, i + 1, "no NOT TO-DO (list the tempting wrong moves)", True)

        proofs = sg.markers.get("PROOF", [])
        for p in proofs:
            if p and len(p) < 12:
                add("ERROR", f"{gid} PROOF", i + 1, f'PROOF too thin: "{p}"', True)
            if p and not (EVIDENCE_RE.search(p) or CODE_RE.search(p) or re.search(r"(?<![\w-])G\d+(?![\w-])", p)):
                add("ERROR", f"{gid} PROOF", i + 1, "PROOF names no artifact (screenshot, recording, log, output, test, API response, dashboard, commit, file...)", True)
        for np_ in sg.markers.get("NOT-PROOF", []):
            if np_ and any(np_ == p for p in proofs):
                add("ERROR", f"{gid} NOT-PROOF", i + 1, "NOT-PROOF repeats the PROOF", True)

        measurable_text = title + " " + " ".join(proofs)
        if not (re.search(r"\d", measurable_text) or MEASURABLE_WORDS.search(measurable_text)):
            add("ERROR", gid, i + 1, "not measurable: give the heading or PROOF a number, threshold, date or all/none check", True)

        # Word lint. Headings and PROOFs: errors. TO-DO: warnings. NOT TO-DO / NOT-PROOF: ignored.
        head_masked = masked[offsets[i]:offsets[i] + len(lines[i])]
        for rx, label in ((SUBJECTIVE_RE, "subjective"), (VAGUE_RE, "vague")):
            for m in rx.finditer(head_masked):
                add("ERROR", f"{gid} heading", offsets[i] + m.start(), f'{label} term "{m.group(1)}" in heading; replace it with a number or observable fact')
        for kind, a, b in segments:
            seg = masked[a:b]
            if kind == "PROOF":
                for rx, label in ((SUBJECTIVE_RE, "subjective"), (VAGUE_RE, "vague")):
                    for m in rx.finditer(seg):
                        add("ERROR", f"{gid} PROOF", a + m.start(), f'{label} term "{m.group(1)}" in PROOF; state what the artifact shows')
                for m in MODAL_RE.finditer(seg):
                    add("WARN", f"{gid} PROOF", a + m.start(), f'"{m.group(1)}" in PROOF; state what the artifact shows, not what it should show')
            elif kind == "TO-DO":
                for rx, label in ((SUBJECTIVE_RE, "subjective"), (VAGUE_RE, "vague")):
                    for m in rx.finditer(seg):
                        add("WARN", f"{gid} TO-DO", a + m.start(), f'{label} term "{m.group(1)}"')

    # Header lint (before the first subgoal): warnings only.
    header_end = offsets[heads[0][0]] if heads else len(text)
    header_start = offsets[first] + len(lines[first]) if lines else 0
    for rx, label in ((SUBJECTIVE_RE, "subjective"), (VAGUE_RE, "vague")):
        for m in rx.finditer(masked[header_start:header_end]):
            add("WARN", "header", header_start + m.start(), f'{label} term "{m.group(1)}"')

    # Done line.
    done_text = ""
    if done_line < 0:
        add("ERROR", "done", len(lines), 'no "Done when" / "DONE =" line', True)
    else:
        nxt = [h[0] for h in heads if h[0] > done_line] + [e for e in enders if e > done_line]
        stop = min(nxt) if nxt else len(lines)
        done_text = "\n".join(lines[done_line:stop])
        if not (re.search(r"G\d", done_text) or re.search(r"(?<![\w-])(all|every)(?![\w-])", done_text, re.IGNORECASE)):
            add("ERROR", "done", done_line + 1, "Done line must name the subgoals (e.g. G1-G5) or say all/every", True)
        if heads and done_line < heads[-1][0]:
            add("WARN", "done", done_line + 1, "Done line sits before the last subgoal", True)

    # Global checks.
    for m in PLACEHOLDER_RE.finditer(masked):
        add("ERROR", "placeholder", m.start(), f"unfilled placeholder {m.group(0)} (fill it or put a literal path in `code`)")
    for m in TODO_RE.finditer(masked):
        add("ERROR", "placeholder", m.start(), f'unfinished marker "{m.group(0)}"')
    for m in RELATIVE_RE.finditer(masked):
        add("WARN", "dates", m.start(), f'relative time "{m.group(1)}"; prefer an absolute date and time zone')
    if not re.search(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", text):
        add("WARN", "dates", 1, "no absolute date found (deadline or start date)", True)
    title = next((l for l in text.splitlines() if l.startswith("# GOAL:")), "")
    if re.search(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|\bby \d", title) \
            and not re.search(r"past (the |its |that )?deadline|keep(s)? going", text, re.IGNORECASE):
        add("WARN", "deadline", 1, 'the title has a deadline but no "Past the deadline: log the miss ... keep going '
            'until Done" line in Rules; a deadline is a target, never the end (21 Oct 2026)', True)
    # A past time read as the end fails the /goal at once: bob: zeta' goal, set again at 15:28:34
    # on 21 Oct 2026 with "until 2026-10-20 22:00" in its title and Done line, failed at 15:51:00.
    for what, seg, ln in (("title", title, 1), ("Done line", done_text, done_line + 1)):
        gone = past_dates(seg, now or datetime.now()) if seg and not re.search(r"\bpassed\b", seg, re.IGNORECASE) else []
        if gone:
            add("WARN", "deadline-past", ln, f'the {what} gives {gone[0]}, which has passed: the goal checker reads it as '
                f'part of the condition, and a Done line tied to a past time fails once an hour in it is lost (21 Oct 2026). Write "target {gone[0]}, passed; going on" '
                'in the title and keep past times out of the Done line', True)
    # A duty over every hour fails once a lid sleep loses one: bob: iota's goal, set again at 22:04
    # on 21 Oct 2026 with "every hour from 18:00 to 13:00", was changed at 22:06:47 to the awake hours.
    if re.search(r"\b(every|each) hour\b|\bhourly\b", done_text, re.IGNORECASE) and not re.search(r"\bawake\b", done_text, re.IGNORECASE):
        add("WARN", "done-hours", done_line + 1, 'the Done line needs every hour, so one hour lost to a sleep fails the goal '
            'and setting it again fails at once. Write "every hour the Mac was awake" and log asleep hours as misses (21 Oct 2026)', True)
    if "```" in body:
        add("WARN", "fence", 1, "goal contains ``` ; --fenced output uses a longer fence", True)
    if wiki_loop:
        header = text[:header_end]
        block = WIKI_BLOCK_RE.search(header)
        block_line = line_of(text, block.start()) if block else first + 1
        outside_loop = LOOP_CMD_RE.sub("/loop", header)
        for where, rx, name, fix in WIKI_LOOP:
            if not rx.search(outside_loop if where == "first" else header):
                add("ERROR", "wiki and skills", block_line, f"no {name}: {fix}", True)
        for new, old, msg in OLD_CADENCE:
            if old.search(header) and not new.search(header):
                add("WARN", "wiki and skills", block_line, msg, True)
        if "skills.md" not in header:
            add("WARN", "wiki and skills", block_line, "no `skills.md` before G1 (the map of each G to its skill, and the gaps)", True)
        if done_line >= 0 and "skills.md" not in "\n".join(lines[done_line:]):
            add("WARN", "done", done_line + 1, "Done line does not name `skills.md`", True)

    rep.issues.sort(key=lambda x: (x.level != "ERROR", x.line))
    rep.passed = not rep.errors
    return rep


def fenced(text: str) -> str:
    body = text.replace("\r\n", "\n").strip()
    longest = max((len(m.group(0)) for m in re.finditer(r"`+", body)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}markdown\n{body}\n{fence}"


def render(rep: Report) -> str:
    ids = ", ".join(s.id for s in rep.subgoals) or "none"
    out = [
        f"verify_goal: {rep.source}",
        f"  chars: {rep.chars:,} / under {rep.max_chars:,}",
        f"  subgoals: {ids}",
    ]
    if not rep.wiki_checked:
        out.append("  wiki and skills: check skipped (--no-wiki-loop)")
    for i in rep.issues:
        out.append(f"  {i.level:<5} line {i.line:<3} {i.where}: {i.message}")
    verdict = "PASS" if rep.passed else "FAIL"
    out.append(f"  {verdict} ({len(rep.errors)} errors, {len(rep.warnings)} warnings)")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest

SAMPLE_OK = """# GOAL: Ship a daily login streak in hello-saraswati by 2026-10-06

Dates AEST. Proof is made by the agent from the running game; the founders check nothing.

**Wiki and skills: before G1, then every 3 h; reframe every 3 h**
- First run `/llm-wiki` on login streaks; check existing skills; `skills.md` (proofs folder): skill per G, gaps.
- Gap = a step done ≥ 2× with no skill: propose a skill, or a sub-skill (mode + `references/` file in the skill it specializes); build or update skills only via `/plugin-dev:skill-development`.
- `/llm-wiki unsupervised: ingest this run's new findings, skip if none; update the skills and sub-skills they touch` every 3 h: a recurring `CronCreate` `m */3 * * *` (m not 0 or 30; not `/loop 3h`); `CronDelete` it at Done.
- `/reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix` every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends; `CronDelete` it at Done.

## G1: Streak data saves and survives a rejoin
- TO-DO: Add `LoginStreak` to `Types.PlayerData` and `PROFILE_TEMPLATE`.
- NOT TO-DO: No DataStore calls outside ProfileStore.
- PROOF: Playtest console log shows `streak=2` after a rejoin; `scripts/check.sh games/hello-saraswati` ends with `ALL CHECKS PASSED`.
- NOT-PROOF: The code compiles. A test with a mocked DataStore.

## G2: Reward popup shows on 3 device sizes
- TO-DO: Show the popup within 2 s of spawn.
- NOT TO-DO: No new fonts.
- PROOF: 3 playtest screenshots (phone, tablet, desktop) with the text "Day 2 streak, nice!" fully visible; none of the 3 clipped.
- NOT-PROOF: A screenshot of the Figma frame.

## Done when
G1 and G2 PROOFs exist and the agent opened each one; `skills.md` maps G1-G2; `git log -- llm-wiki/` shows this run's wiki commits.
"""


def _selftest() -> int:
    failures: list[str] = []
    count = [0]

    def expect(name: str, text: str, ok: bool, contains: str | None = None, max_chars: int = MAX_CHARS, wiki_loop: bool = True) -> None:
        count[0] += 1
        rep = verify(text, name, max_chars, wiki_loop)
        if rep.passed != ok:
            failures.append(f"{name}: expected {'PASS' if ok else 'FAIL'}\n{render(rep)}")
            return
        if contains and not any(contains in i.message for i in rep.issues):
            failures.append(f"{name}: expected an issue containing {contains!r}\n{render(rep)}")

    expect("ok", SAMPLE_OK, True)
    expect("quoted subjective word is ignored", SAMPLE_OK, True)
    expect("too long", SAMPLE_OK + "x" * 4000, False, "must be under")
    expect("limit is strict", SAMPLE_OK, False, "must be under", max_chars=len(SAMPLE_OK.strip()))
    expect("missing title", SAMPLE_OK.replace("# GOAL: ", "# Plan: "), False, "# GOAL:")
    expect("missing NOT-PROOF", SAMPLE_OK.replace("- NOT-PROOF: A screenshot of the Figma frame.\n", ""), False, "missing NOT-PROOF")
    expect("missing PROOF", re.sub(r"- PROOF: Playtest.*\n", "", SAMPLE_OK), False, "missing PROOF")
    expect("missing TO-DO", SAMPLE_OK.replace("- TO-DO: Show the popup within 2 s of spawn.\n", ""), False, "missing TO-DO")
    expect("subjective PROOF", SAMPLE_OK.replace("fully visible", "and it looks good"), False, "subjective")
    expect("vague PROOF", SAMPLE_OK.replace("with the text", "with some text like"), False, "vague")
    expect("subjective title", SAMPLE_OK.replace("# GOAL: Ship a daily", "# GOAL: Ship a polished daily"), False, "in title")
    expect("subjective heading", SAMPLE_OK.replace("## G1: Streak data saves", "## G1: Fast streak data saves"), False, "heading")
    expect("no artifact", SAMPLE_OK.replace(
        "- PROOF: Playtest console log shows `streak=2` after a rejoin; `scripts/check.sh games/hello-saraswati` ends with `ALL CHECKS PASSED`.",
        "- PROOF: The streak is saved correctly for 2 days."), False, "names no artifact")
    expect("not measurable", SAMPLE_OK.replace("## G1: Streak data saves and survives a rejoin", "## G1: Streak data survives a rejoin").replace(
        "- PROOF: Playtest console log shows `streak=2` after a rejoin; `scripts/check.sh games/hello-saraswati` ends with `ALL CHECKS PASSED`.",
        "- PROOF: Playtest console log shows the streak after a rejoin."), False, "not measurable")
    expect("gap in numbering", SAMPLE_OK.replace("## G2:", "## G3:"), False, "without gaps")
    expect("no done line", SAMPLE_OK.split("## Done when")[0], False, "Done")
    expect("done names nothing", SAMPLE_OK.split("## Done when")[0] + "## Done when\nWhen finished; `skills.md` is saved.\n", False, "name the subgoals")
    expect("placeholder", SAMPLE_OK.replace("Dates AEST.", "Dates AEST. Owner: <Name>."), False, "placeholder")
    expect("placeholder in code is fine", SAMPLE_OK.replace("Dates AEST.", "Dates AEST. Proofs go in `proofs/<G#>-<slug>.png`."), True)
    expect("TBD", SAMPLE_OK.replace("within 2 s", "within TBD s"), False, "unfinished")
    expect("inline markers", SAMPLE_OK.replace(
        "- PROOF: 3 playtest screenshots (phone, tablet, desktop) with the text \"Day 2 streak, nice!\" fully visible; none of the 3 clipped.\n- NOT-PROOF: A screenshot of the Figma frame.",
        "- PROOF: 3 playtest screenshots, each fully visible. NOT-PROOF: A Figma frame."), True)
    expect("NOT PROOF with a space", SAMPLE_OK.replace("- NOT-PROOF: A screenshot", "- NOT PROOF: A screenshot"), True)
    expect("plural markers", SAMPLE_OK.replace("- PROOF: 3 playtest", "- PROOFS: 3 playtest").replace("- NOT-PROOF: A screenshot", "- NOT PROOFS: A screenshot"), True)
    expect("no /llm-wiki", SAMPLE_OK.replace("First run `/llm-wiki` on", "First read the notes on"), False, "no `/bob knowledge` (or `/llm-wiki`)")
    expect("no skill-development", SAMPLE_OK.replace("`/plugin-dev:skill-development`", "`/skill-creator`"), False, "no `/plugin-dev:skill-development`")
    wiki_s = "- `/llm-wiki unsupervised: ingest this run's new findings, skip if none; update the skills and sub-skills they touch` every 3 h: a recurring `CronCreate` `m */3 * * *` (m not 0 or 30; not `/loop 3h`); `CronDelete` it at Done."
    expect("no 3-hour wiki loop", SAMPLE_OK.replace(" every 3 h: a recurring", ": a recurring"), False, "no `/bob knowledge` (or `/llm-wiki`) every 3 h")
    expect("loop runs something else", SAMPLE_OK.replace("- `/llm-wiki unsupervised", "- `/demo unsupervised"), False, "no `/bob knowledge` (or `/llm-wiki`) every 3 h")
    expect("older 10-min wiki loop passes with a warning", SAMPLE_OK.replace(wiki_s, "- `/loop 10m /llm-wiki unsupervised: ingest this run's new findings`; `CronDelete` it at Done."), True, "since 22 Oct 2026 it runs every 3 h")
    expect("30-min wiki loop fails", SAMPLE_OK.replace(wiki_s, "- `/loop 30m /llm-wiki unsupervised: ingest this run's new findings`; `CronDelete` it at Done."), False, "every 3 h before G1")
    expect("bob knowledge in place of llm-wiki", SAMPLE_OK.replace("/llm-wiki", "/bob knowledge"), True)
    new_line_s = '- `/reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix` every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends; `CronDelete` it at Done.'
    expect("no reframe loop", re.sub(r"- `/reframe the live.*\n", "", SAMPLE_OK), False, "no `/bob reframe` every 3 h")
    expect("reframe at 10 min", SAMPLE_OK.replace("every 3 h: run it once", "every 10 min: run it once"), False, "no `/bob reframe` every 3 h")
    expect("bob reframe in place of reframe", SAMPLE_OK.replace("`/reframe the live", "`/bob reframe the live"), True)
    expect("reframe as a one-off", SAMPLE_OK.replace(" every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends", ""), False, "no `/bob reframe` every 3 h")
    expect("older 45-min chain passes with a warning", SAMPLE_OK.replace(new_line_s, new_line_s.replace("3 h", "45 min")), True, "since 22 Oct 2026 it runs every 3 h")
    expect("older /loop 30m form still passes", SAMPLE_OK.replace(new_line_s, "- `/loop 30m /reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix`; `CronDelete` it at Done."), True, "since 22 Oct 2026 it runs every 3 h")
    expect("older form at 10m fails", SAMPLE_OK.replace(new_line_s, "- `/loop 10m /reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix`; `CronDelete` it at Done."), False, "no `/bob reframe` every 3 h")
    no_block = re.sub(r"\*\*Wiki and skills.*?\n\n", "", SAMPLE_OK, flags=re.S)
    expect("block missing", no_block, False, "no `/bob knowledge` (or `/llm-wiki`) every 3 h")
    expect("block dropped by the requester", no_block, True, wiki_loop=False)
    moved = no_block.replace("- TO-DO: Add `LoginStreak`", "- TO-DO: Run `/llm-wiki`, `/plugin-dev:skill-development` and `/loop 10m /llm-wiki ingest`. Add `LoginStreak`")
    expect("block moved into G1", moved, False, "before G1")
    expect("no skills.md is a warning", SAMPLE_OK.replace("`skills.md`", "`map.md`"), True, "skills.md")
    expect("deadline with no keep-going line is a warning", SAMPLE_OK, True, "Past the deadline")
    kept = SAMPLE_OK.replace("Dates AEST.", "Dates AEST. Past the deadline: log the miss and keep going until Done.")
    rep = verify(kept, "keep-going line", MAX_CHARS, True)
    count[0] += 1
    if any(i.where == "deadline" for i in rep.issues):
        failures.append("keep-going line: expected no deadline warning\n" + render(rep))
    later, early = datetime(2026, 10, 21, 16, 0), datetime(2026, 10, 1, 9, 0)
    for label, goal, when, want in (
            ("past title date warns", SAMPLE_OK, later, True),
            ("future title date is quiet", SAMPLE_OK, early, False),
            ("passed target form is quiet", SAMPLE_OK.replace("by 2026-10-06", "(target 2026-10-06, passed; going on)"), later, False)):
        count[0] += 1
        got = any(i.where == "deadline-past" for i in verify(goal, label, MAX_CHARS, True, now=when).issues)
        if got != want:
            failures.append(f"{label}: expected deadline-past warning {want}, got {got}")
    for label, done, want in (
            ("every hour with no awake warns", "G1 and G2 logs hold every hour from 2026-10-21 18:00 AEST;", True),
            ("every hour the Mac was awake is quiet", "G1 and G2 logs hold every hour the Mac was awake (asleep hours logged as misses);", False)):
        count[0] += 1
        goal = SAMPLE_OK.replace("G1 and G2 PROOFs exist and the agent opened each one;", done)
        got = any(i.where == "done-hours" for i in verify(goal, label, MAX_CHARS, True, now=early).issues)
        if got != want:
            failures.append(f"{label}: expected done-hours warning {want}, got {got}")
    expect("warn only on TO-DO subjective", SAMPLE_OK.replace("Show the popup within 2 s", "Show a clean popup within 2 s"), True)

    f = fenced("# GOAL: x\n```bash\nls\n```\n")
    if not f.startswith("````markdown\n") or not f.endswith("\n````"):
        failures.append("fence: expected a 4-backtick fence around text containing ```")
    if not fenced(SAMPLE_OK).startswith("```markdown\n"):
        failures.append("fence: expected a 3-backtick fence by default")

    examples = sorted((Path(__file__).resolve().parent.parent / "references" / "examples").glob("*.md"))
    for ex in examples:
        rep = verify(ex.read_text(encoding="utf-8"), ex.name)
        if not rep.passed:
            failures.append(f"example {ex.name} fails:\n{render(rep)}")

    if failures:
        print("SELFTEST FAILED\n" + "\n\n".join(failures))
        return 1
    print(f"selftest: {count[0]} cases and {len(examples)} bundled examples checked")
    print("ALL SELFTESTS PASSED")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify a GOAL file is objective, measurable, provable and under the character limit.")
    ap.add_argument("path", nargs="?", help="GOAL file, or - for stdin")
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS, help="the goal must be under this many characters (default 4000)")
    ap.add_argument("--fenced", action="store_true", help="on PASS, print the goal in a code fence after the report")
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    ap.add_argument("--no-wiki-loop", action="store_true", help="skip the Wiki and skills check (only when the requester dropped the block)")
    ap.add_argument("--selftest", action="store_true", help="run built-in tests and check the bundled examples")
    args = ap.parse_args(argv)

    if args.selftest:
        return _selftest()
    if not args.path:
        ap.print_usage(sys.stderr)
        return 2
    if args.path == "-":
        text, source = sys.stdin.read(), "<stdin>"
    else:
        p = Path(args.path)
        if not p.is_file():
            print(f"verify_goal: no such file: {p}", file=sys.stderr)
            return 2
        text, source = p.read_text(encoding="utf-8"), str(p)

    rep = verify(text, source, args.max_chars, not args.no_wiki_loop)
    if args.json:
        data = asdict(rep)
        data["errors"] = len(rep.errors)
        data["warnings"] = len(rep.warnings)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(render(rep))
        if args.fenced and rep.passed:
            print()
            print(fenced(text))
    return 0 if rep.passed else 1


if __name__ == "__main__":
    sys.exit(main())
