# bob with no cmux: `BOB_TERM=bg`

Opt-in since 23 Oct 2026 (GOAL-cmux-free G2; design and candidates in `proofs/cmux-free/scenario-a.md`). With `BOB_TERM`
unset or `cmux`, every command runs as before. With `BOB_TERM=bg`, a bob session is a `claude --bg` session owned by
Claude Code's daemon: no terminal, no tab, no window, and no cmux call from bob. Any other value exits 2.

## What each command does under `BOB_TERM=bg`

| Command | Under bg |
|---|---|
| `bob spawn <group> "<name>" --goal G` | `claude --bg --settings '{"env": …}' -n NAME --model … --effort …` from the cleaned env; waits up to 30 s for `claude agents` to list it with a session id and a pid; sets the /goal through `claude attach` in a hidden pty (`/goal ` as keys, the body as a bracketed paste, Enter) and checks "Goal set:" in the transcript; the reports-to note goes in the same way after it. Group and pills go in the registry `spawn` row (`term: bg`). `--dry-run` prints `command`, `env` and `settings_env` (`set`, `emptied`), and `reaper` with `--ephemeral`. |
| `bob spawn … --ephemeral 45m\|goal` | Needs the door folder (the notes go through the inbox hook; exit 3 with none on macOS; off macOS bob makes it). After the goal is set, spawn starts `bob _reap <name> … --session-id <id>` detached (its own process group, `BOB_TERM=bg`, no `CMUX_` variable); no tab shell owns it, so it ends when the session has been gone 360 s. The spawn row holds `ends`, `reaper_log` and `reaper_pid`. The wrap-up, goal-failed and "Your /goal ended" notes go to the session's inbox and the ended note to the reports-to's (`inbox_put`, from `bob`); at the end it runs `claude stop` (as retire) and logs `claude stop <id>: pid N gone after S s`; the `expire` row has `term: bg`. |
| `bob roster [--json]` | Rows from `claude agents --json` (bg and terminal sessions), the group and pills from the registry, `/goal active` from the transcript, `term` bg or tab, `stopped_on` (below), and `group_icon` and `group_color` from the newest spawn row of the group (Bob.app's group node tints its SF Symbol with them). Model and effort come from `ps`, else the spawn row: a claimed spare's args are only `claude bg-spare --bg-spare <sock>`. A paused session reads `paused` or `pausing`. |
| `bob tell "<name>" "text"` (no `--host`) | Writes the message to `door/inbox/<name>/` (`inbox_put`, `local: true`); the session's `bob _inbox wait` hook delivers it as a Stop-hook block (asyncRewake), with "Reply with SendMessage (to: …)". Linted as a door message. Needs the door folder: on macOS `bob door` makes it; off macOS bob makes `door/inbox` itself (mode 700), and with no kqueue there the wait hook looks at the box each 10 s tick (esxr/bob#167). |
| `bob retire "<name>"` | Takes it off work and leaves it up: a group row puts it in `retired`, the note comes through its inbox hook, and `bob _retire` clears its /goal through `claude attach` (`retire.md`). A session in a terminal exits 2 (retire it with `BOB_TERM=cmux`). |
| `bob retire "<name>" --stop` | Continues a paused session first, then `claude stop <id>`, then waits up to 20 s until both the listed pid and the original pid are gone. A session in a terminal exits 2 (retire it with `BOB_TERM=cmux`). Never the caller. |
| `bob restart "<name>" [--prompt T] [--busy-ok R]` | Exit 3 while paused ("bob resume it first"), while busy without `--busy-ok`, or when the flags the job was started with (`~/.claude/jobs/<id>/state.json`, `respawnFlags`) hold another `--model` or `--effort` than the role's (rule 7): a resume can't change them. Else `claude stop <id>` (waits for the pid to end), the RAM gate, then `claude attach <id>` in a hidden pty, which resumes the same session id under a new pid with those flags, and the note (`--prompt`, else the restart note) as a bracketed paste and Enter. An open /goal comes back by itself (a `goal_status` written after the restart); when two idle reads 3 s apart find none, `/goal` is typed the same way. |
| `bob share "<name>" --host "<Mac>"` | A session in a terminal exits 2 (`claude attach` opens only background sessions: share it with `BOB_TERM=cmux`); no door folder exits 3 before the other Mac is asked. The ask goes out as without bg (`remote_spawn`; `--dry-run` adds `term: bg`). On a yes no tab moves: the `share` row's group (Shared) is the group roster reads, the note goes to the session's inbox from `bob`, and `bob _rename - <sid> <old> <new>` starts detached with no `CMUX_` variable and no cmux folder on PATH (log `~/.local/state/bob/share/<slug>.log`). |
| `bob _rename - <sid> <old> <new>` | Waits for two idle reads 3 s apart, no `claude attach` client open on the session (a person may be typing; checks again every 30 s) and no unread message in the old name's inbox (one left there strands once the hook reads the new name's; every 4 s). Then a hidden `claude attach` types `/rename ` as keys, the name as a bracketed paste, and Enter. Done = the transcript's `custom-title` record with the new name; then a `rename` row with the old row's group, role, model and effort and `term: bg`, and `follow_rename` moves the reports-to rows and the master bob. |
| `bob connect "<a>" "<b>" --context T` | A side on this Mac gets its note in its inbox (`inbox_put`, from `--from` or the caller), `via: inbox`. A name `claude agents` doesn't list, or no door folder, makes that side `ok: false` and the other side still gets its try (exit 4). A side on another Mac goes through its door as without bg. |
| `bob groups [--json]` | The groups of live sessions (`bg_rows`), members by name, icon and colour from the newest `spawn` row of each group (`spawn --icon/--color` records them; there is no sidebar to set them on), `ref` and `is_pinned` null, `term: bg`. Sessions with no registry group are left out, as cmux lists only real groups. |
| `bob move "<name>" --to bg\|cmux` | The same session, same id, between its tab and `claude --bg`: "Move between backends" below. |
| `bob restore [names] [--dry-run]` | After a reboot or a logout: cmux puts its own tabs back, and nothing does that for `claude --bg`. Resumes each session bob last ran under bg that no retire or expire ended and whose claude is gone, with `claude attach ID` under its own id, then types the restore note and its /goal back. A live one has its /goal read; a paused one is left to `bob resume`; a name a newer live session took, or an id with no transcript, is skipped. Exit 4 when one did not come back. |
| `bob tail "<name>"` | The transcript's last lines, door messages included (`from Bob app` for Bob.app's pane and Tell). |
| `bob help`, `bob spawn` | Say session where cmux says tab: "each a claude --bg session in a named group", "new claude --bg session", "resume the same session \| stop it", "a session named X already exists" (since 26 Oct 2026). |
| SendMessage | Works as in cmux: the daemon's sessions have the same sockets. |

