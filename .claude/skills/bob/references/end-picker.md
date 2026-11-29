# End picker: how skill rule 11 is enforced

The order, 3 Nov 2026 17:21:27 local: "every agent spawned by bob has to end with a decision picker ... It should be very STRONGLY IMPLEMENTED and I shouldn't see something like this again". The failure behind it: Alpha: Dash Figma Flows already carried rule 8, and at 17:15:17 it ended a turn in text with "Do you want me to fix 1-3?". Nobody saw a question, so the owner had to follow up. A rule in text had failed, so this one runs as code.

## Where it runs

`bob _inbox wait` is already on Stop, SessionStart and StopFailure in every session (async, asyncRewake: exit 2 and stderr wake the model). Each look of that loop calls `endp_tick`, so a new `bob` reaches every live session at its next Stop, with no settings.json change and no restart. A fault in the check logs `error` and never ends the hook, since the hook also carries the door inbox. A Mac with no door still runs it, for a held session only.

## Who owes

`endp_scan` reads the last 16 MB of the transcript from the boundary: the first check on this Mac (the `since` file), or a retired session's retire row. Rows before it owe nothing, so an install wakes nobody. Sessions with a registry row owe, retired ones too: a retired session asked for work owes for that work. Unheld sessions and bob's own session don't, and neither does a session a check made (a name that starts "Bob test: "): on 16 Nov 2026 the check woke 8 of 30 such sessions in 5 min, and each asked the owner in a Bob window (esxr/bob#64). `BOB_END_PICKER_TESTS=1` in the hook's or the beacon's env holds them again, for a check of the end picker itself.

