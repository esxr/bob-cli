---
name: create-goal
description: This skill should be used when the user runs /create-goal or asks to "create a goal", "write a goal", "turn this into a goal", "write GOAL.md", "make this measurable", "make this provable", "define done", "set a goal for the agent", "write acceptance criteria with proofs", "add PROOF and NOT-PROOF", "give me a goal I can paste into /goal", "create a goal and start it", "set it as the /goal" or "make this my goal and start working", and also when asked to "re-route a session", "keep the sessions working", "a session is stuck waiting", "change another session's goal" or "don't let them rest". It turns a requirement into an objective, measurable, provable goal (G1..Gn, each with TO-DO, NOT TO-DO, PROOF and NOT-PROOF, a Done line, and the required Wiki and skills block), under 4,000 characters, checked by verify_goal.py, saved to a GOAL file, returned in a code block, then set as this session's /goal (claude attach for a `claude --bg` session, else cmux) so the session starts on it.
version: 0.9.6
---

# Create goal: objective, measurable, provable

A goal is a spec that an agent can pursue unattended and a reviewer can check from artifacts alone. Every subgoal states an end state with a number or date, and says what to do, what not to do, what counts as proof and which look-alikes don't. Proofs are real and checkable: screenshots, gameplay recordings, logs, server logs, command output, test results, API responses, dashboards, commits. They are never the agent's word.

