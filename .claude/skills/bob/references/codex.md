# Codex threads and sessions bob did not start

Since 1 Nov 2026 (`GOAL-d-fleet.md`, proofs in `proofs/option-d/fleet/`), `bob roster` lists the Codex threads on this Mac and the Claude sessions bob did not start, and a person can add them. Code: the fleet section of `bin/bob`, before `launch_model`. Facts below are for Codex CLI 0.163.0 on 1 Nov 2026.

## The roster's fields

Every row, in `bob roster --json`, the door's `bob-roster` and `model.json`:

| Field | Meaning |
|---|---|
| `harness` | `claude` or `codex` |
| `origin` | `bob` when bob started it (it stays so after a retire), else `terminal` |
| `added` | true when a live registry row holds it (spawn, restart, adopt and others). A retire sets it false |
| `watched` | true after `bob watch` |
| `column` | the newest `board` row's column. A spawn or restart clears it, and another Mac's row has `null` |
| `context_window` | from the thread's rollout for Codex, from the model's name for Claude |
| `title` | its first prompt in one line of up to 100 characters: a Claude transcript's first user record that is not meta, with a command's tags, an IDE's opened-file note and image marks stripped (`first_prompt`, cached in `~/.cache/bob/session-titles.json`); a Codex thread's `preview`. Null with no transcript yet. The Elsewhere sheet shows it over the name |

A session with no registry row shows `origin: terminal`, `added: false` and its folder name as its group. Nothing adds a session by itself: only a person's `bob adopt` or the window's Add button does.

A Codex thread is in the default list when it runs, when bob holds it, or when it changed in the last 24 h. A thread `bob retire --stop` ended leaves the default list at once, as a retired Claude session does. `--ended` lists every thread, sub-agents and archived ones too (148 rows on this Mac on 1 Nov 2026, against 3 by default).

A thread's name: the name bob's registry holds for its id, else Codex's session name, else `codex <cwd> <id8>`. A thread bob does not hold whose name is taken gets its id added, because a name is a row's key.

## Commands

