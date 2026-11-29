# Moving running sessions into cmux (19 Oct 2026)

On 19 Oct 2026 (21:16–21:21 local) 17 Claude sessions that ran in Warp tabs moved into cmux 0.65.1 under the same session ids. Each was stopped with SIGTERM and resumed with `claude --dangerously-skip-permissions --resume <id> '<note>'` in a new cmux tab of its group. No window took focus in 27 CLI steps.

## Procedure (one session at a time)

1. Inventory: `claude agents --json` → name, pid, sessionId, cwd for each session. Save it to a file before stopping anything.
2. Create the groups first, in the old order, with icons, colours and pins (`references/config.md`).
3. For each session:
   - Check that `ps -o args= -p <pid>` is still claude (pids get reused).
   - SIGTERM it and wait up to 20 s. If it is still alive, stop: resuming a live session would run it twice.
   - RAM gate: wait while RAM is low, 90% held or macOS memory pressure (up to 300 s; the 1-minute load at 12 on the day of this move).
   - `cmux new-workspace --name "<name>" --cwd <cwd> --group <ref> --group-placement end --focus false --command "claude <mode flags> --resume <id> '<note>'"`.
   - Log the time and the `OK workspace:<n>` line.
4. Tell each session in the note what stopped with the old process and to re-create it.

`bob restart` does steps 3a–3d for a session that is already in cmux, reusing its tab.

## What stopped and what survived

- Survived: the conversation, the session id, the name, CronCreate jobs (one session's CronList still showed them after the resume).
- Stopped: Monitors, background shells, and anything else tied to the old pid.
- The resumed process takes the Mac's time zone. Crons that were set with an offset for another zone then fire at the wrong hour and must be re-made at the local time.

## Lessons

- Move sessions one at a time and check each is idle in `claude agents --json` before the next, so a slow boot does not stack load.
- A session's Warp-specific launch configs (`~/.warp/launch_configurations/claude-*.yaml`) are now unused.
- Send the "you were moved" note as the resume prompt, not as a later message: the session acts on it as its first turn.
