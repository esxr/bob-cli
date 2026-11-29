#!/usr/bin/env python3
"""ste_lint.py — a deterministic linter for ASD-STE100 (Simplified Technical English).

Finds STE rule violations in Markdown or plain-text documents. Designed to run
before AND after an LLM rewrite, so a Claude Code skill can measure whether a
draft actually got closer to STE compliance.

Standard library only — no third-party dependencies, no network, no
randomness. Safe to run under any system `python3`.

Usage:
    ste_lint.py <file> [<file> ...]     Lint one or more files, human-readable report.
    ste_lint.py -                       Read a single document from stdin.
    ste_lint.py --json <file> ...       Emit findings as a JSON array instead.

Exit status:
    0   no error-severity findings (there may still be warnings/info)
    1   at least one error-severity finding, or a file could not be read

Rules implemented (see the CHECK FUNCTIONS section below for details):
    sentence-length             sentence exceeds STE's 20/25-word limits
    paragraph-length            paragraph has more than 6 sentences
    dash-punctuation            em dash / en dash used as prose punctuation
    passive-voice                be-verb + past participle (heuristic)
    gerund                       "-ing" word used outside a Technical Name
    contraction                   don't / can't / it's / ...
    not-approved-word            word/phrase not on the STE approved list
    coordinated-instructions     "and then" / multi-clause "and" runs

The following spans are treated as verbatim and never linted (they are
masked with spaces of the same length/line-shape before any check runs, so
line numbers stay accurate for everything around them):
    - fenced code blocks (``` or ~~~)
    - inline code (`...`)
    - math: $...$, $$...$$, \\(...\\), \\[...\\], and any token containing
      the Unicode MINUS SIGN (U+2212) — which must NEVER be confused with an
      en/em dash.
    - URLs (http://, https://, www.)
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# =====================================================================
# Module constants — tune these here. Kept small, explicit, and labeled
# so the STE skill (or a future maintainer) can adjust them without
# reading the check logic.
# =====================================================================

#: Be-verbs used by the passive-voice heuristic (check 4).
BE_VERBS = {"am", "is", "are", "was", "were", "be", "been", "being"}

#: Common irregular past participles that do not end in "-ed", used by the
#: passive-voice heuristic (check 4) alongside the regular "-ed" test.
IRREGULAR_PAST_PARTICIPLES = {
    "done", "made", "taken", "given", "seen", "known", "written", "built",
    "held", "set", "put", "sent", "kept", "found", "shown", "used",
}

#: Words that end in "-ing" but are NOT present-participle/gerund verb forms,
#: so the gerund check (check 5) must not flag them. Kept intentionally
#: small and conservative per the skill spec: prefer a few false negatives
#: (an allowed word that is occasionally used as a real gerund) over spam
#: (flagging ordinary nouns like "morning" or "spring" constantly).
#:
#: NB: plurals such as "things"/"kings"/"strings" never need an entry here:
#: the gerund regex requires the match to *end* in "ing" at a word boundary,
#: so a trailing "s" (as in "things") already keeps it out of matches.
GERUND_ALLOWLIST = {
    "thing", "ceiling", "morning", "evening", "spring", "string", "ring",
    "king", "during", "wing",
    # "thing" compounds: unambiguously nouns/pronouns, never verbs.
    "nothing", "something", "anything", "everything",
}

#: Common English contractions (check 6). Not exhaustive, but covers the
#: spec's explicit examples plus the other everyday ones. Matched
#: case-insensitively with either a straight (') or curly (’) apostrophe.
CONTRACTIONS = {
    "don't", "doesn't", "didn't",
    "can't", "won't", "wouldn't", "shouldn't", "couldn't",
    "isn't", "aren't", "wasn't", "weren't",
    "haven't", "hasn't", "hadn't", "mustn't",
    "it's", "that's", "there's", "here's", "what's", "who's", "let's",
    "i'm", "you're", "we're", "they're", "he's", "she's",
    "i've", "you've", "we've", "they've",
    "i'll", "you'll", "we'll", "they'll", "he'll", "she'll", "it'll",
    "i'd", "you'd", "we'd", "they'd", "he'd", "she'd",
}

#: Sentence-length thresholds (check 1), per ASD-STE100.
SENTENCE_WARN_WORDS = 20   # procedural sentence limit
SENTENCE_ERROR_WORDS = 25  # descriptive sentence limit

#: Paragraph-length threshold (check 2).
PARAGRAPH_MAX_SENTENCES = 6

#: The three dash-like characters this linter cares about. Only the first
#: two are ever flagged; U+2212 is math and must be preserved untouched.
EM_DASH = "—"
EN_DASH = "–"
MINUS_SIGN = "−"  # NEVER flag this one.

#: Where the not-approved word list lives, relative to this script.
WORD_LIST_REL_PATH = Path("data") / "ste_words.json"

Severity = str  # "error" | "warning" | "info"


@dataclass
class Finding:
    """One rule violation found in one file."""
    file: str
    line: int
    column: int
    rule: str
    severity: Severity
    message: str
    snippet: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


# =====================================================================
# Region masking — strip fenced/inline code, math, URLs, and any
# U+2212-bearing token *before* any prose check runs. Matches are
# replaced with spaces of the same length (newlines preserved) so line
# numbers and columns for everything else stay accurate.
# =====================================================================

_FENCE_RE = re.compile(
    r"(?P<fence>`{3,}|~{3,})[^\n]*\n.*?\n[ \t]*(?P=fence)[^\n]*",
    re.DOTALL,
)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_DISPLAY_MATH_DOLLAR_RE = re.compile(r"\$\$.*?\$\$", re.DOTALL)
_INLINE_MATH_DOLLAR_RE = re.compile(r"\$(?!\$)[^\n$]+\$")
_INLINE_MATH_PAREN_RE = re.compile(r"\\\(.*?\\\)", re.DOTALL)
_DISPLAY_MATH_BRACKET_RE = re.compile(r"\\\[.*?\\\]", re.DOTALL)
_MINUS_TOKEN_RE = re.compile(r"\S*" + MINUS_SIGN + r"\S*")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)

# Order matters: fences before inline code (so ``` isn't seen as inline-code
# backticks), $$ before $ (so display math isn't split into two inline
# matches), then the minus-sign safety net, then URLs.
_MASK_PATTERNS: Tuple[re.Pattern, ...] = (
    _FENCE_RE,
    _INLINE_CODE_RE,
    _DISPLAY_MATH_DOLLAR_RE,
    _INLINE_MATH_DOLLAR_RE,
    _INLINE_MATH_PAREN_RE,
    _DISPLAY_MATH_BRACKET_RE,
    _MINUS_TOKEN_RE,
    _URL_RE,
)


def _blank(match: "re.Match[str]") -> str:
    """Replace a match with spaces, keeping any embedded newlines intact."""
    return "".join(c if c == "\n" else " " for c in match.group())


def mask_protected_regions(text: str) -> str:
    """Return `text` with all skip-regions replaced by same-shaped whitespace."""
    masked = text
    for pattern in _MASK_PATTERNS:
        masked = pattern.sub(_blank, masked)
    return masked


# =====================================================================
# Line/column bookkeeping
# =====================================================================

def compute_line_starts(text: str) -> List[int]:
    """Return the character offset of the start of each line (1-indexed lines)."""
    starts = [0]
    for m in re.finditer("\n", text):
        starts.append(m.end())
    return starts


def offset_to_line_col(line_starts: List[int], offset: int) -> Tuple[int, int]:
    """Convert an absolute character offset into a (1-indexed line, column)."""
    idx = max(0, bisect.bisect_right(line_starts, offset) - 1)
    return idx + 1, offset - line_starts[idx] + 1


def snippet(text: str, limit: int = 80) -> str:
    """Collapse whitespace and truncate for a readable one-line snippet."""
    collapsed = " ".join(text.split())
    if len(collapsed) > limit:
        return collapsed[: limit - 3].rstrip() + "..."
    return collapsed


def make_finding(
    filename: str,
    offset: int,
    line_starts: List[int],
    rule: str,
    severity: Severity,
    message: str,
    snippet_text: str,
) -> Finding:
    line, col = offset_to_line_col(line_starts, offset)
    return Finding(
        file=filename, line=line, column=col, rule=rule,
        severity=severity, message=message, snippet=snippet_text,
    )


# =====================================================================
# Paragraph / sentence segmentation (shared by checks 1, 2, and 8)
# =====================================================================

def extract_paragraphs(masked_text: str) -> List[Tuple[int, int]]:
    """Return (start, end) offsets for each paragraph: a run of consecutive
    non-blank lines. A line that is blank *after masking* (e.g. one that was
    entirely inside a fenced code block) does not start or extend a
    paragraph, so protected regions never leak into prose checks."""
    paragraphs = []
    offset = 0
    cur_start: Optional[int] = None
    cur_end = 0
    for line in masked_text.split("\n"):
        line_len = len(line)
        if line.strip():
            if cur_start is None:
                cur_start = offset
            cur_end = offset + line_len
        else:
            if cur_start is not None:
                paragraphs.append((cur_start, cur_end))
                cur_start = None
        offset += line_len + 1
    if cur_start is not None:
        paragraphs.append((cur_start, cur_end))
    return paragraphs


#: Sentence-ending punctuation, but not a "." sitting between two digits
#: (so "3.5 meters" is not split mid-number). After a digit, the mark ends a
#: sentence only when a capital letter follows ("iOS 27.0.1. The ..."), and
#: split_sentences skips a list marker ("1. Do this").
_TERMINAL_PUNCT_RE = re.compile(r"(?<!\d)[.!?]+(?!\d)|(?<=\d)[.!?]+(?=\s+[A-Z])")
#: A list or heading number at a line or sentence start, before its "."
#: ("1", "## 4", "> 2.1"): not a sentence end.
_MARKER_RE = re.compile(r"\s*(?:[#>*+-]+\s*)*\d+(?:\.\d+)*")


def split_sentences(masked_text: str, para_start: int, para_end: int) -> List[Tuple[int, int, str]]:
    """Split one paragraph's span into sentences.

    Returns (abs_start, abs_end, sentence_text) tuples with offsets back into
    `masked_text`. Internal newlines are folded to spaces (same length, so
    offsets do not shift) so a sentence wrapped across lines is still one
    sentence.
    """
    seg = masked_text[para_start:para_end]
    flat = seg.replace("\n", " ")
    sentences = []
    start = 0
    for m in _TERMINAL_PUNCT_RE.finditer(flat):
        if flat[m.start() - 1].isdigit():
            line_start = seg.rfind("\n", 0, m.start()) + 1
            if (_MARKER_RE.fullmatch(seg[line_start:m.start()])
                    or _MARKER_RE.fullmatch(flat[start:m.start()])):
                continue
        end = m.end()
        while end < len(flat) and flat[end] in "\"')]":
            end += 1
        piece = flat[start:end]
        if piece.strip():
            sentences.append((para_start + start, para_start + end, piece))
        start = end
    if start < len(flat) and flat[start:].strip():
        sentences.append((para_start + start, para_start + len(flat), flat[start:]))
    return sentences


_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def count_words(s: str) -> int:
    return len(_WORD_RE.findall(s))


# =====================================================================
# CHECK 1 — sentence length
# =====================================================================

def check_sentence_length(
    masked_text: str, filename: str, line_starts: List[int],
    paragraphs: List[Tuple[int, int]],
) -> List[Finding]:
    findings = []
    for p_start, p_end in paragraphs:
        for s_start, _s_end, s_text in split_sentences(masked_text, p_start, p_end):
            n = count_words(s_text)
            if n > SENTENCE_ERROR_WORDS:
                severity, msg = "error", (
                    f"sentence has {n} words; exceeds STE descriptive limit of 25 words"
                )
            elif n > SENTENCE_WARN_WORDS:
                severity, msg = "warning", (
                    f"sentence has {n} words; exceeds STE procedural limit of 20 words"
                )
            else:
                continue
            findings.append(make_finding(
                filename, s_start, line_starts, "sentence-length", severity, msg, snippet(s_text),
            ))
    return findings


# =====================================================================
# CHECK 2 — paragraph length
# =====================================================================

def check_paragraph_length(
    masked_text: str, filename: str, line_starts: List[int],
    paragraphs: List[Tuple[int, int]],
) -> List[Finding]:
    findings = []
    for p_start, p_end in paragraphs:
        n = len(split_sentences(masked_text, p_start, p_end))
        if n > PARAGRAPH_MAX_SENTENCES:
            msg = (
                f"paragraph has {n} sentences; exceeds STE guideline of "
                f"{PARAGRAPH_MAX_SENTENCES} sentences per paragraph"
            )
            findings.append(make_finding(
                filename, p_start, line_starts, "paragraph-length", "warning", msg,
                snippet(masked_text[p_start:p_end]),
            ))
    return findings


# =====================================================================
# CHECK 3 — dashes (em/en dash only; U+2212 minus sign is never flagged)
# =====================================================================

_DASH_RE = re.compile(f"[{EM_DASH}{EN_DASH}]")


def check_dashes(masked_text: str, filename: str, line_starts: List[int]) -> List[Finding]:
    findings = []
    for m in _DASH_RE.finditer(masked_text):
        if m.group() == MINUS_SIGN:
            continue  # unreachable in practice (different code point); kept as an explicit guard
        ctx_start = max(0, m.start() - 20)
        ctx_end = min(len(masked_text), m.end() + 20)
        findings.append(make_finding(
            filename, m.start(), line_starts, "dash-punctuation", "warning",
            "STE does not use em/en dashes",
            snippet(masked_text[ctx_start:ctx_end]),
        ))
    return findings


# =====================================================================
# CHECK 4 — passive voice (heuristic)
# =====================================================================

_WORD_TOKEN_RE = re.compile(r"[A-Za-z']+")


def _is_past_participle(word_lower: str) -> bool:
    return word_lower in IRREGULAR_PAST_PARTICIPLES or (
        word_lower.endswith("ed") and len(word_lower) > 2
    )


def check_passive_voice(masked_text: str, filename: str, line_starts: List[int]) -> List[Finding]:
    tokens = [(m.group().lower(), m.start(), m.end()) for m in _WORD_TOKEN_RE.finditer(masked_text)]
    findings = []
    consumed = set()
    for i, (word, start, _end) in enumerate(tokens):
        if word not in BE_VERBS:
            continue
        for j in (i + 1, i + 2):
            if j >= len(tokens) or j in consumed:
                continue
            cand_word, _cand_start, cand_end = tokens[j]
            if _is_past_participle(cand_word):
                consumed.add(j)
                findings.append(make_finding(
                    filename, start, line_starts, "passive-voice", "warning",
                    "possible passive voice — prefer active voice",
                    snippet(masked_text[start:cand_end]),
                ))
                break
    return findings


# =====================================================================
# CHECK 5 — gerund / present participle
# =====================================================================

_GERUND_RE = re.compile(r"\b[A-Za-z]+ing\b")


def check_gerunds(masked_text: str, filename: str, line_starts: List[int]) -> List[Finding]:
    findings = []
    for m in _GERUND_RE.finditer(masked_text):
        if m.group().lower() in GERUND_ALLOWLIST:
            continue
        findings.append(make_finding(
            filename, m.start(), line_starts, "gerund", "warning",
            "avoid -ing forms; STE allows them only in Technical Names",
            snippet(m.group()),
        ))
    return findings


# =====================================================================
# CHECK 6 — contractions
# =====================================================================

def _build_contraction_pattern() -> re.Pattern:
    alts = [w.replace("'", "['’]") for w in sorted(CONTRACTIONS, key=len, reverse=True)]
    return re.compile(r"\b(?:" + "|".join(alts) + r")\b", re.IGNORECASE)


_CONTRACTION_RE = _build_contraction_pattern()

#: The no-apostrophe error (the owner, 8 Oct 14:27) was withdrawn the same day (about 17:00 local):
#: STE is only a loose guide for posts and transcripts. Possessives are fine; contractions stay a warning.


def check_contractions(masked_text: str, filename: str, line_starts: List[int]) -> List[Finding]:
    findings = []
    for m in _CONTRACTION_RE.finditer(masked_text):
        findings.append(make_finding(
            filename, m.start(), line_starts, "contraction", "warning",
            f'contraction "{m.group()}" — write the full form',
            snippet(m.group()),
        ))
    return findings


# =====================================================================
# CHECK 7 — not-approved words (loaded from data/ste_words.json)
# =====================================================================

def load_word_list(script_dir: Path) -> List[dict]:
    """Load `not_approved` entries from data/ste_words.json.

    Tolerant by design: a missing file, invalid JSON, or unexpected shape
    all fall back to an empty list rather than raising, per the word-list
    contract (a parallel process owns that file and may not have written it
    yet).
    """
    path = script_dir / WORD_LIST_REL_PATH
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return []
    if not isinstance(data, dict):
        return []
    entries = data.get("not_approved", [])
    if not isinstance(entries, list):
        return []
    return [e for e in entries if isinstance(e, dict)]


NotApprovedMatcher = Tuple[Optional[re.Pattern], Dict[str, dict]]


def build_not_approved_matcher(entries: List[dict]) -> NotApprovedMatcher:
    """Compile one alternation regex over every not-approved word/phrase.

    Supports entries shaped as {"word": "commence", ...} (single word) or
    a multi-word string in "word" (e.g. "in order to") — either way it is
    matched as whole words across one-or-more spaces. A "phrase" key is
    accepted as a synonym for "word" for schema flexibility.
    """
    lookup: Dict[str, dict] = {}
    terms: List[str] = []
    for entry in entries:
        term = entry.get("word") or entry.get("phrase")
        if not term or not isinstance(term, str):
            continue
        key = " ".join(term.lower().split())
        if not key:
            continue
        lookup[key] = entry
        terms.append(term)
    if not terms:
        return None, {}
    terms.sort(key=len, reverse=True)
    alt_patterns = []
    for term in terms:
        escaped = re.escape(term)
        escaped = escaped.replace(r"\ ", r"\s+").replace(" ", r"\s+")
        alt_patterns.append(escaped)
    pattern = re.compile(r"\b(?:" + "|".join(alt_patterns) + r")\b", re.IGNORECASE)
    return pattern, lookup


def check_not_approved_words(
    masked_text: str, filename: str, line_starts: List[int], matcher: NotApprovedMatcher,
) -> List[Finding]:
    pattern, lookup = matcher
    if pattern is None:
        return []
    findings = []
    for m in pattern.finditer(masked_text):
        key = " ".join(m.group().lower().split())
        entry = lookup.get(key)
        if entry is None:
            continue
        approved = entry.get("approved") or []
        if isinstance(approved, str):
            approved = [approved]
        if approved:
            msg = f'not-approved word "{m.group()}" — use {", ".join(approved)} instead'
        else:
            msg = f'not-approved word "{m.group()}"'
        findings.append(make_finding(
            filename, m.start(), line_starts, "not-approved-word", "error", msg, snippet(m.group()),
        ))
    return findings


# =====================================================================
# CHECK 8 — coordinated instructions
# =====================================================================

_AND_THEN_RE = re.compile(r"\band then\b", re.IGNORECASE)
_AND_RE = re.compile(r"\band\b", re.IGNORECASE)


def check_coordinated_instructions(
    masked_text: str, filename: str, line_starts: List[int],
    paragraphs: List[Tuple[int, int]],
) -> List[Finding]:
    findings = []
    for p_start, p_end in paragraphs:
        for s_start, _s_end, s_text in split_sentences(masked_text, p_start, p_end):
            if _AND_THEN_RE.search(s_text):
                reason = '"and then" joins two steps'
            elif len(_AND_RE.findall(s_text)) >= 2:
                reason = 'multiple clauses joined by "and"'
            else:
                continue
            msg = f"procedures: one instruction per sentence ({reason})"
            findings.append(make_finding(
                filename, s_start, line_starts, "coordinated-instructions", "info", msg, snippet(s_text),
            ))
    return findings


# =====================================================================
# Orchestration
# =====================================================================

def lint_text(text: str, filename: str, matcher: NotApprovedMatcher) -> List[Finding]:
    """Run every check against one document's text and return sorted findings."""
    masked = mask_protected_regions(text)
    line_starts = compute_line_starts(masked)
    paragraphs = extract_paragraphs(masked)

    findings: List[Finding] = []
    findings += check_sentence_length(masked, filename, line_starts, paragraphs)
    findings += check_paragraph_length(masked, filename, line_starts, paragraphs)
    findings += check_dashes(masked, filename, line_starts)
    findings += check_passive_voice(masked, filename, line_starts)
    findings += check_gerunds(masked, filename, line_starts)
    findings += check_contractions(masked, filename, line_starts)
    findings += check_not_approved_words(masked, filename, line_starts, matcher)
    findings += check_coordinated_instructions(masked, filename, line_starts, paragraphs)

    findings.sort(key=lambda f: (f.line, f.column, f.rule))
    return findings


