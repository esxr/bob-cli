# bob retire: a session that only answers

The owner's order, 3 Nov 2026: "when a session is retired, it is shifted to the retired tab on cmux/tmux/bob and only responds when asked by other agents". Before that day, `bob retire` ended the session. Ending it is now `--stop`.

## Before a retire: the retire picker (esxr/bob#55, #56)

The owner, 16 Nov 2026: "Before every retire, compulsarily offer to ingest the learning in /bob knowledge" and "before every retire, give a picker of things to prune (at least 10 things) with images and context and reason". On 17 Nov 2026 the owner corrected two things. First: "I didn't ask you to prune files wrt storage, I asked you to prune knowledge": the things to prune are wiki pages, not disk folders. Second: "GIVE NONE AS AN OPTION IN EVERY QUESTION IN RETIRE FLOW, THAT SHOULD BE THE RECOMMENDED OPTION PLEASE THAT GETS SELECTED WHEN I SUGGEST 'DECIDE FOR ME'". At 12:5x that day the owner asked for three more: "Enable removal of a group of pages (not just a single page at a time)"; "/ste, <20 words about the page(s) as if to a layman (high-level view). Include the cause of redundancy, what loses, what stays same"; and "include a 'Decide For Me' button below the none button". Rule 11 showed that a rule in text fails, so `bob retire` checks it in code. Before anything moves, `retire_check` reads the session's transcript (its last 32 MB) and the `.done` files of async answers in `decide/<session id>/`, from its last `unretire` on, and exits 3 when one of these is missing:

