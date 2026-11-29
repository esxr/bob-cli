# Goal format

The format comes from goals that agents ran unattended for days. Each subgoal says exactly what to do, what not to do, what counts as proof and which look-alikes don't count. That lets an agent (or an easily distracted person) work without drifting, and a reviewer check the result from artifacts alone.

## Template

```
# GOAL: <end state in ≤ 12 words, with the deadline if there is one>

<1-3 lines: dates and time zone; project, repo or place; sources (links, paths); where to work.>

**MOST IMPORTANT: <the one rule that must never break>**   (optional)
- <how to follow it; what to do on failure>

**Rules**
- <constraints: accounts, budgets, limits, safety, who approves what>
- Past the deadline: log the miss and the state, with times, in the proof, and keep going until Done; only <person> ends this goal early.   (when the goal has a deadline)

**Proof: made by the agent; <person> checks nothing**
- <what counts as live evidence; where proofs are saved and how they're named; retake rules>

**Wiki and skills: before G1, then every 3 h; reframe every 3 h**   (required)
- First run `/bob knowledge search <topic terms>`; check existing skills (<the 1-3 that fit>); `skills.md` (proofs folder): a skill for each G, gaps.
- Gap = a step done ≥ 2× with no skill: propose a skill, or a sub-skill (mode + `references/` file in the skill it specializes); build or update skills only through `/plugin-dev:skill-development`.
- `/bob knowledge unsupervised: ingest the new findings of this run, skip if none; update the skills and sub-skills they touch` every 3 h: a recurring `CronCreate` `m */3 * * *` (m not 0 or 30; not `/loop 3h`); `CronDelete` it at Done.
- `/bob reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix` every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends; `CronDelete` it at Done.

## G1: <outcome with a number, threshold or date>
- TO-DO: <exact actions: files, commands, settings>
- NOT TO-DO: <tempting shortcuts, scope creep, actions that need approval>
- PROOF: <artifact> + <where it comes from or is saved> + <pass threshold>
- NOT-PROOF: <the nearest fakes>

## G2: ...

## Done when
<G1-Gn PROOFs exist (and were opened); `skills.md` maps G1-Gn; `bob knowledge log -n 200 | grep "<session name>"` shows this run's pages; any human sign-off>
```

`verify_goal.py` fails a goal whose header (the text before G1) lacks `/bob knowledge` (or `/llm-wiki`) outside the loop, `/plugin-dev:skill-development`, `/bob knowledge` (or `/llm-wiki`) every 3 h, or `/bob reframe` every 3 h; it passes the older `/loop 10m` wiki line and the 45-min or `/loop 30m` reframe with a warning; and warns when `skills.md` is missing from the header or the Done line. It accepts `PROOFS:` and `NOT PROOF:` spellings, inline markers (`PROOF: … NOT-PROOF: …` on one line) and bold markers.

## Each part

**Title.** The end state, not the activity: "Daily login streak live on TEST by 2026-10-06", not "Work on streaks".

**Header.** Only what every subgoal needs: dates with a time zone, scope, sources, accounts. Everything else goes in the subgoal it affects.

**MOST IMPORTANT.** Use it only for a rule whose breach undoes the goal: publishing to production, emailing a real person, spending money. Say what to do on failure (stop, notify, retry until true).