`bob doctor` under bg makes no cmux call: it checks `claude --bg`, the Claude daemon (one that is down is fine: the next
`claude --bg` starts it) and that `claude agents --json` reads. A person sees a bg
session with `claude attach "<name>"` in any terminal (Ctrl+Z detaches).

Read a bg roster with care (25 Oct 2026, `proofs/backends/compat-run.log`). It lists every stopped agent job as
`blocked` with no pid: 106 of 131 rows were Bob.app's ended "Bob" jobs. It names groups by registry name ("bob", with no
icon), so `--group "🤖 bob"` leaves out tab sessions whose registry row says "bob". It took about 11 s, against 0.13 s
for `claude agents --json`: `goal_open` reads each live session's whole transcript twice (25 rows, 4.3 GB, 10.4 s),
and the ended rows cost 0.13 s (`proofs/backends/roster-time.log`). A plain roster lists a bg session only by a tab it still has.

## Typing into a bg session through `claude attach`

bob types into a bg session only through a hidden `claude attach <id>` in a pty (`attached`): `/goal` at spawn and
restart, the restart note, and `/rename` at share. A slash command goes in as keys, its argument as a bracketed paste,
then Enter alone: one paste of "/rename name" is plain text in the prompt. Type only at an idle moment (two idle reads
3 s apart). Never type while a person has their own `claude attach` open on the session (`attach_clients`, from `ps`):
the keys land in their draft. A message left unread in the old name's inbox is stranded once the session's hook reads
under the new name, so `_rename` waits until the hook has handed it over.

Detach by SIGTERM to the attach client, then keep reading its pty until it ends (SIGKILL after 10 s). The client writes
its exit screen to the pty, and a pty nobody reads fills: on 23 Oct 2026 the first live share's `claude attach` sat in
`write()` (`sample`: `__write_nocancel` on its ttys), so `_rename` never returned, the `/rename` had landed but no
`rename` row was written and roster read "(no group)". `attached()` has drained since (repro: HEAD b172477 still in
`attached()` after 8 s, the fix back in 1.2 s; the fake `claude attach` in tests floods 256 KB on SIGTERM). Live with
the fix: `_rename` exit 0 in 14.2 s, the `/rename` typed 10 s after the call, `custom-title` and the `rename` row
(group Shared, `term: bg`) 5 s after that, 0 attach clients left, 0 cmux calls (`proofs/cmux-free-bg/g3-live.log`).
A `_rename` that hangs leaves the session renamed in its transcript only: kill it, check no attach client is left on
the session, and run `BOB_TERM=bg bob _rename - <sid> "<old>" "<new>"` by hand; once the title already reads the new
name, it writes the row and returns.

