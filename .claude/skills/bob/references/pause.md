# Pause: park a session where it stands

`bob pause` holds a session's turns for a while: a heavy job on the Mac, a person's review, a test window. The
session keeps its pid, crons, `/goal`, context and queued messages, and goes on from the same place at
`bob resume`. Design and the 13 wake sources it was tested against: `proofs/pause/design.md` (GOAL-pause G1).

## Commands

- `bob pause "<name>"... [--reason R]` or `bob pause --all [--reason R]` (all but the caller).
- `bob pause "<name>" --group G`: first move the tab into the cmux sidebar group G (made if missing), then pause.
  The record keeps `group` and `group_was` ({name, ref}), and `bob resume` puts the tab back in `group_was`.
  Token Saving Mode parks with `--group retired`: the group is made like Shared (`external_id bob-retired`, a
  generated anchor, pinned, `moon.zzz`, `#8A8F98`). A tab that is already in G isn't moved.
- `bob resume "<name>"...` or `bob resume --all`.
- Bob.app: the node menu's "Pause", beside "Terminate…"; a paused node offers "Resume" and draws a violet dot with a
  pause sign (`references/app.md`). Headless: `Bob --action pause|resume --node NAME`.
- Record: `~/.local/state/bob/paused/<session id>.json` (state, pid, pgid, shell, the crons and `/goal` at the
  freeze, reason, by). Registry rows `pause` and `resume`. Roster status `pausing`, then `paused`.
- The record's crons come from the transcript's CronCreate and CronDelete calls, so a one-shot that already fired
  stays listed (a pause row read `"crons": 4` while CronList held 3). Read the session's own CronList for the jobs;
  resume doesn't re-create anything from the list.

## How it freezes

1. Wait for the session's next idle moment: its session file reads `idle` (or `shell`, a background job running
   between turns) for 5 s in a row. A busy session, and the caller itself, park through a detached `bob _pause`
   watcher; roster reads `pausing` meanwhile. A session whose turn never ends never gets that moment: on 26 Oct
   2026 3 Multipeer Figma children read `pausing` for 28 min while they made 67, 76 and 98 calls. When `pausing`
   lasts more than a few minutes and the session's call count keeps rising, the pauser sends Esc to its tab to end
   the turn, then reads roster and `ps -o stat=`: Esc at 18:22:46, all 3 paused by 18:23:42 (central 84f09b17).
   A caller with an open `/goal` never idles either: the goal Stop hook re-prompts at each turn end. To park it, start
   a Bash `run_in_background` job `until [ ! -f ~/.local/state/bob/paused/<sid>.json ]; do sleep 30; done`, then end
   the turn: the live job defers the goal check-in, the session reads `shell`, and the job's exit at `bob resume`
   wakes it. On 26 Oct 2026 Alpha: Ops Logins read `pausing` from 18:12:06 through 3 re-prompts and paused at
   18:13:14, 6 s after the turn that started the job ended; it woke at the 20:37:17 resume (central c835b77d).
2. `kill -STOP <tab shell>`, then `kill -STOP -<claude pgid>`. Resume is the reverse: `kill -CONT -<pgid>`, then
   `kill -CONT <shell>`. A session in tmux (`references/cli.md`, "Sessions run in tmux") has its own
   `tmux -L bob-<slug>` server in the record's `shell` place: tmux sends SIGCONT to a pane it sees stop, so the
   server is stopped first. On 27 Oct 2026 the first pause under tmux recorded `paused` at 15:56:56 while claude read
   `S` in `ps`; with the server stopped first, claude and the server read `T` for 67 s (15:58:05-15:59:12) and the
   transcript grew 0 bytes over 25 s of it.
3. Read the session file again: a `statusUpdatedAt` later than the read means a turn started in between, so continue
   it and wait for idle again.

Keys typed into a paused tab are dropped at resume. A frozen claude leaves its terminal raw, so each key waits in
the tty (in each tmux client's tty for a tmux session) and reached claude all at once at SIGCONT: two Ctrl-C typed
into the paused Bob: Token Saving tab ended its claude at the 27 Oct 2026 21:05:45 resume, and the repro ended a
bare and a tmux test session 1 s after resume (`proofs/app/token-saving-3/G2.md`). The freeze puts the ttys in the
record (`ttys`); the thaw flushes them (TCIFLUSH) before the SIGCONT, and the resume prints `keys_dropped`
({tty: bytes}) when it dropped any. 5 pause, Ctrl-C, resume cycles each on a bare and a tmux session on 28 Oct 2026
kept the same pid and got a reply every time.

`bob resume` exits 3 and leaves a frozen session frozen, with its record, when another live claude in
`claude agents` runs the same session id: a copy started from its transcript while it was frozen (Alpha: Ops on
28 Oct 2026: frozen pid 16391 and live pid 13775 on one session). Continuing it would put two claudes on one
transcript; end one of them first. Token Saving's switch off goes through `bob resume`, so it skips that row too.

Such a copy's record doesn't speak for the live session (since 30 Oct 2026): the roster's status, `bob restart`,
`bob retire`, `bob move`, the offer's `movable` and `bob _reap`'s time box pass the live claude's pid to
`pause_state`, and a record that names another pid reads as no pause. Bob: App's record of pid 49955 (paused 27 Oct
2026 20:05:00) kept the roster at `paused` while the session ran as pid 87516, and a retire would have stopped the
session and then continued the copy. To clear one, SIGKILL the frozen copy (a SIGTERM waits while it is stopped),
send SIGCONT to its stopped tab shell so it reaps the zombie, then delete `paused/<sid>.json`.