**Rules.** Constraints that apply across subgoals. Limits as numbers ("≤ 25 invites a day", "free tiers only"). A goal with a deadline also gets the "Past the deadline" line (the owner, 21 Oct 2026, 15:10: "ALWAYS KEEP GOING PAST THE DEADLINE YOU'RE NOT ALLOWED TO STOP OR GIVE UP"). The deadline is a target, and the agent never closes a goal as missed. The line alone doesn't stop the goal checker: it reads a deadline as part of the condition, so a Done line tied to a time already past can't be met once an hour in that window is lost (see Done when: bob: zeta' goal, set again on 21 Oct 2026 at 15:28:24 with "At 2026-10-20 22:00 AEST, G1-G4 logs hold every hour" as its Done line, failed at 15:51:00 on the hours a sleep took). bob: delta's, set at 15:28:07 with the title "(target 2026-10-20 22:00 AEST, passed; going on)" and no past time in its Done line, ran on. So a goal set again after its deadline writes the time as "target <time>, passed; going on" and keeps past times out of the Done line; `verify_goal.py` warns (`deadline-past`) when a title or Done line date has passed without "passed" beside it. A goal that books a visit at an address (a cleaner, a cook, a viewing) names every other GOAL file with the same street or suburb and the days each one takes, so an overlap reaches the owner before either books (21 Oct 2026: a housekeeping goal booked Mon/Wed/Fri at a house whose office-cleaning goal still asked Mon-Fri for nearly the same list; central note 9bfb54a).

**Proof rule.** Say that the agent makes every proof and the requester checks nothing, where proofs are saved and how they're named (`proofs/G2-phone.png`), and when to retake (login wall, 404, error, loading or blank screen).

**Wiki and skills.** Required in every goal, in the header before G1 (after Rules and Proof reads best). It makes the agent start from what the project already knows and turn what it learns into reusable skills. The agent that runs the goal reads only the goal, so the block carries everything it needs:
- *Which wiki:* `/bob knowledge`, the central wiki every bob on this Mac shares (`bob knowledge search|get|note`, writes only through the CLI), since 20 Oct 2026. Use `/llm-wiki` only when the goal must commit to the project's own `llm-wiki/` folder (its `AGENTS.md` asks for it, or another repo reads it); then the first line, the loop and the Done line all say `/llm-wiki` and `git log -- llm-wiki/`.
- *First:* `/bob knowledge search` on the goal's topic, then the existing skills. Name only skills that exist (project `.claude/skills/`, personal `~/.claude/skills/`, plugin skills), 1-3 of them, so the agent loads them instead of re-deriving their workflow. Gaps are the agent's call, recorded in `skills.md`, unless the requester named them. With `/llm-wiki` and no wiki yet, write "`/llm-wiki` init, then query".
- *`skills.md`:* maps each G to its skill and lists the gaps and proposed skills. Save it in a tracked folder; if the proofs folder is gitignored (e.g. `build/`), use the game's `design/` or the goal's folder.
- *Gap:* a step done ≥ 2 times in the run with no skill covering it. It is a **sub-skill** when the parent's trigger phrases already cover it and it writes to the parent's outputs: a mode section plus `references/<topic>.md` (and any script) inside the parent skill's folder, with a version bump. Otherwise it is a new skill. A parent must be a project or personal skill; next to a plugin skill (its cache is overwritten on update), make a new project skill. Build and update skills only with `/plugin-dev:skill-development`, following the project's skill rules (e.g. a skill-reviewer pass).
- *Loop:* `/bob knowledge unsupervised: ...` every 3 h (the owner, 22 Oct 2026 18:28: "runs every 3 hours instead of 30 mins") batch-ingests the run's findings (the word "unsupervised" stops the wiki mode from waiting to discuss each source) and skips ticks with nothing new. It follows the wiki's `AGENTS.md` (`bob knowledge note` for pages another bob owns). Create it with `CronCreate` (`recurring: true`, `m */3 * * *`, m not 0 or 30), not `/loop 3h`: the loop skill asks a cloud-schedule question for any interval of 60 min or more, which stops an unattended session. A recurring job expires after 7 days; re-create it then. `CronDelete` removes it at Done.
- *Reframe loop:* `/bob reframe ...` runs the `reframe` reality audit on the live `/goal` every 3 h: how much of the proof on disk is real against what the run claims, how far the work drifted, and a new goal matrix. It resolves the goal fresh on each run, so it never scores against an old goal file. The agent saves the document as `reframe-<HHMM>.md` in the proofs folder and re-orders its next steps by the matrix; the `/goal` text itself stays, and a goal change goes to the requester. A tick with no new commit or proof since the last one writes one line, "no change since HH:MM". The wiki loop files the reframe's findings. Each run ends by arming the next as a one-shot `CronCreate` (`recurring: false`) 3 h after it ends, and a fire under 2 h after the last run ends with one line: a recurring cron also fires the moment a busy turn ends, so it ran back to back with other turns (20 Oct 2026). The older 45-min chain and `/loop 30m /reframe` lines still pass the checker, with a warning; the session runs them every 3 h. `CronDelete` removes it at Done.
- *Loop teardown:* the "`CronDelete` it at Done" ending of both loop lines makes the delete part of what the checker reads, so it can't wait for a met-true read. Delete the loops as the last step of the turn that prints the last Done proofs, before that turn ends. On 24 Oct 2026 that read met true 2 of 2 (Iota #3), while a delete in a later turn, after a verdict had named the live loops as the only gap, read met false 2 of 2 (Iota, Bob: Site Copy). Before the delete, read CronList: the checker reads every job in `session_crons`, so it must hold only the goal's loops, and a one-shot whose prompt holds work the goal covers runs first (Iota's 04:49:44 verdict named its 07:33 morning check; central `note-live-one-shot-blocks-teardown`). After such a verdict, keep the loops and ask the owner in a picker how the goal ends (central wiki `note-teardown-same-turn-as-proofs`).
- Use the real paths: the proofs folder, and with `/llm-wiki` the project's wiki folder (`llm-wiki/` or the one its `AGENTS.md` names).
- When the goal's Rules bar skill edits (a find-and-file or read-only goal), use these two lines instead:
  - `- Gap = a step done ≥ 2× with no skill: propose it in skills.md only (skill, or sub-skill = mode + references/ file in its parent); a later run builds it through /plugin-dev:skill-development.`
  - `- /bob knowledge unsupervised: ingest the new findings of this run, skip if none; wiki only, no skill edits; every 3 h, a recurring CronCreate m */3 * * *; CronDelete it at Done.`
  - The `/bob reframe` line stays as it is: the audit reads and reports, it edits nothing.
- When a goal is split into two files, only the first runs the two loops; the second says "loops: see `GOAL-<first>.md`" and verifies with `--no-wiki-loop`.
- Drop the block only when the requester says so; then run the checker with `--no-wiki-loop` and say so in the reply.

**Subgoals.**
- 3-7 of them, in dependency order. One outcome each, provable on its own.
- The heading states the end state with a number, threshold or date: "Streak logic passes 12+ tests", "Popup fits 3 screen sizes with 0 clipped text".
- TO-DO: imperative and exact: file paths, commands, settings, numbers. No "etc".
- A buying TO-DO names the planned quantity and the price tied to it; a supplier minimum goes in as a floor, never the target. On 20 Oct 2026 "total >= A$180 at A$6.80" ordered 27 meals against a 210-a-week plan.
- NOT TO-DO: the shortcuts an agent under pressure would take (mocks, skipping steps, the production target, manual fixes mid-run) and anything that needs approval.
- PROOF: an artifact from the real system, where it comes from, and the pass threshold. Join several with ";". Prefer proofs a script or a second agent can re-check: a command with its expected output, an API call with its expected field, a log line to grep.
- NOT-PROOF: the closest things that look like proof but aren't: claims, summaries, files never opened, mocks, local runs for a live claim, partial runs, screenshots of the wrong thing.

**Done when.** Names every subgoal (G1-Gn), `skills.md`, the run's wiki pages (`bob knowledge log -n 200 | grep "<session name>"`; with `/llm-wiki`, `git log -- llm-wiki/`), and any human sign-off ("the owner replies 'ship'"). The shared wiki took 630 commits on 21 Oct 2026 by 20:37, so `-n 200` reached back only to 16:41: for a run longer than 3 h write `-n 1000`, or the grep reads 0 for a run whose wiki work came early (Graph UX #3: 12 at 20:16, 8 at 20:36, 19 with `-n 400`). A duty repeated over time ("checked every hour until 22:00") is met by the hours the Mac was awake: write the Done line so an hour lost to a sleep or a stall counts once the proof logs it with the `pmset -g log` Sleep and Wake lines. A Done line that needs an unbroken record can never be met after one lost hour, and setting the same /goal again fails at once (bob: zeta, 21 Oct 2026: failed at 00:13:46, set again 15:28:24, failed 15:51:00); only a goal change from its owner fixes it. `verify_goal.py` warns `done-hours` on a Done line with "every hour" and no "awake" (bob: iota, 21 Oct 2026: a goal set again at 22:04 counted every hour from 18:00 to 13:00; changed at 22:06:47).

## Turning subjective asks into measurable ones

When the requester gave no numbers, pick defensible ones, and list them under "Assumptions" in the reply so they can be changed. Never hide a guess inside the goal.

| Ask | Measurable form |
|---|---|
| "make it fun" | 5 of 8 playtesters start a 2nd round unprompted (recording); median session ≥ 8 min in a 10-player test (analytics) |
| "fast", "no lag" | p95 frame time ≤ 16.7 ms over a 60 s MicroProfiler capture; API p95 ≤ 300 ms over 100 requests |
| "looks good", "polished" | screenshots at 3 sizes, each showing the named elements, 0 clipped text, matching the reference frame's layout |
| "works" | command exits 0 and prints `<line>`; tests: N passed, 0 failed |
| "players like it" | like ratio ≥ 85% after 500+ votes; D1 retention ≥ 20% for a dated cohort (dashboard screenshot) |
| "clean code" | linter 0 warnings, formatter check exit 0, type checker 0 errors |
| "secure" | secret scan 0 findings; N malformed remote calls rejected and logged |
| "soon", "ASAP" | a date and time with zone: "by 2026-10-06 17:00 AEST" |
| "some", "several" | a number: "3+", "10 random rows" |

## Fitting under 4,000 characters

The limit counts every character, including spaces and newlines. A typical budget: header ≤ 650, Wiki and skills block ≤ 560, each subgoal ≤ 470 for 5 subgoals (≤ 400 for 6), Done ≤ 200.

To cut:
- Cut prose, never a PROOF, a NOT-PROOF or the Wiki and skills block (shorten its topic and skill names instead).
- One line per bullet; drop articles; use digits, "≥", "≤", "→".
- Name the file or command instead of explaining it.
- Merge rules that say the same thing; move a rule into the one subgoal it affects.
- Split a goal that still doesn't fit into two goal files, each with its own Done line.
