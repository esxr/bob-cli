# Re-route a running session whose /goal is blocked

Learned on 8 Oct 2026, 23:20-23:45 local, keeping 4 Eta sessions working overnight while the owner was away (`~/Desktop/alpha/GOAL-eta-keepalive.md`; wiki lesson `blocked-goal-stop-hook-loop` in `~/Desktop/kappa/sales/llm-wiki/`).

## The loop

A session's /goal is a Stop hook: after every turn it checks the goal and, when the goal isn't met, sends the session back to work with "Stop hook feedback: ... Not satisfied ...". When the next step needs a person (an answer, credits, a production go), the session can't move. It answers the hook with "No change. Still waiting on the owner's four answers" or "The goal is still open. Next step: the 09:03 check", and stops again. That's about one cycle a minute, with tokens spent and no work done. On 8 Oct, Content and Distribution each did this 9 times in 10 min.

## Spot it

Run `scripts/session_pulse.py --names "<session>" ... [--csv pulse.csv]`. A resting session shows:
- `hooks` ≥ 3 in the slot (many "Stop hook feedback" prompts);
- `waiting=1` (last text matches "no change", "still waiting", "waiting on ...", "goal is still open", "next step: the");
- `work` ≤ 2, `writes` 0, `commits` 0 → `rest=1`.

`claude agents --json` alone isn't enough: a looping session flips between "busy" and "idle" every minute. The other way round, "waiting" there can be a long tool call (a curl) in a working session (9 Oct), so the transcript tail decides, not the status. A `notify_when_idle` notice states the Mac clock and can arrive late (9 Oct: "01:37" meant 00:37 local, delivered 40 min later), so confirm with the transcript tail before nudging.

An API error is a different stop: the last text is "API Error: The response stopped arriving ..." and no "Stop hook feedback" follows, so the /goal never sends the session back (Operations, 9 Oct 01:20). Keep a `notify_when_idle` subscription on each session. On a notice whose transcript ends in an API error, send: "check disk for a partial write, finish the task and its done test, then the next queue item". It resumed 14 s after the message arrived. Also check plain idleness (`status` idle and `work=0`), and subscribe with `SendMessage` `notify_when_idle: true` for one notice when a session next goes idle. Don't poll a session with "are you done?" messages.

## Changing another session's /goal: not possible

Tested 8 Oct on a throwaway `claude --bg` session:
- A peer message whose text starts with "/goal ..." arrives as a plain `<cross-session-message>`. The session treats it as a task; its transcript has no "Goal set:".
- The session can't set its own goal: the Skill tool refuses "goal" with "goal is a UI command, not a skill. Ask the user to run /goal themselves".
- `claude attach <id>` opens only background sessions. Interactive sessions (Warp tabs; `kind: "interactive"` in `claude agents --json`) can't be typed into without taking window focus, which is forbidden.

So only the person at that terminal can change an interactive session's /goal. The old goal keeps running its Stop hook; the re-route works alongside it.

## The re-route order

Send one `SendMessage` in normal English, short, with:
1. **Name it:** "Your last N Stop-hook replies said '...'. That counts as resting."
2. **A queue file:** within 10 min, write `queue-<session>.md` with 5+ lines `- [ ] task | path | done test`. List only work needing no answer from the person, no credits or spend, no production change and no driver another session owns. Tick each item with its result path; keep 3+ open. Ask for 2+ new items when a queue is at 3, not below: the next tick takes it under. Count only items that can start now: an item tied to a set time ("at 06:46", "the 07:00 check", "before 09:37") doesn't count toward the 3. On 9 Oct at 03:29 Distribution had 3 open, all time-gated, so it had nothing to work on until 06:46.
3. **One concrete first task**, with a path and a done test. Look for the step after the blocker that can be done now with a placeholder. Example from 8 Oct: credits blocked the voice, so Content built all 5 videos end to end with a local macOS `say` voice (`*-draft-localvoice.mp4`, never uploaded), leaving only the voice swap.
4. **The hook rule:** "Answer every Stop-hook 'not met' with the next queue item, never 'waiting'."
5. **The usual note:** put each result where the person reads progress (e.g. the Notion note).
6. **Time stamps:** "stamp every log, queue result and note with `TZ=Australia/local date +%H:%M`" (or the person's zone). The Mac clock runs on AEDT; on 8-9 Oct 3 of 4 sessions wrote AEDT times as local after midnight, and one "fixed" a time by subtracting an hour from a wrong message stamp. Settle a disputed time from the transcript's UTC `timestamp`, never by adding or subtracting an hour.

On 8 Oct all 4 sessions were busy within about 4 min (6-15 work calls in the next slot).

## When the goal itself must change

When the session's goal is met, or blocked for the whole window:
1. Write a night goal with this skill: `GOAL-<session>-night.md`, `verify_goal.py` PASS, only unblocked work.
2. Send the path plus the order above; record the file, the PASS line and the session's ack (quoted from its transcript) in a `reroutes.md`.
3. When the person returns, they type `/goal` with that file in the session's terminal.

## When a session exits

Only then: `scripts/start_goal_session.py GOAL-<session>-night.md --name "<Project>: <Workstream> (night)" --mode <mode> --cwd <trusted dir>`. It starts a background session with a real /goal. Never start a second session while the first one is alive: they would share files and crons (double posts, double sends).

## Never

- Approve on the person's behalf: production seeds or deploys, held sends, credits, a choice they own. Route the session to other work instead.
- Edit the session's CLAUDE.md, settings or crons.
- Use the Agent tool, fork or Workflow to do the session's work.