The first look at a transcript reads that 16 MB tail in a look worker (`bob _inbox lookd`). After that, `endp_scan` keeps a memo for each session (`ENDP_MEMO`: the fold at the end of the last whole line, keyed by inode and boundary), so each later look reads only the lines added since. A look that adds at most 4 MiB (`ENDP_NEAR`; 256 KB until 16 Nov 2026), for a session still held with the same registry key, name and boundary, runs in the beacon itself (`endp_look_near`). Any other look goes to the worker. The beacon runs at background priority (its LaunchAgent's `ProcessType = Background`: the efficiency cores), where a worker's start alone was 95-111 ms of CPU against 24 ms in front, and every worker look that morning was a big add: 140-164 ms a look. In place, 100 looks of 4 MiB were a median 27 ms of CPU, max 50, and the process's phys_footprint held at 14.0-14.1 MB (`taskpolicy -b`, `MallocLargeCache=0`; 6 MB looks reached 70.7 ms, so the limit stays at 4 MiB). A look holds the beacon's loop for its wall time: at load 7.5 that was a median 40.8 ms, p90 55.2, max 77.4, against 127-177 ms for a worker look, which the loop waits on in `lookd_ask`. The beacon writes the memo to `end-picker/memo.json` before it execs on new code and reads it back after. Before this, a merge cost 30 full scans, and the 03:52 row on 15 Nov 2026 measured 77.6 ms a look (esxr/bob#25). The log's `lookd` rows give `ms` for each phase (held, scan, hit) and `tick_new_max`, the most first looks in one beacon loop pass while that worker lived (esxr/bob#46's bar is 8), and `near` rows count the looks the beacon ran itself: `looks`, their summed `ms` and the longest one, `max`.

| A turn opened by | Owes |
|---|---|
| a person (typed prompt, or queued mid-turn) | yes, once it did anything |
| a background task's result, an auto-continuation | yes |
| another session | only when it used tools and sent no reply (SendMessage or `bob tell`) |
| a cron, the /goal check, a note from bob, an end-picker wake | adds nothing |

A goal that is met, failed or paused owes too. Whatever opened the turn, a last text that hands the next step to a person owes (`why: handback`, `ENDP_HANDBACK` on the first 300 and last 400 characters with code removed). Two things beat that: a turn freed by "Retire This Session (Recommended)" (or the old "Nothing more"), and a peer turn that replied. The window is 400 because the failure's question sat 256 characters from its end.

**Clears the debt:** a picker answered, chatted about or refused, a person's interrupt, and the note from `bob retire`. "Retire This Session (Recommended)" as every answer also frees the rest of that turn, and the session then runs its retire picker (`bob prune scan` and `bob prune ask`, each picker asked as is: the "Learnings" wiki-ingest question, then groups of 10+ wiki pages to prune, each question with "None (Recommended)" first and each prune question with "Decide for me" second, esxr/bob#55, #56), then `bob retire` on itself, whose note clears the rest. `bob retire` exits 3 until that picker is answered (`references/retire.md`, "Before a retire"), so the Retire pick is never the last picker before a retire. The old label "Nothing more" (until 6 Nov 2026) still frees a turn. An STE, Context or Action deny from `bob _decide hook` counts for nothing: nobody saw that picker. A picker that timed out still owes, after a 30 min cool-down.

**Puts it off:** an open /goal, or a real wait (a background task under 6 h, a Monitor, a one-shot cron, a ScheduleWakeup), unless the last text hands back or the session is closing. A recurring cron is no wait. The wait is read from the transcript, so a wait that ran out owes at the next look (300 s).

## When it wakes

A debt becomes a wake only when all of these hold, in the order `endp_tick` tests them:

1. Do Not Disturb is off (`references/dnd.md`), no `off` file and no StopFailure mark, and the transcript has been still for 15 s (the goal checker's row comes after the Stop).
2. The session isn't paused, has no picker open in Bob, and isn't busy. Status `shell` also holds it, unless it hands back or is closing: the shell's end wakes it anyway.
3. At least 90 s since this session's last wake for this debt.
4. A person is at the Mac: HIDIdleTime under 120 s and the front app not loginwindow (rule 8). `hid_idle_s()` reads the idle time in process from the HID system state (CoreGraphics event source state 1), which agrees with ioreg's HIDIdleTime at the lock screen too; the combined session state (0) stopped counting input there and read 2395 s more (esxr/bob#212, 21 Nov 2026). `ioreg` is the fallback. Nobody there: it looks again every 30 s.
5. It wins this Mac's 45 s slot (`gate-*`), so a person who comes back gets one window at a time.

A picker denied by Do Not Disturb counts as no ask, like a lint deny, so the debt stays and wakes after the lift. After 5 wakes with no picker it logs `gave-up`, sends a macOS notification and waits 30 min, then starts again. It never takes focus. The window comes from Bob when the session opens its picker.

## An ephemeral session

`bob _reap` writes `<session id>.closing`, tells the session that it is closing and needs its end picker, then keeps the tab open while the debt stands. Each end picker in that time ends in 5-30 min like every picker (esxr/bob#54); the tab's hold is not a picker's limit. It stops holding on retire, a closed tab or the off file. The hold's cap is 24 h, or 2 h for a worker under a governor because it holds one of the governor's slots. At the cap it logs `closed-unasked`, shows a notification, and its note to `reports_to` says the picker went unanswered.

## Commands and files

- `bob endpicker [--json]`: each held session and whether it owes, is put off or is clear. `--scan TRANSCRIPT [--since EPOCH] [--closing]` prints one transcript's verdict.
- `~/.local/state/bob/end-picker/log.jsonl`: `wake`, `gave-up`, `closed-unasked`, `error`.
- `~/.local/state/bob/end-picker/off`: the owner's off switch; `bob doctor` fails its row while it exists, and warns when Stop has no `bob _inbox wait` (a Mac with no `bob seed --install`). No session makes this file.
- Env for tests: `BOB_ENDP_PRESENT`, `BOB_ENDP_SETTLE`, `BOB_ENDP_TICK`, `BOB_ENDP_GAP`, `BOB_ENDP_GATE`, `BOB_ENDP_HOLD`.
- Tests: `BOB_TEST_ONLY=endpicker tests/run.sh`; `tests/endp_fixture.py` writes a transcript from short codes.

## Transcript shapes it reads (Claude Code 2.1.317)

- Turn end: `system` rows `stop_hook_summary`, then `turn_duration`.
- Prompts carry `turnOrigin` (human, peer, scheduled, task_notification, auto_continuation, system) and `origin.kind`. A wake reads `<summary>Stop hook feedback` plus `Stop hook blocking error from command "Stop": <stderr>`, and that stderr can start `[bob tell] from X` or `[cmux agent message] from X`. Only the exact name `bob` or `bob retire` is bob's note: `bob: alpha` is a governor, so a peer.
- Mid-turn delivery: attachment `queued_command`.
- `goal_status`: sentinel alone or blank is open, `met` is ended, `failed` is failed. A paused goal is a `system` `informational` row that starts "Goal paused".
- Answered picker: `toolUseResult.answers`. Denies are `is_error` rows, read by their words. While a Bob window is open its `tool_use` isn't on disk yet, so the check reads `decide/<sid>/<tid>.json` instead.
- `~/.claude/sessions/<pid>.json` `status`: a paused goal's panel also reads `waiting`, so `waiting` can't excuse a session.

## Limits

- Only sessions bob holds. A session outside the registry has no check until it is adopted.
- Running code stays old until it restarts. A `bob _reap` that began before an update never holds (3 Nov 2026: Alpha: Brain Dash Tools closed at 19:46 on its old reaper, 3 min after the land). A `_inbox wait` starts again on a changed bin/bob by itself, as the same pid, about 2 ticks after the change: a child (`bob _inbox drain`, one hook at a time) checks the new file first, a file that fails gets a `.bad` mark in `~/Library/Caches/bob` and every hook keeps its old code, and each try is a `hook_again` or `hook_again_failed` row in `end-picker/log.jsonl` (13 Nov 2026, 0a20de4f0). A hook that began before that commit still runs the old check until its session's next Stop.
- Codex sessions aren't covered: they have no Claude hooks.
- A peer turn answered by SendMessage owes nothing, on purpose. It keeps a session's reply to its governor from becoming a window on the owner's screen ("STOP BOTHERING ME FOR SMALL DECISIONS").
- A cron turn or an open /goal's turn owes only on hand-back words, which a regex reads. A question in other words waits for the turn or goal to end.
- A false hand-back match costs one picker, which "Retire This Session (Recommended)" clears.
- A tab closed by hand or `bob retire --stop` leaves `<session id>.closing` behind, since its reaper ends with the tab. If `bob reopen` brings that session back, an open /goal or a wait no longer puts its debt off.
- `_inbox wait` has a 23-day hook timeout (`INBOX_WAIT_S`, 2,000,000 s; 24 h before 11 Nov 2026): with the person away for longer, the debt waits for the session's next Stop.

Live proof: `proofs/endpicker/live-2026-11-03.md`.