Hard requirements:
1. Objective and measurable: no subjective or vague words in headings or PROOFs; every subgoal has a number, threshold, date or all/none check.
2. Provable: every subgoal has a PROOF (a real artifact with a pass threshold) and a NOT-PROOF (its nearest fakes).
3. Wiki and skills first, and kept current: every goal carries the **Wiki and skills** block before G1. The agent runs `/bob knowledge` (the central wiki all bobs share, since 20 Oct 2026; `/llm-wiki` only for a project's own `llm-wiki/` folder) and checks the existing skills first (mapping them in `skills.md`), proposes a new skill, or a sub-skill of the skill it specializes, for each gap and builds or updates skills only via `/plugin-dev:skill-development`, runs `/bob knowledge unsupervised: ...` every 3 h to update the wiki and those skills during the run, and runs `/bob reframe ...` every 3 h to re-audit the live `/goal` (the owner, 18 Oct 2026 12:43: "call /reframe every 30-minutes along with /llm-wiki"; a self-armed one-shot chain since 20 Oct 2026; both every 3 h since 22 Oct 2026 18:28: "runs every 3 hours instead of 30 mins"): how much of the proof is real, how far the work drifted, and a new goal matrix the agent then works by.
4. Under 4,000 characters, including spaces and newlines.
5. Checked by code: `scripts/verify_goal.py` must print `PASS` before the goal is shown.
6. Delivered in a code block, ready to paste (for example into `/goal`, whose limit is 4,000 characters).

## Files

- `references/goal-format.md`: the template (with the Wiki and skills block), rules for each part, subjective → measurable conversions, and how to cut to 4,000.
- `references/proof-catalog.md`: PROOF and NOT-PROOF pairs for general work, Roblox games, and the Wiki and skills block.
- `references/examples/`: two goals that pass the checker (a Roblox feature and a web feature). Read one before drafting.
- `scripts/verify_goal.py`: the checker (stdlib Python). `--fenced` prints a safe code block on PASS, `--json` gives a machine report, `--selftest` tests the checker and the examples, `--no-wiki-loop` skips the Wiki and skills check, both loops included (only when the requester dropped the block, or for a headless child).
- `scripts/run_goal_subagent.sh`: the only way to launch a subagent (see below). It refuses a goal that fails `verify_goal.py`. Otherwise it runs `claude -p "/goal <goal>"` with auto-compact at 300k tokens.
- `scripts/set_goal.py`: sets the goal as the `/goal` of the session that runs it, so it starts on it (Workflow step 8). It finds its own claude process, then a detached watcher types `/goal` plus the goal at the next idle moment, by `claude attach` for a `claude --bg` session, else `cmux send` to its own surface (`$CMUX_WORKSPACE_ID` plus `$CMUX_SURFACE_ID`); `--dry-run` prints the route.
- `scripts/start_goal_session.py`: starts a full interactive session (no window, no focus) with the goal as its `/goal` (see "New sessions with a goal").
- `scripts/session_pulse.py`: is each named session working or resting? Work calls, writes, commits, Stop-hook prompts and a rest flag per 10-min slot, from `claude agents --json` and the transcript tail; `--csv` appends, `--summary` gives active/rest counts; exit 3 when one rests or exited.
- `references/blocked-goal-reroute.md`: mode "re-route a running session" (see below).

## Subagents: goal first, always (ESSENTIAL; the owner, 2026-10-08)

The owner, 2026-10-08: "use subagents very sparingly ... and only when they're EXTREMELY necessary. Make it ESSENTIAL that when subagents are used, /create-goal skill must first be called by the agent, and the corresponding goal set as the /goal in the subagent. autocompact for the subagents must be at 300k tokens".

1. First decide that a subagent is EXTREMELY necessary. Do the work in your own session unless it can't fit there. Lookups, file reads, one script, a review, an "advisor" opinion or a wiki tick never justify one.
2. Run this skill for the task of the subagent: write `GOAL-<slug>.md` and get `verify_goal.py` to print `PASS`. A headless child cannot run `/loop`. So put "End with new findings in the final message; the wiki and reframe loops of the parent cover them" in place of the 3-hour `/bob knowledge ...` and `/bob reframe ...` lines. The parent's reframe audits the child's PROOFs with the rest of the run. Check the goal with `--no-wiki-loop`, and keep the rest of the Wiki and skills block.
   - For a headless reviewer, or any child that must stay independent, add 3 lines to its Rules. (a) Read only `<pack>/` and the named skills, and never open the skill or folder that holds the answers. (b) Put scratch files and a venv only in `/tmp/<slug>/`. (c) One `/bob knowledge search` before G1 is enough, because the parent runs the wiki and reframe loops. On 8 Oct a reviewer goal without these lines got 3 rule breaks, and the child could not meet its goal after them.
   - Write the goal text with no apostrophes and without `per`, `via` and `copy`, so `/ste` gives 0 errors.
3. Launch it with Bash `run_in_background`: `~/.claude/skills/create-goal/scripts/run_goal_subagent.sh GOAL-<slug>.md --mode <your session's permission mode> [--cwd DIR] [--model M] [--budget USD]`.
   - The goal becomes the child's `/goal`, checked after every turn until it's met (tested 8 Oct 2026: "Goal set", then met).
   - The child gets `CLAUDE_CODE_AUTO_COMPACT_WINDOW=300000` with the global 60% override removed, so it auto-compacts at 300k tokens. Your own session is unaffected.
   - Never pass a higher `--mode` than your own session's.
4. Don't use the Agent tool (including `fork`) or Workflow for task work. Those subagents can't hold a `/goal`, and they inherit your session's compaction window, so they can't meet either rule.
5. When it ends, check its PROOFs on disk yourself before reporting the result. The output JSON sits next to the GOAL file.

## New sessions with a goal (the owner, 2026-10-08)

The owner, 2026-10-08: "create claude sessions and populate them with goals in an automatic fashion, but without subagents and rather a terminal window like this one." For a new standing workstream, start a session instead of a subagent:

```bash
python3 ~/.claude/skills/create-goal/scripts/start_goal_session.py GOAL-<slug>.md --name "<Project>: <Workstream>" --mode <permission-mode> --cwd <trusted project dir>
```

- It refuses a goal that fails `verify_goal.py` (exit 3) or is over 4,000 characters. An interactive session can run `/loop`, so the full check applies.
- It runs `claude --bg -n <name>` (no window, so no focus), attaches in a hidden pty, types `/goal` plus the goal as a paste, and passes only when the transcript shows "Goal set:" with the exact text. It prints the front-app pid before and after.
- It writes `~/.warp/launch_configurations/claude-<slug>.yaml`, so the owner opens the session from Warp's Command Palette ("Claude: <name>"). Otherwise use `claude attach "<name>"` in any tab; Ctrl+Z detaches and the session keeps running. `claude agents` lists all of them.
- `--cwd` must be a folder Claude already trusts. A background session that hits a permission prompt waits until someone attaches, so pick `--mode` to fit the work and never above your own.
- Don't pass `/goal` as the `--bg` prompt: 2.1.293 drops a first prompt that starts with "/" and the session sits idle.

Paths below are relative to this skill's base directory. The master copy lives in `~/.claude/skills/create-goal/`. Projects may keep a clone in `.claude/skills/create-goal/`; edit the master, bump `version:`, then re-copy. A clone with a lower `version:` than the master is stale: use the master.

## Re-route a running session (mode; the owner, 2026-10-08)

The owner, 2026-10-08 23:20: "keep all Eta sessions going at full speed ... change/re-route the sessions if needed by changing their goals (figure out how)". A session whose /goal needs a person for its next step answers each Stop-hook check with "no change, waiting" and does nothing.

1. Spot it with `scripts/session_pulse.py --names "<session>" ...` (`rest=1`, `waiting=1`, many Stop-hook prompts).
2. Another session can't set its /goal (a peer "/goal" message is plain text; the Skill tool refuses "goal"; `claude attach` opens only `--bg` sessions). Send an order with a queue file of unblocked tasks and one concrete first task instead.
3. If the goal itself must change, write `GOAL-<session>-night.md` with this skill (PASS) and send it with the order; the person types `/goal` on return. `start_goal_session.py` only for a session that exited.

Details, the order text and the never-list: `references/blocked-goal-reroute.md`.

## Workflow

### 1. Capture the requirement
- Use the text or file passed in. If none, use the latest requirement in the conversation and say which one you used.
- Split it into atomic outcomes. Keep the requester's own numbers, names, dates, accounts and limits verbatim.
- Read the project context that decides what's provable: `CLAUDE.md`, `README`, existing `GOAL*.md` files (match their conventions), scripts that print pass/fail (quality gates, test runners), and `.mcp.json` (which tools can take screenshots, read consoles, query APIs).
- Find what the Wiki and skills block needs: the wiki (`/bob knowledge` by default; the project's own `llm-wiki/` folder only when its `AGENTS.md` or another repo needs commits there, and with none yet the block says "`/llm-wiki` init, then query"), and the 1-3 existing skills that fit the work (project `.claude/skills/`, personal `~/.claude/skills/`, plugin skills in the Skill tool's list). Read only their descriptions, and name only skills that exist; gaps are the agent's call unless the requester named them.
- Check the runtime: `bob` (or `llm-wiki`), `plugin-dev:skill-development`, `reframe` and `loop` must be in the Skill tool's list, and `/loop` needs an interactive session (not `claude -p`). If one is missing, say so under Blocking questions.

### 2. Pick proof channels
For each outcome, choose the strongest artifact the agent can actually produce in this project, using `references/proof-catalog.md`. Prefer, in order:
1. live system evidence: the running game or site, a remote API, the remote repo, CI;
2. machine-checkable output: exit codes, test counts, log lines, API fields, ffprobe numbers;
3. screenshots and recordings with named content, saved at stated paths.

If an outcome can't be proven with any available channel, say so and propose the missing channel (a script, a log line, an MCP tool). Never swap in a weaker proof silently.

### 3. Make it measurable
Replace every subjective or vague ask with numbers, using the conversion table in `references/goal-format.md` ("fun" → playtest behaviour; "fast" → p95 ms; "looks good" → named elements visible at 3 sizes; "soon" → a date with time zone). If the requester gave no number, pick a defensible one and list it under Assumptions in the reply. Don't invent facts, accounts, people or budgets.

### 4. Draft
Follow the template in `references/goal-format.md`:
- `# GOAL: <end state, deadline>`, then 1-3 header lines (dates and time zone, scope, sources).
- With a deadline, a Rules line that makes it a target: "Past the deadline: log the miss and the state, with times, in the proof, and keep going until Done; only <person> ends this goal early." Agents never stop or give up at a deadline (the owner, 21 Oct 2026); `verify_goal.py` warns when the line is missing. A goal set again after its deadline writes the time as "target <time>, passed; going on" in the title and keeps it out of the Done line: a Done line tied to a past time can't be met once an hour in it is lost, line or no line (bob: zeta, set again 21 Oct 2026 15:28:24, failed 15:51:00 on hours a sleep took; `verify_goal.py` warns `deadline-past`).
- Optional `**MOST IMPORTANT**`, `**Rules**` and `**Proof: made by the agent; <person> checks nothing**` blocks.
- The required `**Wiki and skills: before G1, then every 3 h; reframe every 3 h**` block, in the header after Rules and Proof: first `/bob knowledge search` and the fitting skills (by name) with `skills.md` as the map; gaps → a new skill or sub-skill via `/plugin-dev:skill-development`; `/bob knowledge unsupervised: ...` every 3 h (a recurring `CronCreate`, not `/loop 3h`, whose cloud-schedule question would stop an unattended session) to update the wiki and skills; `/bob reframe ...` every 3 h (each run arms the next 3 h after it ends) to re-audit proof and drift against the live `/goal`. Copy it from `references/goal-format.md` (it also has the propose-only variant) and fill in the topic, skills and paths.
- `## G1:` … `## Gn:` (3-7 subgoals, in dependency order). Each has `- TO-DO:`, `- NOT TO-DO:`, `- PROOF:` and `- NOT-PROOF:`.
- `## Done when` naming G1-Gn, `skills.md`, the run's wiki pages (`bob knowledge log -n 200 | grep "<session name>"`; with `/llm-wiki`, `git log -- llm-wiki/`), and any human sign-off.

Style: plain words, one line per bullet, digits and symbols (≥ ≤ →), absolute dates with a time zone, exact paths and commands in backticks. Quote literal UI text in double quotes, so it isn't linted as your own wording.

### 5. Save
- Save to `GOAL.md` when the project has none and the requester means "the" goal; otherwise to `GOAL-<slug>.md` next to the existing goals (project root by default).
- Before replacing an existing goal file, read it and say what changes. Git keeps the history.

### 6. Verify (loop until PASS)
```bash
python3 <skill-dir>/scripts/verify_goal.py GOAL-<slug>.md
```
- Fix every ERROR and re-run. To get under 4,000, cut prose, never a PROOF, a NOT-PROOF or the Wiki and skills block (see "Fitting under 4,000 characters").
- Read every WARN and fix it unless it's deliberate (e.g. a daily routine that must say "yesterday").
- Also re-read the goal as a skeptic: could an agent claim each PROOF without doing the work? If yes, tighten the PROOF or add the loophole to NOT-PROOF.

### 7. Deliver
Run `python3 <skill-dir>/scripts/verify_goal.py GOAL-<slug>.md --fenced`, then reply with:
1. the fenced goal exactly as the script printed it (it picks a fence longer than any backtick run inside the goal);
2. one line: file path, character count, and `verify_goal: PASS (0 errors, N warnings)`;
3. **Assumptions:** the numbers or choices you picked (omit if none);
4. **Blocking questions:** only what the agent can't decide or prove without the requester (omit if none).

Don't paraphrase the goal in prose; the code block is the deliverable.

### 8. Set it as this session's /goal and start (the owner, 2026-10-21)
The owner, 2026-10-21: "sets the /goal after creating the goal and starts doing it (if not direct claude cli then cmux)". A goal written for the work at hand becomes this session's `/goal`, and the session starts on it:
1. Run `python3 <skill-dir>/scripts/set_goal.py GOAL-<slug>.md`. It refuses a goal that fails `verify_goal.py` (exit 3), finds the claude process it runs under, picks the route (`claude` for a `claude --bg` session, else `cmux` through `$CMUX_WORKSPACE_ID` and `$CMUX_SURFACE_ID`), starts a detached watcher and prints the plan as JSON. Before 0.9.1 the cmux route sent to the workspace alone, which types into its focused surface: with two sessions in one workspace, the goal went to the other session (22 Oct 2026, 17:13:41: Feedback Oct 22's goal was set in Delta: Helper's pane, whose checker then pushed it on). When a NOT SET screen shows another session's name, read the other pane's transcript for a "Goal set:" at that time and tell that session at once.
2. Add one line to the reply: the route and the log path. When `previous_goal_set` isn't null, the new `/goal` replaces that goal: name it.
3. End the turn at once. A session's prompt takes keys only between its turns, so the watcher waits until the session has been idle for 5 s. Then it types `/goal ` as keys, the goal as a paste and Enter, and logs `SET` once the transcript shows "Goal set:" with the goal's text. The typed `/goal` starts a turn by itself (20 Oct 2026: "Goal set." 19 s after the command, then the work), so no other prompt is needed.
4. In that goal turn, read the log's last line (`~/.claude/goal-watch/<session id>.log`), run CronList and arm the goal's loops that are missing (the 3-hour `/bob knowledge` job; a reframe run once by hand, which arms its own next run; delete any 10-minute knowledge job), then start G1. A new goal brings no loops of its own, and one set after the old goal's Done has none at all: on 22 Oct 2026 Delta: Helper's new goal (set 18:50:15) ran 0 loops after its 18:31:01 CronDelete, and Housekeeping Slack's (set 18:46:56) kept a 10-minute job and no reframe; both armed theirs only on the FA's order (19:13:10, 19:09:29).
- Until the watcher types, the switch is only a pending process, and it waits up to 3600 s on a busy session (peer messages, crons and pickers each reset the idle gap). To cancel it, `pgrep -fl GOAL-<slug>.md` (its command line names the goal file and `--session <id>`), `kill -TERM` that pid, and check the newest `goal_status` still names the old goal. After it has typed, cancel by setting the old GOAL file again (21 Oct 2026: Alpha: Food's eFoodz switch waited 17 min, then was cancelled this way). A timeout tells the session nothing: the log's last line reads `NOT SET: the session was not idle for 5 s within 3600 s` and the work goes on with no /goal. Read that log at the next loop tick, and start the watcher in a turn that ends with no cron due soon, since a due cron fires the moment the turn ends and takes the gap (21 Oct 2026: Bob: Graph UX #3, set 15:27:02, NOT SET 16:27:06; the second try at 16:55:21 lost its first gap to the 10-min wiki tick).
- A `run_in_background` Bash task keeps the session "busy" between turns, so the watcher never sees idle; the open `/goal`'s Stop hook also defers ("background work is still running"). The plan's `background_shells` lists them, with a WARNING on stderr. Stop each with TaskStop before ending the turn, answer each old-goal block with one line until the log reads `SET`, then start them again. On 21 Oct 2026 Alpha: Food's switch waited 20 min behind a reply watcher; after TaskStop the session read idle at 16:53:43 and the log read SET at 16:54:01 (central note 4fba2aa). Meanwhile, start the work from the goal file; don't hold it on "Goal set".
- Under an open `/goal`, the old goal's Stop hook re-prompts within seconds of each turn's end, so the 5 s gap comes only when Claude Code prints "Goal paused": after 4 blocks in a row whose answers make no tool call. A tool call in any answer starts the count again, so do every check before running `set_goal.py`, and answer each block in text alone. On 24 Oct 2026 Bob: Site Copy's watcher (started 03:36:26) got no gap through 7 blocks answered with greps and commits, then 9 min behind a background watch; after TaskStop, blocks at 03:50:15, :29, :33 and :38 got one text line each, "Goal paused" printed at 03:50:38, `/goal` was typed at 03:50:47 and the log read SET at 03:50:57 (central note fc90e92).
- In a bob spawned with `--ephemeral` (until goal), stop its reaper before running `set_goal.py`. The reaper (`bob _reap <name> --until-goal`) closes the tab about 120 s after the newest `goal_status` reads met. A revised goal is usually written once the old one is nearly done, so the checker can read the old goal met before the watcher types the new one. Find it with `ps -axo pid,command | /usr/bin/grep '[b]ob _reap <name>'` and `kill -TERM` it. Act at once if `~/.local/state/bob/ephemeral/<slug>.log` already ends in "ending: goal met". Then tell the reports-to session, and name in the revised Done line who closes the tab: the bob can't (`bob retire` exits 3 on its own session) and a governor's goal often bars `bob retire`, so it is the person or a session allowed to retire; at Done, report to that closer and leave the tab idle (central daecc70). On 21 Oct 2026, Alpha: MCP Deploy's set_goal.py started at 19:43:32 and its reaper logged "ending: goal met" at 19:44:05. The reaper was killed at 19:44, before its grace period ran out (central note 74f98c7).
- Exit 4 means no route: a plain terminal tab, outside cmux and not `--bg`. Say so in the reply, with the person's one step: type `/goal ` and paste the file.
- A goal for another session goes to that session's launcher, which sets its `/goal` there and starts it: `bob spawn ... --goal`, `start_goal_session.py` or `run_goal_subagent.sh`. Never point `set_goal.py` at another session; a running session's goal changes by re-route (above).
- Skip this step only when the requester asks for the goal without starting it.
- After a compaction on an open `/goal`, the Stop hook's checker sees only the transcript, so proofs on disk vanish from its view. In the first turn after it, print one read per G (its PROOF file's result line, with mtime) and per Done item (the map file, the uncommitted count, the wiki log count, the deliverable's probe), all in one turn; a "the files exist" line doesn't count, and a partial read makes it ask for the rest one batch per turn (Delta: Helper 20 Oct, Alpha: MCP Gateway and Bob: Graph UX #3 21 Oct 2026; central ccb41de).

## Rules

- The requester's words win. Keep their constraints, even when you'd choose differently; flag conflicts under Blocking questions.
- A Rules line that bars commits or writes outside a folder must exempt `bob knowledge` writes, which the Wiki and skills block needs: on 21 Oct 2026 "Bob test: set goal" met G1-G3 on disk and still ended unmet, because its goal barred commits and its wiki note was one (ce443fb).
- Keep the Wiki and skills block in every goal. When the goal's Rules bar skill edits, use the propose-only lines from `references/goal-format.md`. When a goal is split, only the first file runs the two loops. Drop the block only when the requester says so, verify with `--no-wiki-loop`, and say so in the reply.
- One goal file per coherent outcome. If it can't fit under 4,000 characters without cutting proofs, split it into two goal files and deliver both.
- Proofs must be producible by the agent that will run the goal, with the tools and accounts it has. A PROOF that needs a human is a sign-off step in "Done when", not a PROOF.
- Never put secrets, passwords or tokens in a goal. Refer to where they live (an env var name, a vault item name).
- Start the goal only through its `/goal`: set it with `set_goal.py` (step 8), end the turn, and do the work in the goal turn that follows. Don't start G1 in the turn that writes the goal, and skip the start when the requester asks for the goal only.
