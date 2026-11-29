# cmux CLI notes (cmux 0.65.1, tested 19 Oct 2026)

`cmux help <start|agents|navigate|inspect|customize|automation|browser|remote|diagnostics>` and `cmux <command> --help` are the source of truth. `cmux guide` prints the tour; `cmux docs settings` lists the cmux.json keys.

## Environment inside a cmux tab

- `CMUX_WORKSPACE_ID`, `CMUX_SURFACE_ID`: the tab's own UUIDs; most commands default to them.
- `CMUX_QUIET=1`: silences the one-line notices some commands print.
- PATH starts with `~/.cmuxterm/cmux-cli-shims/<UUID>/` (shims for `claude`, `codex`, `amp`, `pi`, `hermes`), then `/Applications/cmux.app/Contents/Resources/bin` (holds `cmux`).
- The `claude` shim runs the real claude with `--settings ~/.cmuxterm/claude-settings/<hash>.json` (cmux hooks: status pills, notifications, `agent message` delivery), `--mcp-config` with the `cmux-cua` computer-use server, and `--session-id <uuid>` on a fresh start. So `ps -o args= -p <pid>` shows the session id for fresh starts and `--resume <id>` for resumes.
- `env ... claude` still goes through the shim, because `env` looks `claude` up on PATH.

## Workspaces (tabs in the sidebar)