| Command | What it does |
|---|---|
| `bob adopt NAME [--group G]`, `bob adopt --self [--group G]` | Appends an `adopt` row, so the next roster shows `added: true`. NAME is a roster name or a thread id; `--self` is the session the call runs under (exit 2 outside one), for `/bob add me` after the person's yes to its picker. No name and no `--self`: exit 2. A second adopt changes nothing and says `already`. |
| `bob adopt NAME --run [--group G] [--wait S]` | Since 1 Nov 2026: adopt, then the same Claude Code session as `claude --bg` under its own id (`run_in_bob`, through `move_to_bg`), so Bob.app's pane attaches it and `claude attach NAME` shows it in any terminal; the window it ran in ends with the stop. It keeps the session's own model and effort (`own_flags`: its launch flags, else the model of its last turn from the transcript; a no-flag resume ran the daemon spare's model, not settings.json's, 1 Nov 2026), not a bob role's. Before any row, `run_gate`: a live Claude Code session here (a Codex thread: exit 3), not the caller, not paused, then up to `--wait` s (300) for its turn to end (`turn_idle` and `turn_ended`), else exit 3 and nothing added. Prints the adopt JSON with a `run` object (`same_id`, `pid`, `agent_id`, `model`, `effort`); an already-bg session gets `run: {"already_bg": true}`; an already-added one is moved without a new adopt row. Then a `move` row (`term` bg, `origin` terminal) and RUN_NOTE as its next prompt. Bob.app: the Elsewhere sheet's Add and run in Bob… and the pane's Run in Bob…, both after the person's yes on the consent card (app.md). |
| `bob ended [--json] [--days N]` | Since 2 Nov 2026: one row per session that has ended and can come back: a Claude transcript under `~/.claude/projects` whose id no `claude agents` row with a pid has (`ended_rows`), and each Codex thread `codex_rows(every=True)` lists as ended. Newest first by `ended_at` (ms, the transcript's mtime or the thread's `updatedAt`); `name` is the registry's for the id, else `<folder>-<id4>`; `added` whether a registry row holds the id; `title`, `cwd` (`transcript_cwd`), `size`, `context_window` as the roster has them. Bob.app's Include ended reads it. |
| `bob adopt --session-id ID [--name N] [--group G]` | Since 2 Nov 2026 (`adopt_ended`): the ended session back as `claude --bg --resume ID` in `transcript_cwd`, with `own_flags(None, ID)` (the model of its last turn) and `reopen_mode`, after `pipe_gate` and `ram_gate`; its open /goal typed back and `ENDED_NOTE` pasted through the attach; then an `adopt` row (unless one holds the name) and a `move` row (`how: resume`). Exit 3 with no transcript, while a `claude agents` row with a pid has the id ("adopt it by name"), when the folder is gone, or when a live session has the name. Nothing resumes by itself: Bob.app's sheet runs it on Add. |
| `bob watch NAME` | Appends a `watch` row (`watched: true`), with no change to `added`. |
| `bob group NAME --to GROUP` | The group the roster shows; a session with a cmux tab moves into that group (esxr/bob#95). |
| `bob macs [--json]` | This Mac and each other Mac: `name`, `this`, `load`, `door` (this Mac `on` or `off`, another `ok`, `knocking` or `offline`, under its last name), `wake` ([idle sessions a message from another Mac wakes, idle sessions], or null with no door or an older door). Cached 15 s. Bob.app reads this for `macs` in `model.json`. |
| `bob spawn GROUP NAME --harness codex [--goal G] [--prompt T] [--cwd D] [--model M] [--effort E]` | Starts `codex` in its own tmux server (`tmux -L bob-<slug>`), writes the goal under `## bob goal` in `<cwd>/AGENTS.md`, finds the new thread, sets its name with `thread/name/set`, records the row. `--host`, `--ephemeral`, `--mode`, `--role` and `--task` exit 2. Codex's own approvals stay on: bob never passes its bypass flag. |
| `bob tell NAME TEXT` | To a Codex row bob holds: `codex queue --thread ID --message "[bob tell] from SENDER: TEXT"`. Linted as a door message is. A thread bob does not hold exits 3 and says to adopt it first. |
| `bob retire NAME` | Takes it off work and leaves it up: a group row puts it in `retired`, and its note goes by `codex queue`. There is no watcher: a Codex thread has no /goal or crons of bob's kind. `--undo` brings it back. |
| `bob retire NAME --stop` | Ends the tmux session bob started, and codex with it. The thread stays Codex's, to resume or archive. A thread bob only adopted runs in a person's own terminal, so bob does not end it. `codex archive ID` takes an ended thread off the default list, adopted or not. |

The goal section ends at `<!-- end bob goal -->`, because a goal has `## ` headings of its own. A second spawn in the folder replaces the section and leaves the rest of the file alone. A goal still has to pass `verify_goal.py`, run with `--no-wiki-loop`, because its Wiki and skills block asks for `/bob knowledge` and `CronCreate` and a Codex session has neither. So a Codex goal has no such block.

## Reading Codex without a terminal

- **The thread list:** `codex app-server` on stdio, JSON-RPC: `initialize`, the `initialized` notification, then `thread/list` with `limit`, `sourceKinds`, `archived`, `useStateDbOnly: true`, `cursor`. About 0.2 s, and a roster with Codex rows took 0.49 s. Bob's own server hosts no thread, so every status reads `notLoaded`: the server cannot say what runs.
- **What runs:** `~/.codex/thread-writer-locks/<id>.lock`. Codex holds a lock on it while it runs a thread, and the file stays after a kill, so test the lock with `fcntl.F_GETLK`, not the file. On Darwin the struct is `struct.pack('qqihh', 0, 0, 0, F_WRLCK, 0)`: type 3 back means held, 2 means free.
- **Busy or idle:** the status file `~/.local/state/bob/status/<thread>.json` from the hook Bob D: Harnesses installs (last line's `state`: working, done, approval), else the rollout's newest `task_started` against `task_complete` or `turn_aborted`.
- **Old rollouts:** `thread/list` leaves out old-format files (no `session_meta`, a top-level `id`) and threads with no user event. bob adds the old-format ones from `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` or `.jsonl.zst`.
- **Context window:** `"model_context_window":N` in the rollout (258400 here).

## What cost time

- `codex app-server proxy`, to the running daemon (managed 0.166.0 here), never answered `initialize` in 8 s and took the roster to 8.5 s. Always start your own `codex app-server`.
- `codex exec` with a stdin that is not a TTY waits for EOF. A proof hung over 180 s on an inherited socket. Pass `stdin=subprocess.DEVNULL`, as `bob tell` does for `codex queue`.
- A TUI with no prompt makes no thread until its first input. So `spawn` always passes a first prompt, and finds the thread by those words.
- An update dialog can block a fresh TUI that nobody watches: `-c check_for_update_on_startup=false`.
- `useStateDbOnly: true` is fast and listed more threads on this Mac than scan mode, which also repairs rows.
- `~/.local/state/bob/tmux.conf` has `destroy-unattached on`, right for a tab and wrong for a session with no client, so `spawn` turns it off per session. `SessionTerminal.swift` attaches with `-S`, so `tmux.socket` in a row is the full path.
- Timings on 1 Nov 2026: `codex queue` exit 0 in 0.12 s, the message in the rollout about 4 s later with `turn_trigger: queue`. `thread/name/set` works while a TUI runs, and Codex's own title did not replace bob's name in the proof.

## Proving it

- Name test sessions "Bob D test …" and start them yourself. Never queue, archive or end another thread.
- A test feed (`Bob --watch 3 --model-out F`) on this Mac needs its own `BOB_ACTIONS_DIR`, scratch `BOB_CHECKUP_MODE` and `BOB_TOKEN_SAVING_MODE` files, a scratch `BOB_TOKEN_SAVING_LOG`, and `BOB_CHECKUP_ONLY` and `BOB_PARK_ONLY` set to `Bob D test`. Checkup is on here, and a feed without these acts on real sessions.
- `tests/run.sh` `## fleet` uses a stub `codex` (`$T/bin-fleet/codex`). Bob's `Shell.env` puts `~/.local/bin` first on PATH, which finds the real `claude`, so a test that drives Bob points `BOB_BIN` at a small wrapper that sets PATH.
- Reuse no name between runs: a feed's model can still hold the older row of that name, and a Board drag writes no request for a card already in that column.
