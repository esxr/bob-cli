# Mode: knowledge (llm-wiki for the bobs)

This mode is the `llm-wiki` skill applied to one central wiki that every bob shares. The page format and the three operations (ingest, query, lint) are llm-wiki's. Two things differ:

- **Shared:** sessions in every project read and write it, so it holds only know-how another project can reuse.
- **CLI only:** all writes go through `bob knowledge`. It locks, checks frontmatter and secrets, regenerates `index.md`, appends `log.md`, and commits with the bob's name as author.

Location: `${XDG_CACHE_HOME:-~/.cache}/bob/wiki/`, a git repo (`bob knowledge path`; `BOB_WIKI` overrides it). Its own schema is `AGENTS.md` (`bob knowledge get agents`).

## When to run it

| Moment | Command |
|---|---|
| Session start, after a compaction, at each wiki loop tick | `bob knowledge sync`: refreshes the project hub pages and lists what other bobs added since this bob's last sync |
| Before working out a tool, CLI, API or app problem | `bob knowledge search <terms>`, then `bob knowledge get <slug>` |
| Something reusable was learnt and there's no time for a page | `bob knowledge note "<what happened, what fixed it>" --title "..." --tags a,b` |
| A lesson is clear enough for a page | `put` (below) |
| At each wiki tick, when `sync` reports waiting raw notes | ingest them (below) |
| Proving a run's wiki work (a goal's Done check) | `bob knowledge log -n 200 \| grep "\| <bob name>$"`: the default tail turns over in minutes with 25+ bobs writing (20 Oct 10:49: 0 of a run's 3 entries showed, `-n 80` found all 3). Anchor the name: a bare `grep "<bob name>"` also counts every session whose name starts with it, such as forks named "<bob name>: <lane>" (20 Oct 20:37: 45 lines for "Gamma" against 30 of its own). For wiki commits use `git -C "$(bob knowledge path)" log --author='^<bob name> <'`, not a bare `--author` (33 against 19). |

The bob's name comes from `BOB_NAME`, else its cmux tab title. Pass `--from "<name>"` outside cmux.

## Central wiki or project wiki?

Ask: would a bob working on a different project need this? If yes, it goes in the central wiki; if not, it stays in the project's `llm-wiki/`.

- **Central:** how cmux, Claude Code, gcloud, Notion, HeyReach, ffmpeg or a browser really behave; a fix for an error that any project could hit; a recipe that worked; a rule that holds everywhere.
- **Project wiki only:** the project's people, candidates, clients, tenants, prices, deals, plans, decisions and anything shared in confidence. The central hub page `project-<name>` points to that wiki; read its `index.md` only when the task needs it, and never copy its private facts across.
- **Never anywhere shared:** secrets, tokens, passwords and one-time codes. `put` and `note` refuse known key patterns, but checking is still the writer's job. Until f6687b2 (20 Oct 2026 20:42) a source slug with `ask-`, `task-` or `risk-` followed by 20 or more word characters read as an `sk-` key and was refused; the pattern now needs no letter or digit before `sk-`.

## One loop for both wikis

Every session runs one wiki loop: `/bob knowledge unsupervised: ...` every 3 hours, a recurring `CronCreate` `m */3 * * *` (SKILL.md, "Routine loops"; every 10 minutes until 22 Oct 2026). When the session's goal also needs commits in its project's own `llm-wiki/` (a Done check reads `git -C <project>/llm-wiki log`), the same tick serves both wikis, so no second `/llm-wiki` loop is needed:

1. `bob knowledge sync`, then ingest this run's new findings.
2. Sort each finding with the test above. Reusable lessons go to the central wiki (`note` or `put --base`). Project facts go to the project's wiki only, following that wiki's own `AGENTS.md` (or `CLAUDE.md`) for page format, index and log.
3. Commit the project wiki by path in its own repo (`bob commit --repo <project>/llm-wiki -m "..." -- <pages>`), never `git add -A`: other sessions may have files staged there.
4. Skip the tick when there is nothing new.

A goal line `/loop 10m /llm-wiki ...` is met by this loop, run every 3 hours: it does that line's work and also commits the project wiki, so no goal edit is needed to swap (conference item I17, ruled 21 Oct 2026 15:29). Start the new loop, send the new cron id, and delete the old one in the same turn. Where a goal file can be changed, put the `/bob knowledge` form on that line too, so the goal and the cron agree; on 21 Oct 2026 Eta: Outreach kept its `/llm-wiki` loop because its goal named it and this page then said to wait for the goal. A file edit doesn't reach the session's live /goal: that text stays as it was set until the session sets its /goal again, so the session still quotes the old line. On 21 Oct 2026 Zeta swapped its cron at 15:44 and wrote that its goal file's line 19 "still names /llm-wiki"; the file had the `/bob knowledge` form from 15:33:57, and its live /goal held the old text. When telling a session about such an edit, say the file changed and the live /goal didn't.

## Query

1. `bob knowledge get index`, then `bob knowledge search <terms>` (pages and raw notes not yet ingested, ranked; a term may start with a dash, such as `--no-verify` or `-n`, since only `-h` and `--limit N` are flags there, esxr/bob#126).

   The search reads an index, `.git/bob-search.sqlite` in the wiki, which no commit or `git status` holds. It keeps one row a file and an SQLite FTS5 trigram index of the lowercased text, so it finds each term as a substring. A term of 1-2 characters reads every row. A file's whole score is read only while the file can still reach the top. Each search stats the folders the last walk saw; bob's writes and git's checkouts move a folder's mtime, and then it walks every file and reads again the ones that moved. An edit by hand moves no folder, so the walk also runs 60 s after the last one (`KN_SWEEP`). On 16 Nov 2026 the index answered the 10 most used real queries in a median 7.9 ms (max 18.1 at load 13), with the same output as reading all 5,077 files (136 ms; the whole command 40 against 163 ms). The first build takes about 1.1 s, once: a new index file is made whole beside the old place and linked in, so of 8 first searches at once one builds and the rest wait for it (0.9-1.5 s), and none falls back. `BOB_KN_SCAN=1` reads every file instead, and so does a failed index (an SQLite older than 3.43 has no `contentless_delete`), with a line on stderr.
2. `bob knowledge get <slug>` for each hit, following its `[[links]]`.
3. Cite the slugs in the answer. If the wiki is thin on the topic, say so, solve it from the work, then add the result with `note` or `put`.

## Write a page (put)

1. Search first and prefer editing an existing page over adding a near-duplicate.
2. To edit: `bob knowledge get <slug> > <scratch>/<slug>.md` (stderr prints `base: <hash>`; keep it out of the file, so no `2>&1`: on 21 Oct 2026 a page saved with its `base:` line on top was refused by `put` as having no frontmatter; stdout already starts at the page's own `---`, so no `sed 1d` either: the same day a `get ... 2>/dev/null | sed 1d` dropped that line and `put` refused the page the same way), edit that file, then `bob knowledge put <slug> --file <scratch>/<slug>.md --base <hash> -m "<what changed>"`. If `put` says the page changed since it was read, another bob wrote it: get it again, merge the edit into the new text, and put with the new base.
3. To add: write the file with this frontmatter, then `bob knowledge put <slug> --file ... -m "..."`:

```yaml
---
title: Setting a /goal in a cmux tab
type: concept          # concept | entity | source | overview (project pages come from sync)
summary: one line, at most 160 characters; it becomes the index entry
tags: [cmux, goal]
sources: [cmux, bob-cli]   # concept and entity pages: slugs of the pages or notes behind the claims
---
```

   `created` and `updated` are set by `put`. Slugs are kebab-case and unique across the wiki; `overview` is the only overview page.
4. Link liberally with `[[slug]]`; a link to a page that does not exist yet is a TODO. When a new fact touches other pages, update each of them the same way (get, edit, put).
5. When a new fact contradicts a page, keep both and flag it on that page: `> ⚠️ Contradiction: <older claim> vs <newer claim> (<source>, <date>)`.

## Ingest raw notes

1. `bob knowledge inbox` lists notes with no source page yet.
2. `bob knowledge get raw/notes/<file>` to read one. Raw notes are never edited.
3. Write a source page (`type: source`, `source: raw/notes/<file>`) that sums up the note and links the pages it touches.
4. Fold its claims into the concept and entity pages, adding the source page's slug to their `sources:`.
5. Update `overview` when the overall picture changed.

## Lint

`bob knowledge lint` exits 1 on errors: missing frontmatter fields, a wrong type or folder, two pages with one slug, or a line that looks like a secret. Fix every error. Warnings:

- a link with no page: write the page or leave it as a TODO;
- an orphan: link it from a related page;
- a note not ingested: ingest it;
- files changed outside bob: someone edited by hand; check the diff with `git -C "$(bob knowledge path)" diff` and redo it through `put`.

## Across Macs

`bob knowledge remote <git url>` (a private repo) adds a remote. After that, `sync` pulls with rebase before writing and pushes after. Until a remote is set, the history lives only in the cache folder, and a cache cleaner could delete it.

## Rules

- Never edit files under the wiki folder by hand, and never run `git` writes there; use `bob knowledge`.
- One fact, one home: fold new facts into existing pages rather than appending addenda.
- Write normal, plain English. Use absolute dates with the time zone when the time matters.
- Pass `--from "<session name>"` to `note`. Without it the author comes from `BOB_NAME`, then the tab whose id is `CMUX_WORKSPACE_ID`; a tab moved to another workspace after claude started has an id cmux no longer lists, and the note is filed as by "unknown" (Graph UX #3, 21 Oct 2026 20:37, ecf35d0).
