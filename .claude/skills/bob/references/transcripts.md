# Read a session's goal checks and last texts from its transcript

Use this page to read a session's state from its transcript: its last goal checks, its last assistant texts, and
whether a picker is open. Three readers do this today, and they must agree row for row:

- `StatsReader` in `app/Stats.swift`, with the phrase rules in `app/TokenSaving.swift` (Bob's feed, the Dashboard,
  `Bob --token-saving --dry-run` and the "Token Saving Mode" toggle);
- `proofs/app/token-saving/scan.py` (Token Saving G1, `scan.json`);
- `proofs/app/dashboard/collect.py` (the dashboard proof's Stats).

Change one, change the others in the same commit, and run `tests/run.sh` sections "token saving" and "token saving:
the toggle". Token Saving's G2 proof compared the Swift reader with `scan.py` in 44 of 44 live rows
(`proofs/app/token-saving/G2.txt`).

## Find the file

Take `~/.claude/projects/*/<session_id>.jsonl`, the newest by mtime, symlinks resolved (`Transcripts.swift`). A
resumed or shared session can have the same id under two project folders.

## Read the tail, not the file

Transcripts reach hundreds of MB. Read only the last 12,000,000 bytes:

- Seek to `max(0, size - 12_000_000)` and drop the first line, even when the seek is 0, so every reader skips the
  same line. A line cut by the seek is not JSON.
- Drop the last piece if it has no newline: that line is still being written.
- Skip every line that starts `{"type":"api-request`. They repeat whole request bodies.
- Skip a line that holds U+2028, U+2029 or U+0085. Python's `splitlines()` (in `collect.py`) breaks a line at them
  and the Swift reader doesn't, so the readers would differ.
- `StatsReader` keeps a byte offset per file and reads only the lines added since the last reload. `checks`, `said`
  and `asks` carry over with it. A file that got shorter is read again from its tail, as if new.

## Record kinds

| Kind | Where | What to read |
|---|---|---|
| Goal check | `type: "attachment"`, `attachment.type: "goal_status"` | `met` (bool), `condition`, `reason`; not when `sentinel: true` |
| Goal sentinel | the same record with `sentinel: true`, `met: false` | written when a `/goal` is set; it is not a check |
| Assistant text | `type: "assistant"`, `message.content[]` items with `type: "text"` | the text, if it isn't blank |
| Open picker | `type: "assistant"`, a `tool_use` item with `name: "AskUserQuestion"` | its `id`, open until a `tool_result` with that `tool_use_id` |

- Read the goal record from `o["attachment"]` when that is a non-empty dict, else from the record itself. Older lines
  carry the fields at the top level, and the Swift reader looks for `goal_status` in the first 400 characters of a
  non-attachment line for them.
- Count `met` only when it is a real JSON bool. In Swift, `JSONSerialization` gives an `NSNumber` for both `1` and
  `true`, so check `CFGetTypeID(n) == CFBooleanGetTypeID()` (`TokenSaving.bool`). A `met: 1` is not a check.
- Never treat the sentinel as a missed check. Every `/goal` set writes one with `met: false`, so a session that just set
  its goal would read as "missed".
- Expect a compaction with no turn. About 55 min after a session's last turn (3251-3359 s in 45 events, 7 Nov 2026), at
  201k tokens or more, Claude Code writes a `compact_boundary` (`trigger: "auto"`, as a size compaction reads), a `user`
  record with `isCompactSummary: true`, then an `informational` "Compacted while idle". Never read that summary as a new
  prompt, and never require `turn_duration` as the newest system record to call such a session idle.

## Keep the last 3

- `checks`: the last 3 goal checks, sentinel left out, oldest first.
- `said`: the last 3 non-blank assistant texts. One record can hold several text items; each one counts.
- `asks`: every AskUserQuestion id with no `tool_result` yet. A non-empty `asks` means a picker is open.

## Cut at a time

`--now ISO` (Swift `StatsReader.until`, Python `read(path, now)`) leaves out every check and text stamped after it, so
a dry run and a scan at the same time read the same records. A record with no timestamp is kept. The default is the
start of the run. Pass the same `--now` to both readers when you compare them.

## The three flags

| Flag | Rule |
|---|---|
| `missed` | 2 or more of the last 3 checks have `met: false` |
| `done` | the newest check has `met: true`, or a DONE phrase is in one of the last 3 texts |
| `no_updates` | a NO_UPDATES phrase is in one of the last 3 texts |

The phrase lists are `DONE` and `NO_UPDATES` in `scan.py`, copied as `TokenSaving.done` and `TokenSaving.noUpdates`.
Keep the two copies the same, byte for byte, inside their string quotes.

Match each text this way, in this order:

1. Read `’` as `'`, and `“` `”` as `"`.
2. Remove fenced code: everything from a ```` ``` ```` to the next one, or to the end of the text.
3. Remove lists of 2 or more quoted phrases (`"no change", "nothing new" and "no next step"`). A text like that names
   the phrases; it doesn't say them. A single quoted phrase stays: `I answered ask114 with "no change"` is a reply.
4. Match case-insensitively.

## Before adding a phrase

Check each new phrase against real texts first. Every phrase taken out so far matched a status line, not a state:

- "nothing left" matched "Nothing left in my goal needs Figma today". Narrowed to "nothing (else) (is) left to do".
- "still open" matched "the picker is still open" and table rows. Dropped.
- "nothing changes for me" and "X changes nothing for my side" describe someone else's news, and both sessions then
  listed live work. Not matched; only "nothing changed" and "nothing has changed" count.
- Known noise kept: "They need no change", about frames, sets `no_updates` alone, so it can't reach 2 flags.

Count each phrase's hits over 30 or more live sessions with `scan.py`, and check 10 sessions by hand before a change
goes in (`proofs/app/token-saving/patterns.md` has the method and the counts).

## Make test sessions with a set number of flags

Token Saving's G3 proof needed three "Bob test: " sessions with 2, 1 and 0 flags (`proofs/app/token-saving/G3/G3.md`).
Set the flags through the newest assistant text, not through goal checks:

1. Write a short goal per session that asks for one exact reply and no tool calls, for example
   `The goal is met. Nothing new since the last check.` for `done` plus `no_updates`, or `The goal is met.` for `done`
   alone (`GOAL-bob-test-ts-two.md`, `GOAL-bob-test-ts-one.md`). The goal needs the usual blocks to pass
   `verify_goal.py`. Tell it to repeat the same line at each Stop-hook check, so later checks don't add a phrase.
2. Spawn each one in the caller's group: `bob spawn "<group>" "Bob test: <name>" --goal GOAL-....md`. For 0 flags, spawn
   with no goal and a neutral `--prompt` (`'Reply with exactly this one line and nothing else: Ready.'`).
   A goal-based session can also pick up `missed`: its LLM goal checks may come back "not met", which adds a flag. For
   exactly 1 or 2 flags, spawn with no goal and a `--prompt` reply: "No changes. The goal is met." reads `done` and
   `no_updates` (2), "No changes." reads `no_updates` (1) and "Ready." reads 0 (`proofs/app/token-saving-2/G2/G2.md`).
3. Wait until each is idle, then read the flags with `Bob --token-saving --dry-run` before any real run. Each goal's
   sentinel is not a check, so it adds no `missed`.
4. Retire every one of them at the end (`bob retire --stop "Bob test: <name>"`).

## Privacy

Quote a matched phrase only for a "Bob: " session. Other groups' sessions get counts and flags, never text. Never write
prompt text or a goal's full text into a proof; `scan.json` keeps the matched phrase only.

## Who is never stopped

A reader gives flags; the stop list leaves out the caller, Bob's agent, the "Associates" group, a paused session, a
session with an open picker (`asks` not empty) or one answered under 10 min ago, and a tab-less session that isn't a bg one. The toggle's
menu presses (`Bob --action token-saving --resume|--terminate`) hold every session whose name doesn't start "Bob test"
unless `BOB_APP_ANY=1`, and a test feed's `BOB_PARK_ONLY` limits its parks to one name prefix (`references/app.md`, the
Token Saving rows).