# =====================================================================
# CLI
# =====================================================================

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ste_lint.py",
        description="Deterministic linter for ASD-STE100 (Simplified Technical English).",
        epilog=(
            "Rules: sentence-length, paragraph-length, dash-punctuation, "
            "passive-voice, gerund, contraction, not-approved-word, "
            "coordinated-instructions."
        ),
    )
    parser.add_argument(
        "files", nargs="+", metavar="FILE",
        help="Markdown/text file(s) to lint. Use - to read one document from stdin.",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Emit findings as a JSON array instead of a human-readable report.",
    )
    return parser


def read_source(path_arg: str) -> Tuple[str, str]:
    """Return (label, text) for one CLI file argument, '-' meaning stdin."""
    if path_arg == "-":
        return "<stdin>", sys.stdin.read()
    with open(path_arg, "r", encoding="utf-8", errors="replace") as f:
        return path_arg, f.read()


def print_human_report(findings: List[Finding], num_files: int) -> None:
    for f in findings:
        print(f"{f.file}:{f.line}: [{f.severity.upper()}] {f.rule} — {f.message}")
    n_error = sum(1 for f in findings if f.severity == "error")
    n_warning = sum(1 for f in findings if f.severity == "warning")
    n_info = sum(1 for f in findings if f.severity == "info")
    print(
        f"\n{len(findings)} finding(s) across {num_files} file(s): "
        f"{n_error} error(s), {n_warning} warning(s), {n_info} info(s)"
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    script_dir = Path(__file__).resolve().parent
    word_entries = load_word_list(script_dir)
    matcher = build_not_approved_matcher(word_entries)

    all_findings: List[Finding] = []
    had_io_error = False
    for path_arg in args.files:
        try:
            label, text = read_source(path_arg)
        except OSError as exc:
            print(f"{path_arg}: error: {exc}", file=sys.stderr)
            had_io_error = True
            continue
        all_findings.extend(lint_text(text, label, matcher))

    if args.json:
        print(json.dumps([f.to_dict() for f in all_findings], indent=2))
    else:
        print_human_report(all_findings, len(args.files))

    has_error = any(f.severity == "error" for f in all_findings)
    return 1 if (has_error or had_io_error) else 0


if __name__ == "__main__":
    sys.exit(main())
