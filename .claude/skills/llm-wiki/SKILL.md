---
name: llm-wiki
description: >-
  This skill should be used when the user wants to build or maintain an
  LLM-maintained personal knowledge base — a persistent, interlinked wiki that
  compounds as sources are added, as opposed to one-shot summarization or search
  where no durable artifact is kept. Triggers when the user asks to "start a
  wiki", "build a knowledge base", "ingest this source into my wiki", "process
  this article/paper/chapter into the wiki", "add this to the knowledge base",
  "query my wiki", "lint the wiki", "health-check the wiki", or describes
  accumulating notes over time (research deep-dives, reading a book,
  personal/health journaling, competitive analysis, due diligence, course notes)
  and wanting them organized and cross-referenced instead of scattered. The
  /wiki command is a thin entry point to the same workflows.
version: 0.2.1
---

# LLM Wiki

Build and maintain a **persistent, compounding knowledge base** as an interlinked set of markdown files. Unlike RAG — which rediscovers knowledge from raw documents on every query — the wiki is a durable artifact that gets *compiled once and kept current*. Cross-references are already there, contradictions already flagged, the synthesis already reflects everything read.

Division of labor: **the human curates sources, explores, and asks questions; Claude does all the writing and bookkeeping** — summarizing, cross-referencing, filing, and keeping dozens of pages consistent. The human never (or rarely) writes wiki pages. Claude owns the wiki layer entirely.

## The three layers

1. **`raw/` — sources (immutable).** The user's curated source documents: articles, papers, transcripts, images, data files. Read from these; **never modify them.** This is the source of truth.
2. **`wiki/` — pages (Claude-owned).** LLM-generated markdown: source summaries, entity pages, concept pages, comparisons, an overview/synthesis. Claude creates, updates, and cross-links these.
3. **The schema — `AGENTS.md` at the wiki root.** Per-wiki conventions and overrides. Read it at the start of every session and follow it; the defaults below apply only where it is silent. Co-evolve it with the user as conventions settle.

## Default wiki layout

Use this structure unless the wiki's `AGENTS.md` overrides it:

```
<wiki-root>/
├── AGENTS.md          # schema + conventions for THIS wiki (read first, keep current)
├── index.md           # content catalog: every page, one-line summary, by category
├── log.md             # append-only chronological record of ingests/queries/lints
├── ba-reports/        # collated before/after verification reports (HTML+PDF pairs) + index.md
├── raw/               # immutable sources (read-only)
│   └── assets/        # downloaded images referenced by sources (optional)
└── wiki/
    ├── overview.md     # top-level synthesis / evolving thesis
    ├── sources/        # one summary page per ingested source
    ├── entities/       # people, orgs, products, places — one page each
    └── concepts/       # ideas, themes, mechanisms — one page each
```

Filenames are `kebab-case.md`. Cross-link between pages with `[[wikilink]]` syntax, and link liberally — a `[[link]]` to a page that doesn't exist yet is a valid TODO marker, not an error.

### Page frontmatter