## The daemon env trap

A `claude --bg` session does not run with the env of the call that started it. The daemon (`claude daemon run`, parent
launchd 1) keeps pre-started spares and hands one out; the spare's process env is the daemon's own, and Claude Code
says so in its binary: "[bg-spare] environment variable - X was not applied to this background session". On 23 Oct 2026
the daemon had been started by a claude in a cmux tab, so probe a (env only on the call) ran with 51 `CMUX_` names,
another tab's `CMUX_WORKSPACE_ID`, no `RC_STATE_DIR` and no auto-compact window.

The fix bob uses: pass the env in `--settings '{"env": {…}}'`, which Claude Code applies to the session it hands out.
`bg_settings` puts in bob's variables (`RC_STATE_DIR`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, …), `BOB_TERM=bg`, a PATH
with no cmux folder, and an empty value for every `CMUX_` name of the caller and of the daemon (`daemon_env_names`:
`claude daemon status` → `pid:` → `ps -E -ww`). Probe b, spawned this way: 0 `CMUX_` values in its shell and its hooks,
its own `RC_STATE_DIR`, auto-compact 600000.

- Read the env a session really has from its Bash tool or a hook child (`ps -E -ww -o command= -p <hook pid>`), not
  from `ps -E` on the claude pid: that shows the spare's process env, which is still the daemon's.
- Never run `claude daemon stop` or restart the daemon to clean its env: it ends every other session's bg work.

## A resume with flags is a copy

`claude --bg --resume <id>` does not resume a stopped background session: it starts a copy under a new id, with the
conversation so far. Claude Code 2.1.308 says "background session f7ff9dbb keeps its own saved options, so the flags
you passed started a copy as 1c91c82e". On 23 Oct 2026 it did so with the role's flags (1c91c82e), with only a prompt
(76cae243), and with no flag at all (9ce02d9d, though the note says the bare form continues the session). A copy is a
second live worker on the same goal: 1c91c82e ran the probe's next step and wrote its line into the probe's file.
`claude stop` says "Its conversation is kept; resume it later with `claude attach <id>`", and that is what resumes the
same id: f7ff9dbb came back as pid 25801, then 29094 under `bob restart` (`proofs/cmux-free-bg/g1-live.log`). The
saved flags (mode, `--model`, `--effort`, `--settings` with its env, `-n`) are in the job's `state.json`. A claimed
spare's `ps` shows none of them; read the model from the transcript's newest non-`<synthetic>` assistant `model`.

## Move between backends