- `cmux new-workspace --name "<title>" --cwd DIR --group <group ref> --group-placement end --focus false --command "<shell line>"` (alias of `workspace create`). Prints `OK workspace:<n>`. `--command` is typed into a login shell, which stays after the command exits.
- `cmux --json list-workspaces` → `{"workspaces": [...]}`, each with `id` (UUID), `ref` (`workspace:<n>`), `index`, `custom_title`, `title`, `has_custom_title`, `current_directory`, `pinned`, `selected`, `latest_submitted_message`, `latest_conversation_message`, `listening_ports`, `remote`. cmux 0.64.20 (MacBook Pro (6), 20 Oct 2026) lists each with a `ref` and no `id`, so read `w.get('id') or w['ref']` (bob's `ws_id`, 076c826); `close-workspace` and `agent message` take either.
- `cmux close-workspace --workspace <id|ref|index>`.
- `cmux move-surface --surface <ref> --workspace <ref> [--index 0] --focus false` moves a terminal between tabs (to set two side by side for a take, then back) and leaves the front app and the selection alone (21 Oct 2026: 3 moves and a close at 16:26, `lsappinfo front` the same before and after).
- `cmux select-workspace --workspace ...` changes the tab the owner sees. Use it only to put back a selection a command changed.
- Refs change when cmux restarts; UUIDs and titles do not.

## Sessions run in tmux (bob spawn and restart, since 27 Oct 2026)

- The tab types `tmux -L bob-<slug> -f ~/.local/state/bob/tmux.conf new-session -A -s <slug> -- env ... claude ...` (`in_tmux`; slug cut to 48 characters). Each session gets its own server and socket, so the server takes that tab's env (`CMUX_WORKSPACE_ID`, the claude shim on PATH) and your own `~/.tmux.conf` and default server are never touched.
- bob writes `tmux.conf` itself: no prefix (Ctrl+B stays Claude's), status off, `escape-time 0`, `destroy-unattached on` (closing the tab still ends the session), `smcup@:rmcup@` (cmux scrollback and `read-screen` work as before), `extended-keys`.
- A plain `tmux ls` shows none of them: use `tmux -L bob-<slug> ls` / `list-clients` / `list-panes -F '#{pane_pid}'`. The cmux tab is 1 client; Bob.app's pane attaches a second with `-f ignore-size`, so the tab's size wins.
- `bob roster --json` has `term`: `tab`, `bg` (`claude --bg`), or `headless` with a `headless` reason and no `workspace_ref` (since 29 Oct 2026, `headless_pids`): a session whose tab another session also claims, when it is a `claude -p` (its `~/.claude/sessions/<pid>.json` has `entrypoint: "sdk-cli"`; interactive ones read `cli`) or its process chain up to cmux or tmux holds another claude or an app carrying the same `CMUX_WORKSPACE_ID`. A child inherits that variable, so before this a goal child of `run_goal_subagent.sh` (`claude -p`) and the claude Multipeer.app starts (`zsh -lic`) listed in their parent's tab, and a tell to the tab reached the parent (Bob: App got 3 checkups at 19:27:07, 1 per child). Reasons read `claude -p, a child of Bob: App` or `started by Multipeer`; the row keeps its tab's group and reads its goal from its transcript. A session alone in its tab keeps it; `bob tell NAME` to a headless one exits 3 and says why; `workspace_titled` (retire, restart, pause) finds no tab for it. An `.app` inside a `.framework` is no app: Homebrew's python runs as `Python.framework/.../Python.app/Contents/MacOS/Python`. Tests: tests/run.sh "## headless children".
- `bob roster --json` has `job: true` on a busy row whose session is between turns while a background job of its own runs (Claude's session file says `shell`); its `status` stays `busy`, as Bob.app reads it. The typed roster shows `job` there, and `bob help` and the SessionStart line count those apart: "3 busy, 4 between turns with a job" (16 Nov 2026).
- `bob roster --json` has `tmux`: `{socket, session, clients}`, or null for a session outside tmux (started before, `claude --bg`, no tmux binary, or `BOB_NO_TMUX=1`, which spawns it bare). `clients` reads null while the session is paused (its server is stopped).
- `bob roster` reads cmux's two lists (`workspace.list`, `workspace.group.list`) from `~/.local/state/bob/roster/cmux-lists.json` when it is under 600 s old (esxr/bob#29; 60 s until 15 Nov 2026, when 13 of 49 rosters in a live hour came every ~285 s and read cmux live). Past 2 s with a cmux session save since (cmux saves within 8 s of a tab, title or group change, 22 times in 5 min on 15 Nov 2026), the roster still shows the file's lists and starts a detached `bob _lists-refresh` that reads cmux for the next roster (stale-while-revalidate; one at a time under `cmux-lists.json.lock`). No file, or one over 600 s old, makes roster ask cmux and write it. Each roster adds a line to `cmux-lists.log` (`o`: hit, stale, none, old, dropped, new-proc or refresh; `age`; `ms` from the command's start; `wall` from its process's start, which a caller waits for; `ph`: ms per step, cache, agents, tabs, args, rows, titles, tmux, fields, others, out), kept under 512 KB. The Codex app-server's thread list (`roster/codex.json`) works the same way since 15 Nov 2026: past 60 s, while `codex_key` holds, it still stands up to 600 s and a detached `bob _codex-refresh` asks the app-server (starting it was 159 ms of a 218 ms roster once a minute). Since 16 Nov 2026 (esxr/bob#40) each refresh that returns the same list doubles that 60 s keep (`keep` in the file), up to 600 s, and the list stands up to 540 s past its keep; a changed list or a new `codex_key` starts it at 60 s again (with a window open, 4 of 4 refreshes in 300 s had returned the same 100 threads, about 0.7 s of its 0.97 s of detached CPU). bob's own tab and group changes (any cmux verb but send, send-key, read-screen, agent, set-status, select-workspace) delete it and touch `cmux-lists.json.dropped`, so a refresh that read cmux before the change can't write it back, and a session newer than the file whose tab it doesn't list makes roster ask cmux. Only the real cmux app has the file; a test stub needs `BOB_TEST_LISTS_CACHE=1`. On 15 Nov 2026 each list call took 450-480 ms while a build had the Mac at load 24, and 5-11 ms after it. `bob doctor` prints the time of one call (`cmux list call N ms`) and never fails on it.
- claude is the pane's process (its parent is the tmux server, its pgid its own); the tab shell runs the tmux client. A session started before this runs bare until its next `bob restart`. The socket file stays in `/tmp/tmux-501/` after the server exits; the next start reuses it.

## Groups (collapsible sidebar sections)

- `cmux workspace-group list --json` → `{"groups": [...]}`, each with `ref`, `name`, `icon_symbol`, `custom_color`, `is_pinned`, `is_collapsed`, `member_count`, `member_workspace_refs`, `anchor_workspace_ref`, `anchor_workspace_is_generated`, `idempotency_key`, `external_id`. No UUID: match groups by name.
- `create --name N --cwd DIR --idempotency-key K`: with no `--from` it makes an anchor-only group whose header is a generated shell tab in DIR. The key makes retries return the same group.
- `set-icon <ref> --symbol <SF Symbol>`, `set-color <ref> --hex #RRGGBB`, `pin`, `unpin`, `collapse`, `expand`, `move <ref> --to-index N | --before G | --after G`, `rename`, `add --group G --workspace W`, `remove --workspace W`.
- `delete <ref>` dissolves the group and keeps its tabs; `delete <ref> --close-workspaces` closes every member (destructive).
- Closing the anchor promotes the next member; closing the only member removes the group.

## Reading and typing

- `cmux read-screen --workspace <ref> [--lines N | --scrollback]`: plain text of the visible screen. Claude's footer shows `◎ /goal active` while a goal runs. An empty `--workspace ""` reads the selected tab with no error, so an unset variable (or zsh's `set -- $p`, which doesn't split words) reads the wrong tab: check the footer's session name in the read before using it (21 Oct 2026: two G3 test-tab reads returned "Bob: Website", the tab someone was typing in).
- `cmux send [--workspace W] [--paste] [--force] [--] <text>`: keystrokes (`\n`/`\r` Enter, `\t` Tab), or with `--paste` the text unchanged. Refuses over a draft or an open dialog unless `--force`. Put `--` before text that may start with `-`.
- Answering another session's terminal AskUserQuestion picker: get the keys from `Bob --action pending-decisions --keys JSON` (the rules per picker shape are in `app.md`, the pending-decisions row) and type each with `cmux send --force` or `send-key --force`, 0.4 s apart, only while that session's transcript holds the tool_use with no tool_result; after that the digits land in its prompt as text. Log the key count, never the keys (27 Oct 2026, central note 7d5e6f9d).

## Agents

- `cmux agent message <title|ref|id> [--from NAME] [--thread ID] -- text` (or `-` for stdin): delivered through the target's hooks, never typed. An idle Claude wakes to read it; a busy one reads it at its next step. `--reply-to <msg id>` answers one.
- `cmux agent inbox [--surface S] [--state S] [--mark-read]`, `cmux agent messages on|off|status`.
- `cmux agent-hibernation on|off`, `hibernate|wake <surface>`.

## Status, logs, layout

- `cmux set-status <key> <value> [--icon NAME] [--color #hex] [--priority N] [--workspace W]`: a pill in the tab's sidebar row. bob uses keys `bob_goal` and `bob_reports_to`.
- `set-progress`, `log`, `notify` for progress bars, sidebar logs and notifications.
- `new-split right --command "<line>"`, `tree --json`, `events`, `shot`, `record`, `browser ...`.
- `record start --format mp4 [--window W] [--out PATH] [--max-seconds N]` / `record stop`: an MP4 of a cmux window with no Screen Recording grant (cmux windows only, ≤ 120 s a clip); other apps' windows need a full-screen recorder with the grant (wiki note, 21 Oct 2026).
- `surface resume set -- <argv>`: a command to resume a surface after cmux restarts (not tested yet).

## Claude Code side

- `claude agents --json`: a list (older builds wrap it in `{"agents": [...]}`) of live sessions with `pid`, `cwd`, `kind` (`interactive` or `background`), `startedAt`, `sessionId`, `name`, `status` (`busy`, `idle`, `waiting`).
- Transcripts: `~/.claude/projects/<project slug>/<session id>.jsonl`.
- Goal state in the transcript: `Goal set: <text>` inside `<local-command-stdout>` when it starts. After that, each check writes an attachment line `{"type": "goal_status", "met": false|true, "condition": "<goal text>", "reason": "..."}`. The first check carries `"sentinel": true`. The final one has `"met": true`, or `"failed": true` when the goal was cleared after an error, and adds `iterations`, `durationMs` and `tokens`. Match on these fields, not on screen text.
- Socket access: in `cmuxOnly` mode cmux checks that the calling process descends from the cmux app (`isProcessDescendant` in `SocketClientAuthorization.swift`). A background job of a tab's live shell passes; a double-forked daemon reparented to launchd does not.
- `claude --bg -n NAME` starts a session with no window; `claude attach NAME` shows it. bob uses `--bg` only under the opt-in `BOB_TERM=bg` (`references/background.md`); by default a cmux tab is visible to the user and is just as focus-safe with `--focus false`.

## Setting a /goal by hand (from SKILL.md)

`cmux send` types keystrokes (`\n` and `\r` press Enter, `\t` is Tab). `--paste` sends text unchanged through the paste path. Without `--force` it refuses when the target prompt holds a draft or a dialog is open; use `--force` only after reading the screen with `cmux read-screen --workspace <ref>`.

To set a /goal by hand (bob does exactly this):

1. `cmux send --workspace <ref> "/goal "` as keystrokes,
2. `cmux send --workspace <ref> --force --paste -- "$(cat GOAL.md)"`,
3. `cmux send --workspace <ref> --force "\r"`,
4. check the transcript `~/.claude/projects/*/<session-id>.jsonl` for `Goal set:`.

A single `--paste "/goal ..."` arrives as pasted text and sets no goal.

A /goal can end with no person involved. `Login expired` at a turn's start clears it with no retry: the transcript reads `Goal cleared after an unrecoverable error (authentication failed)`, `bob roster` then reads goal `-`, and CronList and background jobs stay. `ENOTFOUND` only pauses it: retries at 1, 5 and 15 minutes, then `Goal paused after 3 automatic retries`, with the goal kept. After a gap, grep the transcript for `Goal cleared`. A goal cleared this way isn't ended (SKILL.md, rule 9): set it again with create-goal's `set_goal.py` (7 Nov 2026, Bob: Graph Settings UX, cleared 13:00:05).

## Forking a session into a new tab

Claude Code's own `/fork <prompt>` starts the fork as a `claude --bg` session with no tab: `claude agents --json` shows `kind: background`, ListAgents shows `bg`, and it inherits `CMUX_WORKSPACE_ID` (roster lists a `--bg` session with no tab; a `claude -p` child that inherits it lists as `term: headless`, above). When the user asks to see it, open a tab that attaches to it: `cmux new-workspace --name "<name>" --cwd <its cwd> --group <ref> --group-placement end --focus true --command "claude attach <short id>"` (`--focus true` only because the user asked; 21 Oct 2026 16:27:47, fork a5e7d616).

When the user asks a session to fork itself into a new window for a side workstream, open a tab that resumes the transcript under a new session id:

```
claude --resume <session id> --fork-session -n "<Name>: <work>" '<first prompt>'
```

- Run it through `cmux new-workspace --name ... --cwd <the folder whose ~/.claude/projects dir holds the transcript> --group <ref> --group-placement end --focus false --command ...`, with bob's env (`session_env`), mode and model flags (`mode_flags`, `model_flags('worker')`) and its pipe and RAM gates before the call. Loading `bin/bob` with `importlib.machinery.SourceFileLoader` gives those helpers and `record('spawn', ..., fork_of=<sid>)`. Don't name a fork `bob: ...`: that makes it a governor.
- Keep the typed line under 1,024 bytes. cmux types `--command` into the new shell, and a shell still starting under load reads in canonical mode, where the tty keeps only the first 1,024 bytes of a line and drops the rest and the Enter. Write a longer command into a launch script (`exec <command>`) and pass `--command "zsh <script>"`. `bob spawn` does this by itself: a command over 900 bytes goes to `~/.local/state/bob/launch/<slug>.sh`, and the tab types `. <file>` (sourced, so the ephemeral reaper stays a job of the tab's own shell); `--dry-run` shows the line as `typed`. On 20 Oct 2026, with the load at 16.5, "Gamma: Bob App UI" sat at its prompt with a 1,200-byte line cut at "unless t". Ctrl-C (`cmux send-key --workspace <ref> ctrl+c`) cleared it, and the 2-line script then started the fork.
- A fork copies the parent's cron jobs: tell it to CronDelete them in its own tab. Write the lanes in a file both read (`proofs/native/lanes.md`, 20 Oct 2026) and name the seam between forks that share a build.
- Put the split of work in the first prompt. The fork holds the parent's whole context, including its open tasks, and carries them on unless told what stays with the parent.
- Check the screen and `bob roster`, and log the front-app pid before and after. On 20 Oct 2026 "Gamma: Wi-Fi protocol" started as session 7ebeef31 on Opus 5.5 at xhigh, with the front pid 73161 before and after.

## A session's column on the Board

`bob board "<name>" --to COLUMN` appends the registry row `{"event": "board", "name", "column"}` and prints it. COLUMN is `to-do`, `in-progress`, `needs-you` or `done`, or its title in any case. Anything else exits 2. It is what a drop on Bob.app's Board runs through the feed (app.md, "Board view"), and it does nothing else: `--to done` retires, pauses and stops nothing. A name with no Claude session here is still written, with a note on stderr, as a Codex thread has no `claude agents` row.

## Reopening an ended session

`bob reopen "<name>"` (since 28 Oct 2026, GOAL token-saving-3 G3) takes back a session whose claude has ended: a Token Saving park that was later stopped, or one that exited. It types `claude <mode> --model M --effort E -n "<name>" --resume <id>` into a new tab made with `cmux new-workspace --name ... --cwd ... --group <ref> --group-placement end --focus false`, under `tmux` as spawn does.

- The session id, group, role, icon, colour and reports-to come from the newest registry rows of that id (a `retired` group is passed over, so a park goes back where it came from); `--session-id` and `--group` win.
- The folder is the `cwd` of the transcript's first line, so `claude --resume` finds `~/.claude/projects/<dir>/<id>.jsonl`; a folder that is gone exits 3.
- The mode is the lower of the last registry launch and the transcript's last `permissionMode`, never above the caller's.
- It waits up to 90 s for `claude agents` to show that id live, puts the `/goal` back when the transcript had one active, sets the tab pills and records `reopen`.
- It refuses while a live claude holds the name or the id (use `bob resume` or `bob restart`), while a tab of that name is open, and under `BOB_TERM=bg` (`claude --bg --resume ID` there). `--dry-run` prints the plan JSON (`command`, `typed`) and opens nothing.

## How the CLI starts fast

bob's first line reads the compiled code from `~/Library/Caches/bob/<mtime>-<size>-<python>` when the file's time and size match, and `code_cache()` writes it after a compile (`python3 bin/bob` still compiles each run). Modules (`Lazy`) and module-level patterns (`LazyRe`) load at first use; `main()` builds only the named command's parser; `registry()`, `computer()` and `ps_env()` hold their reads for a moment. Commands that read many child processes use `pmap`. So `bob version` went from 164 ms to 41 ms and `bob roster` from 5.5 s to 2.1 s (4 Nov 2026, `proofs/perf/`). Never add a top-level import of a heavy module: add it to the `Lazy` list. The first line must stay under the kernel's 512 bytes, with spaces written as `\x20`.