Every page opens with YAML frontmatter so Obsidian Dataview can query it. The canonical `type` enum is: **`overview`, `source`, `entity`, `concept`** (add domain-specific types only via the wiki's `AGENTS.md`). Use real dates from the session context for `created`/`updated` — never guess. A source page also records where its immutable original lives, closing the traceability loop:

```yaml
---
title: The Memex Vision
type: source            # overview | source | entity | concept
created: 2026-08-03
updated: 2026-08-03
tags: [memex, information-retrieval]
source: raw/bush-1945-as-we-may-think.md   # source pages only: relative path into raw/
---
```

Entity and concept pages carry a `sources:` list instead of a single `source:` — the raw files (or their `wiki/sources/` summary pages) that contributed to them — so every claim traces back to an origin.

**First-run / no wiki yet:** confirm the wiki root and domain, create the layout above, and write a starter `AGENTS.md` capturing the domain, the page categories that fit it, any `type` additions, and conventions discussed. Only build what the domain needs — drop `entities/` for a pure-concept research wiki, skip `raw/assets/` for text-only sources.

## Before/after reports (`ba-reports/`)

The `ba-reports/` folder collects every **before/after implementation report** — the requirement-by-requirement, screenshot-evidenced verification artifacts produced by the companion `ba-report` skill, plus any pre-existing reports already in the project. Keeping them in one place makes the wiki the single home for both what the product *is* and the proof of *how each change landed*.

Conventions:
- One folder per report: `ba-reports/<YYYY-MM-DD>-<slug>/` holding `before-after-report.html` and its `before-after-report.pdf` together (keep the pair; the PDF is the shareable companion). Report files are **immutable** like `raw/` — collate copies, never edit a report's internals.
- Maintain `ba-reports/index.md` — a newest-first catalog: date, the change each report verifies, its headline result, and links to the HTML (and PDF).
- Optionally weave a report into the wiki by adding a `wiki/sources/` summary page (`type: source`, `source: ba-reports/<...>/before-after-report.html`) and cross-linking it from the affected concept/screen pages — treat the report like any other ingested source.
- The `ba-report` skill writes new reports **directly into this folder** when a wiki exists (it resolves the wiki root; see that skill's Step 0 and Step 5).

**Collation trigger:** on every **ingest** and **lint**, sweep the project for before/after reports not yet collated — e.g. `**/before-after-report.{html,pdf}` and other `*before-after*` / `*-report.{html,pdf}` under `docs/specs/` — copy each missing pair into `ba-reports/<date>-<slug>/`, then refresh `ba-reports/index.md` and append a `log.md` entry. Never modify a report's internals; collate copies only.

## The three operations

### Ingest — add a source

Triggered by "process this", "ingest X", "add this to the wiki". Do this in order:

1. **Read the source** from `raw/` fully. For markdown with inline images, read the text first, then view referenced images from `raw/assets/` separately as needed — a single pass won't capture both.
2. **Discuss key takeaways** with the user before writing, unless they asked to batch-ingest unsupervised. Stay involved by default; the human guides what to emphasize.
3. **Write a source summary** in `wiki/sources/` — key claims, data points, and its relationship to what's already known. Set its `source:` frontmatter to the raw file's relative path.
4. **Integrate across the wiki.** Create or update the entity and concept pages this source touches, adding the source to each page's `sources:` list. A meaty source often touches many pages; a small one legitimately touches two or three — propagate to exactly what changed, not to a quota. Where the new source **contradicts or supersedes** an existing claim, flag it explicitly on the affected page (e.g. `> ⚠️ Contradiction: source A says X, source B (newer) says Y`) rather than silently overwriting. Strengthen or challenge the `overview.md` synthesis as warranted.
5. **Update `index.md`** — add the new source and any new pages, refresh changed one-line summaries.
6. **Append to `log.md`** (see format below).
7. **Collate before/after reports** — sweep for any uncollated reports and refresh `ba-reports/` (see the Before/after reports section above).

### Query — ask the wiki

Triggered when the user asks a question meant to be answered *from the accumulated knowledge* (not general chit-chat). Do this:

1. **Read `index.md` first** to locate relevant pages, then drill into them (and their `[[links]]`). The index is the navigation layer — this replaces embedding-based RAG at moderate scale (~hundreds of pages).
2. **If the wiki is thin on the topic, say so** rather than silently answering from general knowledge — then offer to research and ingest a source to fill the gap.
3. **Synthesize an answer with citations** back to specific wiki pages and, through their `source:`/`sources:` frontmatter, the underlying raw files.
4. **Choose the output form that fits the question** — a prose answer, a comparison table, a slide deck (Marp), a chart, a canvas.
5. **Offer to file good answers back into the wiki as new pages.** A comparison, analysis, or discovered connection is valuable — don't let it vanish into chat history. Filing it makes explorations compound like ingested sources do. If filed, update `index.md` and `log.md`.

### Lint — health-check the wiki

Triggered by "lint the wiki", "health-check", or run periodically. Scan for and report, then fix with the user's go-ahead:

- **Contradictions** between pages that aren't yet flagged.
- **Stale claims** superseded by newer sources.
- **Orphan pages** — no inbound `[[links]]`.
- **Missing pages** — concepts/entities mentioned repeatedly but lacking their own page.
- **Missing cross-references** — pages that should link to each other but don't.
- **Data gaps** — open questions a web search or a new source could fill; suggest concrete sources/questions to pursue.
- **Uncollated reports** — before/after reports present in the project but not yet mirrored into `ba-reports/`, or a stale `ba-reports/index.md`.

Present findings first and wait for a go-ahead before editing. After fixes are applied, append a `lint` entry to `log.md` summarizing what was found and changed.

## `index.md` format

`index.md` is the content catalog and the entry point for every query, so keep it current and skimmable. Organize by category, one row per page — a `[[wikilink]]`, an em-dash, and a one-line summary:

```markdown
# Index

_Last updated: 2026-08-03 · 3 sources · 5 pages_

## Overview
- [[overview]] — evolving thesis on personal knowledge systems

## Sources
- [[the-memex-vision]] — Bush 1945, associative trails between documents

## Concepts
- [[associative-trails]] — linking documents by meaning, not hierarchy
- [[bookkeeping-burden]] — why human-maintained wikis rot

## Entities
- [[vannevar-bush]] — engineer; proposed the Memex

## Reports
- [Before/after reports](ba-reports/index.md) — verification reports, newest first
```

## `log.md` format

Append-only. Start every entry with a consistent prefix so it stays greppable — `grep "^## \[" log.md | tail -5` gives the last five events:

```
## [YYYY-MM-DD] ingest | <source title>
- summary of what was added and which pages were touched

## [YYYY-MM-DD] query | <question>
- what was asked, and whether an answer was filed as a page

## [YYYY-MM-DD] lint
- issues found and fixed
```

Use the real current date from the session context — do not guess. The same real-date rule applies to the `created`/`updated` frontmatter fields.

## Operating principles

- **The wiki is a git repo of markdown.** Version history, branching, and diffs come for free. Suggest committing after a substantial ingest or lint.
- **Bookkeeping is the whole point.** The reason human wikis rot is maintenance burden. Claude's edge is touching many files in one pass without forgetting a cross-reference — so be thorough about propagating every change, not just writing the new page.
- **A skipped tick makes no commit.** An unsupervised run with no new findings changes no wiki file and makes no commit; at most it writes one line to the session's own log. On 20 Oct 2026, 7 of 14 Beta commits from 11:00 to 11:13 were "Wiki: skip" commits, 5 of them from one session.
- **Prefer editing over appending.** Keep pages coherent and deduplicated; fold new information into existing prose rather than stacking addenda.
- **Stay in the user's driver's seat.** Default to one-source-at-a-time with discussion. Batch-ingest only when asked.
- **Read the wiki's `AGENTS.md` every session** and update it when conventions change — it is what keeps Claude a disciplined maintainer across sessions rather than a generic chatbot.

## The bobs' central wiki (cross-project)

When the `bob` CLI is on PATH (sessions run as cmux tabs), there is also one central wiki that every session shares, in `~/.cache/bob/wiki/`, written only through `bob knowledge`. At the end of every ingest and every unsupervised tick:

1. Run `bob knowledge sync` and read what other sessions added since this one last synced.
2. Put lessons that another project could reuse (tool and CLI behaviour, error fixes, recipes) into the central wiki with `bob knowledge note` or `bob knowledge put --base`.
3. Keep project facts, people and anything confidential in this project's wiki only.

The procedure is the bob skill's knowledge mode: `~/.claude/skills/bob/references/knowledge.md`.

## Tooling notes (optional)

- **Obsidian** pairs naturally: open the wiki as a vault, browse the graph view to spot hubs and orphans, use Dataview against page frontmatter, and Marp for slides. The **Web Clipper** extension converts articles to markdown straight into `raw/`.
- **Search at scale:** `index.md` suffices to hundreds of pages. Beyond that, a dedicated markdown search tool (e.g. `qmd` — hybrid BM25/vector, CLI + MCP) helps. Add one only when the index stops being enough.

_This skill starts intentionally minimal. As conventions solidify for a given wiki, capture them in that wiki's `AGENTS.md`, and add helper scripts or page templates here if the same work gets rewritten repeatedly._
