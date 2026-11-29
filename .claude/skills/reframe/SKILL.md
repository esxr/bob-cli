---
name: reframe
description: This skill should be used when the user asks to "reframe the goals", "run /reframe", "how much of the proof is real", "how much of this is real", "reality audit", "are we drifting", "are we in a rabbit hole", "are we going down rabbit holes", "rate our priorities against the true goal", "build a new goal matrix", "zoom out and check priorities", or wants an objective, quantitative audit of a long-running project's evidence and effort followed by a re-prioritized goal plan in plain human language.
version: 1.0.0
---

# Reframe — reality audit, drift measurement, and goal re-prioritization

Long-running projects — especially agent-driven ones — accumulate proof artifacts, gates, status documents, and verification meta-work. The volume of evidence grows even when progress toward the true goal does not. This skill answers three questions with measured numbers, then delivers the answer in plain human language:

1. **How much of the proof is real?** (evidence reality audit)
2. **How far has effort drifted from the true goal?** (drift measurement)
3. **What should the goals be now?** (new goal matrix + reframed requirements)

The deliverable is one document with those three sections and a bottom line, passed through the `ste` skill for clarity.

## Principles (non-negotiable)

- **A routine tick is a course check, not a re-plan.** Run every 3 hours: each run ends by arming the next as a one-shot `CronCreate` (`recurring: false`) 3 hours after its own end (read `date`, not the previous run's time). A fire from a recurring reframe cron deletes that job first. A fire under 2 hours after the last run ends with one line and still arms the next (the last run's start + 3 hours) when `CronList` holds none, or the chain dies. A tick that finds the work on course writes one log line, no document and no commit. A tick that finds drift names one correction (the next step instead, and why), which the session takes after the turn. The reframe turn does no task work (no builds, runners or jobs) and sends no messages. Write a full document only when an event moved a matrix row or the last full run is 3 hours old. The bob skill's `references/reframe.md`, "Cadence and touch", has the steps.
- **Count from live commands, never from the project's own reports.** A status doc's "804/804 green" is a claim; `grep -c` output is a measurement. Re-derive every load-bearing number.
- **Every number carries a denominator and a named proxy.** "58% of commits" not "most of the effort". State what was counted and what it approximates.
- **"Tests pass" is not "the product works."** Classify every piece of evidence by how much of the real world it touches (see `references/evidence-classes.md`). An emulator transcript and a live customer session are different classes; never sum them into one confidence number.
- **The true goal defaults to: real users use the product.** If the user states a different goal, use theirs. Milestone completion, gate greenness, and audit cleanliness are instruments, not goals. Even when the stated goal stops at a release, read the use count in every full run, with a control (for a TestFlight app, App Store Connect's `GET /v1/builds/<id>/metrics/betaBuildUsages` for the new build and for older builds). A build that is available is offered, not used. Read who is in each test group live (`GET /v1/betaGroups/{id}/betaTesters`), never from a skill or a log line.
- **Resolve the CURRENT goal fresh on every run — never inherit it.** The active goal is, in priority order: (1) the live goal directive of the current session (an active `/goal` condition or the user's latest instruction), (2) the goal file that directive names, (3) failing both, the newest `goal-*` file by mtime. Never anchor to a goal file cited by a previous reframe document or remembered from an earlier session — goals supersede each other, and a reframe scored against a stale goal file is itself context rot. State in the output which source was used and its date.
- **Detect rabbit holes by yield, not by vibe.** For any recurring meta-activity (audits, sweeps, gate hardening), measure findings-per-run over time. Yield at zero for two consecutive runs while the cadence continues = rabbit hole, quantified.
- **Write a delta when the last reframe is fresh.** If the newest reframe document is under 15 minutes old (a scheduled run landing right after a manual one), record only what changed since it: the new evidence, the rows whose scores moved, and the matrix rows that changed. Its matrix stands otherwise. Read that age from the file's mtime in the same call (`echo $(( $(date +%s) - $(stat -f %m <file>) ))`), never from the last fire's note. Also write a delta (at most 10 lines) when the last two runs moved 0 matrix rows and no event happened since (a tag, promote, release, build or first real use). A delta that says the matrix stands names "the matrix of <table file> as moved through <last delta that moved a row>". Find the table file by walking back newest first, past any delta's moved-rows table (`for f in $(ls -t reframe-*.md); do [ "$(grep -c '^|' $f)" -gt 0 ] && ! grep -qE '^\| *Row *\||^\|[^|]*\|[^|]* said \|' $f && { echo $f; break; }; done`), then check that its first line names the live goal and that its table covers every matrix row. The header filter is a first pass only. Where the matrix has columns a delta leaves out, walk back to the newest file with that full header, and remember that a shared proofs folder holds other goals' reframes. Never copy the last delta's pointer. Fix a wrong pointer with a dated correction line appended to the file, not a rewrite. A delta that moves 0 rows writes one line to the session's log and makes no commit.
- **Re-read the live state just before saving.** Reads for a full run take minutes, and an event in that gap makes a matrix row wrong on the day it is written. Read production's `/health` sha and the newest commit on each tracked branch again in the same call that saves the document, and update any row they move. Re-read every pid and file a row names too (`ps -p <pid>`). A pid that reads gone can be the same job started again, so match the script's path (`pgrep -f <script>`, then `ps -o comm=`) before you write the job gone. Count what the at-save line names by its own form: anchor a queue line to its prefix, and count interpreter pids, since the Bash tool's `zsh -c` wrapper carries the same script path. Put each read in a variable, test it against its form (a 7-character hex sha, a count), and append the line only when every field passes. `/health` shapes differ by app, so read each app's response once. In zsh, write `${p}` before a colon, since `$p:up` applies a modifier. Compare each field with the last at-save line in the same call and print what moved, then read `git log --stat <old>..<new>` for each moved branch before you write "0 rows moved". Build the list of what moved from that log's output, never from words typed into a template. Read each branch by its own name, never from the checkout's HEAD. Write the branch next to its sha, and read a move with `git log <old>..<new> -- <paths>`, not `git diff`, which lists every file in a gap between branches.
- **Separate external waits from nobody-tried.** A blocker owned by an outside party is a wait. A capability at 0% that no one attempted is drift. Only the second is actionable self-criticism. Before scoring a step as nobody-tried, read the order that assigned it, as the owner received it: a step queued behind other items of the same order is a sequencing question for whoever gave the order, not the owner's drift. A hold line is that kind of order too, so search the plan and every ruling it cites for "until" and "nothing" lines. A claim that something is absent needs its own search, even when a peer's log says it: search the code at each build's sha (`git grep -l '<symbol>' <sha> -- <dir>`) and the record (`git log --all -S'<path>'`, plus a search of the proof folders). The reverse holds too: a hold with no end condition lifts only on its giver's word, so copy the hold's own end into the row's "When", or write "on <giver>'s word".
- **Smallest-user-input-first.** A one-minute human input (a code, a password, a date of birth) that unblocks a whole track outranks days of agent work. Surface these explicitly in the goal matrix. Name the exact question the input answers, and read the question list before crediting it: a picker or an email answers only the questions it holds. Before asking a person for a sign-in or key, read the credential the blocked step really runs with: the caller's `export`, not a shared file's comment or the default config's files. Before asking a person for a file, search the Mac and the mailboxes the session reads for it (`mdfind -onlyin ~ 'kMDItemTextContent == "*<words>*"c'`), and put the path in the question. After two "Later" answers or timeouts in a row, offer times for one sitting instead of now-or-later.
- **Score the product against its competitors when it has any.** Take the competitors from the project's own record (a PRD's feature list or v1 loop, a patterns page), build the capability matrix from the competitor's minimum loop (sign in, the core action, connect, publish, pay), and count how much review and whip work compared the app with a competitor at all. Check the app's visible names against the competitor's feature names in that same record, and give any rename an owner.
- **Meet the audit's own standard.** The final document states its own proxies and precision, per the self-caveats block in `references/output-template.md`.

## Workflow

### Step 1 — Scope

Locate, without asking the user unless genuinely ambiguous:
- The goal statement — resolved fresh per the principle above: the session's live goal directive first, then the goal file it names, then the newest `goal-*` file by mtime. A fixed filename (e.g. a `goal-usage.md` cited last run) is never authoritative by itself. Also read the PRD, build plan, and milestone definitions as context.
- The evidence: proof/artifact directories, test suites, gate scripts, status/log/blocker docs.
- The history: VCS log (count commits, classify them), timestamps (project age calibrates everything — "stalled 3 hours" means something different in a 12-hour-old project).
- The live state: running processes, monitors, uncommitted work. Never take a status doc's word for what is running; check `ps`, `git status`, file mtimes.

### Step 2 — Census the evidence (Question 1)

Follow `references/evidence-classes.md`. Produce:
- **Evidence census table**: every proof artifact classified into the five classes, with counts and shares.
- **Test census**: total automated tests; how many run against production or real third parties (usually zero — prove it by grepping for emulator configs, test doubles, and mocked URLs, not by assuming).
- **Real-world outcomes list**: everything that verifiably exists outside the local machine, with counts.
- **Zeros list**: everything that does not exist yet — deployed servers, real devices, human users, payments, store presence. The zeros are the audit's most important output; enumerate them explicitly.
- **Inflation check**: name any claim that sounds larger than its evidence class (substituted infrastructure recorded as "pass", simulator fixtures presented as device evidence). Also credit genuine rigor (negative controls, hardened doubles) — the point is classification, not cynicism.

### Step 3 — Measure drift (Question 2)

Follow `references/drift-metrics.md`. Produce:
- **Capability matrix**: the 5–8 capabilities the true goal requires, each scored 0–100%, each annotated with what stops it: outside wait, user input, or nobody-tried.
- **Effort shares**: measured on at least two independent proxies (commit classification, line counts, artifact counts). Report each proxy separately; never blend them into one silent average.
- **Yield curve**: for each recurring meta-activity, findings-per-run across runs. Show where it fell to zero.
- **Drift number**: the share of recent effort (a stated commit or time window) spent re-proving what was already proven, contrasted with the share spent on self-unblockable goal capabilities. State both percentages.

### Step 4 — Build the new goal matrix (Question 3)

Order goals by goal-value × feasibility-now:
1. Protect verified-but-unsaved work first (commits are cheap; loss is not).
2. The shortest path to one real user doing the core action — including unconventional paths (a tunnel to a local backend, a free-tier device install) that bypass external waits.
3. The one-minute user inputs, batched and named.
4. External waits, each with its automation (monitor + auto-fire) so they consume zero attention.
5. Remaining build stages, re-scoped so each points at real-user evidence.

Every row: measurable done-when, owner, time horizon. Then add **reframed rules** — typically: (a) a stage closes only with a green gate AND a human-use artifact; (b) an explicit evidence hierarchy every future report must declare; (c) a cap on meta-work cadence tied to its measured yield.

### Step 5 — Humanize and deliver

Load the `ste` skill and run its full lint loop on the final document (draft → lint → fix → re-lint). Use `references/output-template.md` for the document skeleton. Tables carry the matrices; prose stays in short active sentences. Declare residual lint findings (tables, technical nouns, product names) rather than mangling correct text. Close with the self-caveats block: proxies used, precision limits, and anything still in flux at delivery time.

## What this skill is not

- Not a context-rot fixer: it does not correct false claims in project docs at source. It measures and re-prioritizes.
- Not a code review: it never judges code quality, only what the evidence proves and where the effort went.
- Not a demotivator: strong local evidence is stated as strong local evidence. The reframe changes direction, not the assessment of craftsmanship.

## Additional Resources

### Reference files

- **`references/evidence-classes.md`** — the five evidence classes, classification heuristics, command recipes for the census, and known traps (mocked URLs, substituted infrastructure, gates that cannot fail).
- **`references/drift-metrics.md`** — capability matrix construction, effort proxies, the yield-curve rabbit-hole test, and the drift-number formula with honesty rules.
- **`references/output-template.md`** — the final document skeleton (three sections + bottom line), the STE pass procedure, allowed residual classes, and the closing caveats block.