`bob move "<name>" --to bg|cmux` (since 25 Oct 2026) moves one session between its cmux tab and `claude --bg` and
keeps its session id. It moves only between turns, since SIGTERM or `claude stop` in the middle of a turn ends that
turn. It exits 3 for the session running the command, a paused one (`bob resume` it first), one whose turn has not
ended, two live sessions with the name (a copy: retire or rename it), and `--to cmux` from a process that can't reach
cmux. It passes the pipe and RAM gates before the stop, as restart does, so a refusal leaves the session where it
was. Then it types the /goal again with a note on what stopped with it, and prints one JSON line. The steps below are
what it runs. A session a person started (`origin` terminal in its registry row, an adopted one) keeps its own model
and effort on the resume (`own_flags`: its launch flags, else its last turn's model), not its role's; `bob adopt --run`
is the same move for a session bob did not start (codex.md). `proofs/backends/move.py` ran them by hand, and `switch.log` logs 3 live moves of 61188d1b, each with
the same id.

"Between turns" reads a bg job's own `tempo` in `~/.claude/jobs/<id8>/state.json` (idle, working, blocked).
`claude agents` lists a session as busy while a background shell of its runs, and a terminal session's
`~/.claude/sessions/<pid>.json` says `shell` then: bob reads that as idle (on 25 Oct 2026 a wait job made a move
refuse). A stopped job is never idle, since attaching it would start it again.

**cmux tab → bg.** SIGTERM the claude in the tab (bob's `stop()`). The tab and its shell stay open. Then:
- If the session never ran as bg, `~/.claude/jobs/<id8>/state.json` has no `respawnFlags`. In that case, run
  `claude --bg --settings '{"env": …}' <mode> --model … --effort … -n NAME --resume ID` from `bg_clean_env`, as spawn
  does. This kept the id (move 1, pid 3237 → 80166).
- If it ran as bg before, run `claude attach ID` in a hidden pty until `claude agents` lists the id with a new pid,
  then detach. The flags form starts a copy here ("A resume with flags is a copy"). On move 3 it started c59f1ef6 and
  Claude Code said "background session 61188d1b keeps its own saved options". `claude stop` the copy, then attach.

**bg → cmux tab.** Run `claude stop ID` and wait until the pid ends. Then paste restart's line (`session_env` + mode,
model and effort flags + `-n NAME --resume ID`) into the tab's shell with `cmux send --paste`, then `\r`. This kept the
id (move 2, 80166 → 43715). The session needs a tab with its name: a session born in bg has none, so make one first
with `--focus false`.

**After each move:**
- The /goal: a resume writes no goal record, even when the footer says `/goal active`, so `bob move` types it again
  (`typed_goal` through attach for bg, `type_goal` for a tab) after the turn ends. Check the `goal_status` record.
- Crons keep their ids. A fire that falls while the session is down is lost (12:49:30 and 12:53:30 on move 3), and the
  move ends background shell jobs such as a wait job: start them again.
- Prove the move with `bob fires --task ID NAME` (a fire after it) and a nonce sent with SendMessage each way
  (`bob arrival`).
- A session that moved to bg keeps its old tab, and roster and the graph find it through that tab (with a stale
  `workspace_ref`). `BOB_TERM=bg bob retire --stop` stops it but leaves the tab (`tab_closed` false); a plain
  `bob retire --stop` then closes the tab.

## Prove a bg session end to end

Use this for a live probe of a bg part, such as a pane, a Tell or a move. G1 and G3 of GOAL-backend-build ran it this way,
and `proofs/backend-build/g3/tell.log` is the log it gives.
1. Check that RAM held is under 90% (`bob doctor`) and read `lsappinfo front`. Write a small goal for the test session first (its own
   folder under /tmp, a file it writes `start=`, `ack=NONCE` and `released=` lines to). The test session's name starts
   with "Bob test: build".
2. `BOB_TERM=bg bob spawn "<group>" "Bob test: build <part>" --goal GOAL.md --reports-to "<you>" --cwd <repo>`. The spawn
   takes about 25 s, and `bob arrival --session NAME <goal text>` shows its first record.
3. Send each message with its own nonce, such as `nonce=p1`. Wrap each command in `proofs/backends/probe.py run ROW -- CMD`
   so the log gets its exit code, output, HEAD and front. Then use `bob arrival --session NAME nonce=p1` to find the
   message's `queue-operation:enqueue` time and its `from=`.
4. Read the session's file for the acks, then `bob retire --stop NAME`. retire takes no `--reason`: on 26 Oct 2026 it exited 2
   for one. Read `lsappinfo front` again, and read `bob roster`, which no longer lists the session.

## A turn that stops on an API error

The StopFailure hook (`bob _inbox wait`, from `bob seed --install`) writes `~/.local/state/bob/stopfail/<sid>.json`
with the error Claude Code names (rate_limit, overloaded, billing_error, server_error, ...) and its details. The roster
shows the session as `error`, with `stopped_on`. A turn that ends well (Stop) clears the mark, and so do `bob restart`
and `bob retire --stop`. `bob restart NAME` resumes the session under its id with the error in its note. bob types no
"continue" (rule 8: it would read as the owner at the Mac). In a tab, cmux's own agentAutoResume may type one, and bob
leaves that as it is. Bob.app posts the mark as a `bob-offer-hook-` notification while its graph window shows (`HookNotes`).

`bob autoresume [--json]` (esxr/bob#6 G1) lists the live sessions a login could start again: a mark of rate_limit or
billing_error ("limit") or authentication_failed ("logout") on an idle turn. A mark on a session that waits on a person
(`waiting`), works (`working`) or has exited (`exited`) is counted, not flagged; server_error and overloaded are left out.
It writes `~/.local/state/bob/autoresume.json` ({ts, stopped, not}). Test section "## autoresume".

A login wakes those sessions with no typing (G2-G3), with no clock or LaunchAgent. At such a stop the hook records the
login hash (`claude auth status --json`: email, org and loginExpiresAt, hashed; a token refresh leaves it alone) in the
mark. The session's waiter then stays alive even without a door and adds a kqueue watch on `login.keychain-db` (a new
file after a delete or rename). It looks once at the start and then only on a keychain event: a quiet tick costs no read
or stat. On a write, one waiter (under `autoresume-login.json`'s lock) reads the login. A new one is logged "login seen
(account-N)" and probed once (`claude -p` on haiku, 60 s): "account valid", or "probe failed ...: no resume". Then each
stopped session whose mark holds an older login wakes once per login: its hook exits 2 with "bob: a new login made the
account valid again (account-N). Your last turn stopped on ERROR at HH:MM: finish it." A session whose Stop hook is the bob-wait stub gets the same from the beacon's shared waiter (`waiter_serve`): one keychain watch for all such sessions while any holds a mark, and the looks on a side thread, so a probe never holds up the other sessions' wakes; the thread writes a byte to a pipe in the waiter's kqueue, so the wake goes out at once (bob-78: within the look's claude time + 50 ms). A Python hook that rc52's `stub_handoff` turns into the stub keeps its mark, and the waiter keeps it. The log is
`~/.local/state/bob/autoresume.log`: no email, token or account name, only account-N. Tests: `BOB_CLAUDE` (a stub
claude), `BOB_KEYCHAIN` (a file).

A limit stop can leave the session in Claude Code's limit menu ("/rate-limit-options": "1. Stop and wait for limit to
reset / 2. Wait here, then continue automatically at <reset> / 3. Switch to usage credits"); its file then reads
waiting, `waitingFor` "dialog open". On 26 Oct 2026, 21 of 42 tabs sat there after a /login, and a wake can't reach a
session behind it. So a rate_limit or billing_error mark with that dialog set within 120 s of the mark (`ar_menu`) is
flagged too, `menu: true` ("(in the limit menu)" in the text); a wait with no dialog, a dialog opened later, or a
dialog after a logout mark stays `waiting`. On a new, probed login `ar_menu_close` reads the session's own screen (its
tmux pane by TMUX and TMUX_PANE, which any process of the user reaches, the beacon's waiter too; else its cmux surface,
which only a process cmux started can read) and presses one Enter only when it shows "❯ 1. Stop and wait for limit to
reset". It types no word and never picks option 3, which spends. The wake goes out once the file reads idle (5 s,
`BOB_AR_MENU_WAIT`): "menu closed (NAME): Enter on option 1", then "resumed". Otherwise the log says why there was no key
or no wake, and the next keychain write looks again; a menu still open after its Enter gets no second key until the
next login (`menu_keyed`, 1 Enter a session per login). A cmux tab with no tmux, whose waiter is the beacon, gets no key.
Test section "## autoresume menu" (stub tmux and cmux).
Posting moves no front, but a person's click on the banner does: macOS brings a `dev.bob.helper` app to the front,
and it may pick any running Bob, the windowless feed too (26 Oct 01:07:56, `proofs/backend-build/g3/notify.log`). So
prove a post by attribution (launchservicesd SETFRONT pids, usernoted "Bringing app"), and post no test banner while
another session measures Bob's starts.