| Check | Passes when |
|---|---|
| None first | each "Learnings" and "Prune" question's first option is "None (Recommended)", so Decide for me and Do Not Disturb pick None |
| Decide for me | each "Prune" question's second option is "Decide for me"; it removes nothing, as None does |
| Learnings | a question with the header "Learnings" has an answer; on an answer that starts "Ingest", the wiki has a commit by the session's name after it (`bob knowledge note` and `put` commit as the session; a prune commit does not count) |
| Prune | the newest answered picker with "Prune" headers offers groups of 10 or more pages in all (each group's label ends in its page count, "(2 pages)"), each question multiSelect, one `Visual:` line per group (in their order, each file there) and a text of 4-19 words in each group's description |
| Apply | when that picker has ticks, `~/.local/state/bob/prune/log.jsonl` has a `bob prune apply` row for its tool use id |

A Do Not Disturb pick is Bob's, not the person's: on a Prune question it ticks nothing, so no page moves. "None (Recommended)" or "Decide for me" ticked with groups also ticks nothing in that question.

Who sees the refusal:

- **Its own retire** (the end picker's "Retire This Session (Recommended)", or by hand): exit 3 with what it owes and the steps: `bob prune scan --learn "<what you will write to the wiki>"`, then `AskUserQuestion` with its Learnings picker as is; on "Ingest the learnings", `bob knowledge note`; then the groups file, `bob prune ask` and `AskUserQuestion` with the picker it prints as is; then `bob prune apply`; then `bob retire` again.
- **Another's** (`bob retire NAME`, `--stop`, Bob.app's Terminate, Board delete, the end-session dialog): exit 3 with `{"asked": NAME, "owes": [...], "stop": ...}`, a `retire_ask` row and the same steps as a note from `bob retire`. The session retires itself after its answers. When the ask was a stop (Bob.app or `--stop`), its own retire starts the watcher with `--stop-after`, which ends it once its /goal is clear and its crons are read.
- **A stop asked again** (Terminate, `--stop`, Token Saving's terminate) 10 minutes or more after the first unanswered stop ask goes through, with a `retire_forced` row that names what the session owed. A hung session, one in the usage-limit menu or on a dialog can't answer a picker, and a stop must still end it. The first ask's JSON says when: `"then": "... and ends; a stop after HH:MM ends it anyway"`, and the session's note says the same. A plain retire (no stop) never goes through this way: the session stays up anyway.
- **Skipped**: a session already retired (so `bob purge` and `--stop` of a retired one run as before), a name with no live pid, a paused one (`bob pause`: a frozen process takes no turn, so the old path continues it first), Codex and terminal sessions (no AskUserQuestion), Bob.app's agent, and a check's "Bob test: " sessions (a check stops 30 of them at once). `BOB_RETIRE_GATE=all` puts "Bob test: " sessions through the gate, for the gate's own test rows.

`bob prune scan [NAME] --learn TEXT|-` writes `learn.json` and `pool.json`. TEXT is the session's own findings: it goes under "Ingest the learnings" as "I write this to the wiki: TEXT Then I retire.", and that subtitle must stay under 50 words with 0 `ste_lint` findings, else exit 2 with each finding (esxr/bob#188); `bob _decide hook` denies a Learnings picker being asked whose Ingest subtitle is the old fixed text or has 50+ words, and the retire gate still reads older answered pickers as before. Scan writes them to `~/.local/state/bob/prune/<slug>/` and prints `{"ask": [learn], "pool": [...], "groups": FILE, "next": ...}`. AskUserQuestion takes 4 questions of 4 options at most, so the Learnings question is its own picker ("None (Recommended)", "Ingest the learnings"). The pool is up to 20 pages from `bob knowledge prune`'s candidates (orphans, pages with another page's words, big and stale pages; a page kept at its text is skipped): the ones the session committed first, then the newest. A wiki with fewer than 10 candidates fills up with the pages nobody updated for the longest time ("oldest here"). Each pool entry has the page, its path, and its facts: its reasons, "This session wrote it." for its own, its summary, its date and its size. Exit 4 when the wiki has fewer than 10 pages to offer.

The session reads the pool pages and writes the groups file: `[{"name": ..., "pages": [...], "text": ...}]`, 1-8 groups of 10 or more pages in all, each group of pages that repeat or go out of date for one cause. A name is 1-5 words with no comma (an answer lists ticked labels with commas). A text is in STE, under 20 words, for a reader with no context: why the pages repeat, what is lost, what stays. Code can't write that text, so the session does, and the hook's STE check reads it.

`bob prune ask [NAME] [--groups FILE]` checks the file: each page in the pool and in one group only, the names, the word counts, 10+ pages in all. On a fault it exits 2 and lists each one. Else it writes `items.json` (each group's label and pages), `picker.json` and `visuals/NN-<name>.svg`, and prints `{"ask": [picker]}`: up to 4 "Prune" questions of "None (Recommended)", "Decide for me" and up to 2 groups. A group's label is its name and page count ("Old release logs (2 pages)"), and its description is its text. Each picture is an SVG of under 5 words: the page count, the days since the group's newest update, and a bar against the oldest group in the colour of its pages' most common reason. On an STE deny, the session rewords the texts in the file and runs `bob prune ask` again.

`bob prune apply [NAME] [--dry-run]` reads the newest answered prune picker from the transcript, so only ticks a person made count. It moves the pages of the ticked groups (from `items.json`) to `raw/pruned/` in one wiki commit by the session (`git mv` brings one back), and marks the pages of the unticked groups of each question where the person ticked groups as kept (`bob knowledge prune --keep`), so later pickers skip them until they change. None, Decide for me, Do Not Disturb and a typed answer keep nothing. A page that is gone, or an overview or project page, is held. Its row in `prune/log.jsonl` has the picker id, the ticks, the pages pruned, kept and held, and the wiki commit. `--dry-run` lists and changes nothing, so it never passes the gate.

`bob _decide hook` denies a picker whose "Learnings" or "Prune" questions fall short (`retire_problems`: "Retire picker check", outcome `prune`, no retry pass) before Bob or the terminal shows it.

Tests: the retire section of `tests/run.sh` (`tests/retire_pick.py` writes the answered retire pickers into a test transcript; the prune rows use their own wiki, `BOB_WIKI`).

## What a plain retire does

In this order, stopping at the first failure so nothing half-moves:

0. Exit 3 until the retire picker is answered (above).
1. Refuse with exit 3 when no live session has the name, or when no single terminal surface in its tab reads back. `--stop` still closes a tab with no session in it.
2. Continue a paused session, because a frozen one can't answer. This also puts a parked tab back first, so the old group on record is the right one.
3. Move its cmux tab to the `retired` group, made like Shared if missing (`moon.zzz`, grey, pinned). Token Saving Mode parks in the same group.
4. Write a registry group row when no tab moved: tmux or a terminal outside cmux, `claude --bg`, Codex, or a tab that heads its group. The roster and Bob.app read that row.
5. Write a `retire_live` row with `group_before`, `by` and what moved. It isn't a `retire` row, because readers take `retire` to mean the session ended. `added` doesn't change, so bob still holds it.
6. Send the note, unless the session retires itself (it gets the same text as `next` in the JSON):

   > bob retire: you are retired. Run CronList and CronDelete every job, stop your background jobs and start no work of your own. Reply only when another agent messages you or a person types here. Until your /goal is cleared, answer each goal prompt with one line of text and no tool call: bob then types /goal clear at your next idle moment.

7. Start the detached watcher, except for Codex.

A session can retire itself, since nothing here stops a process, once its retire picker is answered. `--stop` on itself is still refused.

## The flag outlives a compaction

`bob seed` adds a line to the session's SessionStart text while the flag is set, so the rule holds after a compaction or a restart. The flag is the newest `retire_live` row with no `unretire`, `retire`, `expire`, `spawn` or `reopen` after it. A `restart` keeps it, and `_rename` carries it over.

## The watcher (`bob _retire`)

Log: `~/.local/state/bob/retire/<name>.log`. It runs up to 24 h.

- It clears the /goal first, because an open goal's Stop hook keeps giving the session turns. The checker can't be cleared from inside: `/goal clear` has to be typed between turns.
- A session under an open goal goes idle only after 4 answers in a row with no tool call print "Goal paused". The note asks for that. A tool call in any answer starts the count again.
- It waits for 5 s of idle. It skips a paused session, and it stops when the session has ended or left retired.
- A paused goal's panel reads "Esc to dismiss" and takes keys typed at the prompt. It sends one Esc only with that text on screen: a second opens the rewind menu, and one on a picker cancels the picker.
- 120 s after the goal clears, it reads the transcript's crons. Only the session can delete its own, so when a recurring one is left it types the note once.

| Route | When | Keys |
|---|---|---|
| cmux | a tab, including tmux inside a tab | `cmux send` to its own surface, no `--force`, so cmux refuses them over a draft or a dialog; Enter once they show on the prompt line |
| `claude --bg` | no tab, kind background | `claude attach`, and it waits while a person is attached |
| tmux | no tab, a tmux outside cmux | `tmux send-keys` to its own pane, only when its prompt line reads empty |
| none | a plain terminal outside cmux | it logs that it can't type, and a person types `/goal clear` there; the note still arrives by the inbox hook |

## Bob.app stays a hard stop

Terminate, Board delete, the end-session dialog and Token Saving's terminate all promise that the session ends, and all run a bare `bob retire NAME` through `~/.local/bin/bob`. A live session that has not answered its retire picker is asked first (exit 3, `"stop": true`), and its watcher ends it after it retires itself. A Terminate 10 minutes or more after that first ask ends it at once, picker or not (above), so Terminate still ends a hung session. An installed Bob can't pass `--stop`. So `run_by_app` reads the direct parent's name: `Bob` means `--stop`. `Shell.run` starts bob with no shell between them, and `/usr/bin/env` and the script's own shebang exec in place. A shell in one of Bob's terminal cards is the parent there, so a person or session typing `bob retire` in that card gets a plain retire.

## --undo

`bob retire NAME --undo` puts the tab back in its old group, or writes a group row naming it, writes an `unretire` row and tells the session. Its old /goal and loops stay gone: give it new work with a new goal.

## Limits

- **Token Saving Mode leaves it up.** Its park (`bob pause --group retired`) reads a retired session's short answers as "no updates", and a frozen session can't answer, so bob skips the freeze, prints why and exits 3, so Bob writes no "Stopped" row for a session that is still up. Bob's feed asks again at most once per 180 s while the flags stay. A session parked before it was retired is continued by the retire. A plain `bob pause NAME` or `--all` is an explicit order and still freezes it: a message then waits until resume.
- **A one-shot cron that fired stays listed** in the transcript. It isn't counted, and a fire still queued gets one line of text with no re-arm.
- **A person typing in a retired tab still gets an answer.** It's a rule the session follows, not a lock.
- **An ephemeral bob's time box still closes it**, since the reaper runs on. A bob that was to end at its goal stays up, as `/goal clear` isn't "met": end it with `--stop`.
- **A retired bob holds no governor slot**: the live cap skips it.
- **`bob move` and `bob share` don't carry the flag** to another Mac. Retire it again there.
- **A tab that heads its group doesn't move in the sidebar.** It shows as `retired` in the roster and Bob.app only.