Stop the shell first. Job control (SIGTSTP, or SIGSTOP to claude alone) makes zsh print "suspended" and take the
terminal; resuming then needs `fg` typed into the tab, which cmux refuses as a draft, and keys sent with `send-key`
arrive as kitty-protocol text that zsh runs as commands (design.md, runs 1-2). A `claude --bg` session has no tab
shell: stop and continue its process group only.

## What it holds, and what doesn't stop

| Source | While paused | At resume |
|---|---|---|
| Recurring cron | 0 fires | missed slots collapse into 1 fire |
| One-shot cron due in the window | no fire | fires once |
| `/goal` Stop-hook checker | 0 `goal_status` records | runs after the next turn, same goal |
| SendMessage | the sender reads "Failed to send" after 10 s; the message is held | arrives |
| Door message (`bob tell --host`) | the file stays in `door/inbox/<name>/` | the inbox hook claims it |
| `cmux agent message` | "Queued" | arrives |
| Background Bash or Monitor | the job runs on in its own process group | its notice arrives once |

Measured on 23 Oct 2026 (GOAL-pause G3, `proofs/pause/G4-run.md`): "Bob test: pause" was paused for 3775 s
(00:40:12-01:43:13) with a `*/10` cron, a one-shot due at 01:10, a `/goal`, a held SendMessage and a door message.
The window held 0 transcript records. At the resume, the tick fired once, the one-shot fired once (33 min late), both
messages were enqueued at 01:43:13, and the first `goal_status` named the same goal; pid 95627 and its start time were
unchanged. Bob.app's Pause and Resume (headless `--action`) wrote the same registry rows (`proofs/pause/G4/live/`).
A job that must run on time can't sit in a paused session.
Token Saving doesn't read a session's promises: on 27 Oct 2026 it parked Theta at 21:08:18, 10 min after an
owner's answer that set a link ask for 21:20, and that one-shot fired at the 29 Oct 14:43:29 resume, 41 h 23 min
late. After a resume, take each time promised to the person as broken: read the live state, and ask again with new
times (central note 116a15c8).
A one-shot that sends fires at the resume too, however late: on 29 Oct 2026 an overnight rest round's resume
at 08:54 fired every job due in its 6-hour window in one burst, and a send-flagged one-shot due 03:31 ran at
09:08:56. Before a pause, read each one-shot due in the window by its prompt's keyword flags, and re-arm or drop
any send that must go at its time (central note a993464a).

bob's own wakers read the record and skip a paused session: `bob _rename`, `set_goal.py`, `bob _reap` (its deadline
moves by the paused time), `bob offer`. `bob restart` exits 3 ("bob resume it first"); `bob retire` continues it so
its SIGTERM lands. `claude agents` and the session file still say `idle`, so read the roster or the record, never
those two, to tell whether a session is paused. A resume or a retire removes the record but leaves `paused/<sid>.lock` and
`paused/<sid>.log`: a lock and a history, not a park, so don't count them as leftovers (wiki
`note-retire-paused-session`).

## Rules for other sessions

- A `paused` or `pausing` session isn't idle: never whip, nudge, restart or retire it, and never count its silence
  toward the stalled-3-turns rule.
- "Failed to send" to a paused session is held, not lost: don't resend. Pending SendMessage connections cap at
  `kern.ipc.somaxconn` (128).
- Pause stops turns, not work already started outside a turn: pause after a heavy background job ends, or stop the
  job itself.
- A reboot or a cmux restart (an update counts) ends a pause: the session comes back under a new pid in state S, roster
  reads it idle, and its record still names the old pid. Whoever paused it runs `bob pause` again. After either, compare
  each record in `~/.local/state/bob/paused/` with `bob roster`. On 24 Oct 2026 Associate: Beta came back unpaused
  after the 15:50 reboot (re-paused at 16:14:47) and after the cmux 0.65.2 update at 18:08 (pid 49253, re-paused at
  18:44:58; central d089402).

## Prove a paused window

- `proofs/pause/G3/check.py PAUSED RESUMED [SECS]`: in the window, 0 `assistant`, 0 `scheduled_task_fire` and 0
  `goal_status` records; in the SECS after the resume, the enqueues, fires, `goal_status` and tool calls.
  `proofs/pause/G1-probe/window.py SID FROM TO` lists every record in a window.
- `bob arrival "<8+ chars>" --session NAME` for when a held message landed; `bob fires NAME` for the catch-up fire.
- `ps -o stat=,lstart= -p PID`: `T+` while paused, the same start time after the resume.
- `lsappinfo front` before and after each step: pause and resume type nothing and open nothing.
- Print a record with Python, never `echo "$(cat record.json)"`: zsh's `echo` turns the JSON's `\n` escapes into
  newlines, so the log no longer parses (proofs/pause/G3/run/00-pause.txt).