## Bob.app and bg sessions (since 26 Oct 2026)

A bg node has a dashed ring, and its card reads `[status] · bg · group · Mac`, plus "stopped on X". "Show Session…"
zooms the graph to its card, which runs `claude attach` for a Claude bg session once it is 360 pt tall (since 2 Nov
2026; from 27 Oct to 2 Nov a pane at the window's right did this, `app.md`, "Session pane"). Tell writes bob's inbox for it (`Bob --pane-send`), and the Stop hook
delivers the message. Terminate runs `/usr/bin/env BOB_TERM=bg bob retire NAME` for it. Details: `app.md`.

## Which `claude` runs

From inside a cmux tab, the first `claude` on PATH is cmux's shim (`~/.cmuxterm/cmux-cli-shims/<id>/claude`), which
execs `/Applications/cmux.app/Contents/Resources/bin/cmux-claude-wrapper`. Under `BOB_TERM=bg`, `claude_bin()` skips
every PATH folder with "cmux" in it, so `claude --bg`, `attach`, `stop` and `daemon status` run `~/.local/bin/claude`
and no cmux file executes. The default mode still takes the shim (tests "under bg, claude is not cmux's shim…" and
"without BOB_TERM, claude is still the first on PATH…").

## Prove a session has no cmux

Run all three; save the output with times in the proof.

1. Ancestry, walked to pid 1 (zsh; `$p` is the session's claude pid from `claude agents --json`):
   `p=<pid>; while [ "$p" -gt 1 ]; do l=$(ps -o pid=,ppid=,comm= -p $p); echo "$l"; p=$(echo $l | awk '{print $2}'); done`
   Expected: `claude bg-spare` → `claude bg-pty-host` → `/Users/<user>/.local/bin/claude` (the daemon) → 1, and no line
   with cmux.
2. The env the session works with, written by the session itself from its Bash tool:
   `env | /usr/bin/grep -c '^CMUX_[A-Z0-9_]*=.'` → 0, plus `BOB_TERM`, `RC_STATE_DIR`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`.
3. A hook child's env: find its `bob _inbox wait` (`pgrep -f "bob _inbox wait"`, keep the one whose `ps -E -ww` holds the
   session's `RC_STATE_DIR`), then count `CMUX_` names with a value → 0.

Read `lsappinfo front` before and after each live run, and at each step, each read with its `date +%T` and a
`lsappinfo visibleProcessList`. A front app of "loginwindow" means the screen is locked (`CGSSessionScreenIsLocked`),
not a focus steal. Two reads can't say the front "stayed" anything: read every change in the run's window from the
unified log, with what came before it:
`/usr/bin/log show --style compact --start '<start>' --end '<end>' --predicate 'eventMessage CONTAINS "SETFRONT" OR (process == "WindowServer" AND eventMessage CONTAINS "digitizer event") OR (process == "Dock" AND (eventMessage CONTAINS "activate window" OR eventMessage CONTAINS "from mode .none"))'`.
Each launchservicesd `SETFRONT: pid=<new> … oldFrontPid=<old>` line is one change. Trackpad touches (`Touching=1`)
in the 1.5 s before it, or Dock's Mission Control opening ("from mode .none to .showAllWindows") and "activate
window", mean the person moved the front; a change with neither is a bob or app path to chase. On 23 Oct 2026 the G2
report said "front app stayed Bob" from 4 reads (Arc, cmux, cmux, Bob). The log held 10 changes from 03:01 to 03:14,
each with ≥ 5 touches in the 1.5 s before it (15% of 1.5 s windows in that span hold that many) and 4 with a Mission
Control pick; it held none from 03:05:41 to 03:14, across the reaper's note, `claude stop` and the ended note
(`proofs/cmux-free-bg/g2-live.log`, "Correction").

## Timings seen (23 Oct 2026, Claude Code 2.1.308)

- A claimed spare is listed by `claude agents` a moment before its pid: spawn waits for both (probe b printed
  `pid: null` before that fix).
- `bob tell` → the session's `queue-operation:enqueue`: 0 s in both probes; the SendMessage reply arrived 18 s and 22 s
  after the tell (`bob arrival`).
- `bob retire --stop`: exit 0 in 4 s with the pid gone; `claude agents` drops the row before the process ends.
- `bob restart` of a session with an open /goal: exit 0 in 186 s. The note's turn started 25 s after the command and
  the goal's `goal_status` came at the end of that turn (a 60 s wait in it), 161 s after the note.
- The daemon logs `bg claimed-spare <id> (shell)` and `bg settled <id> (killed)` in `~/.claude/daemon.log`.
- `bob connect` of two bg sessions: exit 0 in 1 s; the note's `queue-operation:enqueue` came 0.9 s and 1.1 s after it,
  and the partners' SendMessages 32 s and 60 s after (`proofs/cmux-free-bg/g4-live.log`). Read the note's arrival by a
  string only its `--context` holds: a goal that quotes "You are now connected with" matches at the /goal's own
  `attachment` record (from=-, the time of the spawn), before any connect ran.

## Tests

`tests/run.sh`, section "## background": a fake `claude` in `$T/bin-bg` (agents, `--bg`, attach, stop, `daemon status`),
a fake daemon with a `CMUX_` name of its own, a pause record held by a stand-in process, and a cmux stub that logs every
call (the section checks 0 calls). Run it alone with `BOB_TEST_ONLY='background' bash tests/run.sh`.
"## backend build" (with background) covers the pick rule, tempo, `bob move`, `bob restore`, the StopFailure mark, the
bg help and roster looks, and with `BOB_TEST_APP=<a helper/build.sh Bob>` the pane, the Tell and the G4 cards:
`BOB_TEST_ONLY='backend build' BOB_TEST_APP=… tests/run.sh`.
