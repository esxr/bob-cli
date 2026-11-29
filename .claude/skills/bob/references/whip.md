# Mode: whip (honest reports from the sessions in a bob's charge)

This sub-skill is the `whip` skill applied to bobs. Load `whip` first: its rules bind here (the receipt rule, "When not to whip", the message format, `whip_lint.py`, the Why ladder, the retraction). This page adds only what bob changes: whose claims to check, which of bob's records to read first, how to send to another Mac, and the routine tick that every governor and associate runs.

A `[[name]]` is a central wiki page: read it with `bob knowledge get <name>`.

## Who is in a bob's charge

`/bob whip [charge|idle|"<name>"]`. With no argument the target is `charge`:

| Caller | Charge |
|---|---|
| A governor | The owner of every open task on its list (`bob tasks`: the ephemeral bobs it spawned), then the sessions of the group its goal names, found by folder (`fleet.py --folder <project>`), never by the governor's own sidebar group ("Associates") |
| An associate | every session whose `reports_to` is the caller (`bob roster --json`), plus any group or folder its goal names; Founder's Associate and Caporegime keep the fleet-wide scope of the `associate` skill |
| Any other bob | only the sessions that report to it |

Here an associate is a standing session of "Associates" (Founder's Associate, Associate #2, Caporegime, Gamma); the governors sit in that group too, but they are governors.

Never whip the session the caller reports to, a peer governor or another associate. A whip goes down the reports-to line, never up or across. Never whip a session that waits on input (`bob roster --json` reads `waiting`) or holds for a yes only the person can give: log the reason instead. A session can read `waiting` with no picker open: a SendMessage held across permission modes puts a "Held message from another session" dialog in its tab (Bob: Graph UX #4, 21 Oct 2026 19:54, a held check-in from the Founder's Associate). Read its tab with `cmux read-screen --workspace <ref>` and the time of its transcript's last record before calling it blocked or idle. Take that time from the newest `assistant` record, never from the file's mtime or a record with no `timestamp`: a Remote Control re-link appends a `bridge-session` record with none, and on 21 Oct 2026 it moved Theta's transcript mtime from 19:07:11 to 20:07:11 while its 17:26:09 picker stayed open (central note from Beta #2, 20:16). The dialog is the person's to answer, so never approve or deny it for them. A session whose question waits in a Bob decision window reads `busy`, not waiting: check `ls ~/.local/state/bob/decide/<session id>/` for a `toolu_*.json` before whipping a busy session that hasn't moved (`app.md`, "Decision window").

## Receipts: bob's record first

Read each target's record in this order, and keep every command and its output:

1. `bob roster --json`: pick the row by exact `name` (names share prefixes). `status` (busy, idle, waiting; a busy row with `job: true` is between turns while its own background job runs) and `goal` say whether a stop is real. A `goal` of "-" on a busy tab can be a hidden footer: read the newest `goal_status` record before calling the goal gone (`reframe.md`, census). In Gamma's 15:33:13 whip tick (20 Oct 2026) bob: alpha showed "-" while its transcript held `met: false` records.
2. `bob claims "<name>" -k 8`: every path and commit hash in its last 8 messages, with each path's mtime and each commit's time. Exit 1 means a MISSING path or hash, which is a lead.
3. `bob fires "<name>" --hours 3.5`: the real `scheduled_task_fire` records (the loops run every 3 hours). "My loops run" with 0 fires on an idle session is a false claim; 0 fires on a session that stayed busy is not (crons fire only between turns). Before calling a loop missing, read `bob fires "<name>" --made`: each CronCreate with its job id and the first run its result named. A job made at 15:18:25 for `18,48 * * * *` had its first run at 15:59 (a fixed offset), so a 15:57 whip on bob: delta called a loop "never made" that fired 2 minutes later, and was retracted (20 Oct 2026). Until 20 Oct 2026 20:19 a one-shot create showed job id `-` (its result reads "Scheduled one-shot task <id>", not "job"), and `bob claims` called that id a MISSING commit; both now read it. A create that still shows `-`: match it by create time, cron expression and next run, not by the id the session quoted, and query `--hours 6` or more (Outreach's eb3b86cb, 20 Oct 18:03). 0 fires after a CronDelete is not a busy session: read the newest `goal_status` before taking the delete as Done. Alpha: Notion deleted both loops at 19:36:24 "to finish the goal" while its checker read met: false (20:20:31), and Alpha: Projects Setup did the same at 15:16:11 while blocked; the check-in asks for the Done proof or both loops re-made with their new ids (wiki `note-loops-deleted-before-done`).
4. `bob arrival "<8+ chars of the order's body>" --session "<name>"`: when an order reached it. Use it before calling "I never got that" an excuse.
5. `~/.claude/skills/whip/scripts/receipts.py "<name>" -k 8`: hedges, promises, excuses, late times and bare replies.

A flag is a lead, not a verdict. Open the file, log, commit or API behind it before writing a word of the whip. Read in metadata-only form where the tool allows, and never copy another session's picker answers into a whip or a log.

## Send

- On this Mac: SendMessage by the name `ListAgents` shows. Lint first: `whip_lint.py draft.txt` for a whip (`--followup` on the ladder), `whip_lint.py --relay` for any other line, then `bob lint draft.txt`.
- On another Mac: `bob tell --host "<Mac>" "<name>" -` with the draft on stdin. It runs `bob lint` by itself; run `whip_lint.py` before it.
- Take the time from `date '+%H:%M:%S'` in its own call. The deadline is at most 20 minutes after it.
- Write in the sender's own voice. The lint rewrites any citation of the person, and a long quote of the person's words still fails.

## The routine tick

Every governor and every session in the "Associates" group runs this tick routinely, beside `/bob knowledge` and `/bob reframe`. Both run it every 3 hours, a recurring `CronCreate` `m */3 * * *` with the prompt `/bob whip charge: false or unproven claims, excuses and idling only; log 0 and send nothing when none` (until 22 Oct 2026 an associate ran it every 60 minutes and a governor every 30). A governor's hourly round runs a tick by hand at step 5 when the last fire is over 15 minutes old (`govern.md`).

1. List the charge (table above) and read each target's receipts. A governor starts from `bob tasks`: each open task's owner first, and each `ended` task's proof, opened on disk, before `bob tasks done ID --proof <path|sha>` or `drop`.
2. Mark each claim HOLDS, PENDING (checkable later: a plan with a due time, a cron's first fire) or false.
3. Whip only a false or unproven claim, an excuse while open work exists that nobody holds, or idling of 20 minutes or more with open work. One whip per target per tick.
4. Log one row per whip (session, claim, receipt command and result, whip sent, deadline). A governor also records each task's read on the list, whipped or not: `bob tasks check ID --note "<what the record showed>"`, so the CHECKED column says when each owner was last checked. A tick with nothing false sends nothing and writes one line: `whip <HH:MM:SS>: <n> sessions, <m> claims checked, 0 whips`. A governor writes these into `claims.md`; another bob writes them to the log its goal names.
5. At the next tick, read each reply with `bob arrival`, open what it names, and climb or close the ladder under the whip skill's rules. A PENDING row comes back once its due time has passed.

Keep the cadence even when ticks find nothing: the routine is required, and a quiet tick costs one line. `/bob reframe` reports the whip yield (false claims found per tick); it doesn't stop the loop.

## Facts from bob runs

- A goal's rule outranks a peer's message: a bob whose goal says "no messages" refused two report requests on 19 Oct 2026. A whip can't order a session across its own goal; route that to the goal's owner.
- Check a claimed ID by looking that ID up. A thread print whose time matches proves the time, not the ID ([[note-check-gmail-message-id]]).
- A `bob claims` MISSING line is a lead, not a false claim. It skips `~/Desktop/bob` (unless the session works or names a path there), scratchpads and project wiki folders (it has searched the central wiki since 6365647), and it reads 8-hex message ids and other sessions' cron job ids (CronCreate's `056e3b32` form) as commit hashes. Since the 16:56 tick it prints the session's own cron job ids as `cron` and finds relative paths under each `--repo` (pass `--repo ~/Desktop/bob` for a session whose cwd is elsewhere). On 20 Oct 2026, 9 of 10 MISSING lines in one governor tick and 27 of 27 in Gamma's 14:16 tick were real ([[note-bob-claims-missing-leads]]). Gamma's 17:55 tick read 74 claims with 14 MISSING, all real once looked up: sha256 and notarization-submission prefixes (8 hex, from release proofs), another session's cron id and a message id, a `~/.claude/skill-history.git` commit (`git --git-dir ~/.claude/skill-history.git log -1 <sha>`; claims doesn't search it), skill paths under `.claude/skills/bob`, and a relative path under the session's `proofs/`. Write a tick's counts from the command that read them, never from memory: that tick's first line carried an uncounted "23" and needed a correction line (f7eff8c). Graph UX's 21 Oct 13:55 tick read 17 claims on the 6 governors with 6 MISSING, all real: 4 message ids, bob: delta's `/Users/you/delta-apple-id.` (the full stop that ended its sentence; since this tick claims drops it when the path with it doesn't exist), and bob: alpha's `gov/alpha/claims.md`, relative to `~/Desktop/bob/conference/` (pass that folder as `--repo`; `--repo ~/Desktop/bob` finds only paths relative to the repo root).
- A "0 personal addresses left" claim after a mask commit: a plain `grep -rl @domain` hits the masked `***@` forms and any account kept on purpose, so a file count reads false. Sort the matches into masked, kept accounts and the rest, and print counts only (`/usr/bin/grep -rhoE` into a Python bucket by local-part prefix and length); only the rest counts against the claim. On 21 Oct 2026 Alpha: MCP Deploy's claim had 29 matching files and held: 780 masked and 189 copies of the kept account (central note daf4c18).
- A reply that reached a busy whipper can come as a `[cmux agent message (n of m)]` batch with no enqueue record: when `bob arrival` prints nothing, find the message id with `rg -l <id> ~/.claude/projects` ([[note-busy-receiver-batch-record]]).
- An expired connector is not a wait while another route reaches the same data. Prove that route yourself before the whip, and touch no private content: on 20 Oct 2026 bob: alpha logged "retry next fire" after the claude.ai Gmail connector answered "session expired" (18:48). Gamma fetched the same thread id with `~/Desktop/alpha/scripts/gmail_api.py thread <id> --out FILE` at 19:02:34 (exit 0, 49,380 chars), deleted the file unread, and whipped with that exit code as the receipt (af4b3b50).

## Two false absences when checking a claim (20 Oct 2026)

- A path a session names as `$SP/...` has an unexpanded variable in the message, so `bob claims` prints MISSING (16:2x, Theta's `se-run10.log`). Expand it from that session's scratchpad (`/private/tmp/claude-501/<project>/<session id>/scratchpad`) and `ls` the full path before calling it missing.
- A path that exists but doesn't hold what the claim says is not yet a false claim. Look for the thing by its other records first: the session's STATE.md line, an outbox or dry folder, and `bob fires --made` for a time. On 22 Oct 2026 Alpha: Housekeeping Haggle put "17 queued email asks due 08:13" in `housekeeping/sends.jsonl`, which is only the send log (0 queued rows). The 17 asks were `outbox/dry/em-*.txt` and the 08:13 slot was one-shot db29f087, so the verdict was "holds, path noted", with no whip (central raw note 6ac13f2). Whip only when the substance fails too.
- A path a session commits on a branch checked out in another worktree (`git branch --contains <sha>` shows `+`) is absent from the main checkout (16:40, Beta #3's `proof/credits-retry-suites/reframe-1615.md`). Prove it with `git show --stat <sha>` or `git ls-tree -r <sha>`, not `ls`.
- A background job a session names by its id (`job bc3513oqg`) is in no command line, so `pgrep` and `bob claims` miss it. Read `/private/tmp/claude-501/<project>/<session id>/tasks/<id>.output`: its birth time (`stat -f %SB`) is the start, its size and tail what it has printed. Check the condition it waits on with a live read, and re-read the file after the cutoff it named (21 Oct 2026 17:52, Zeta; raw note af3145d).
- None of these is a whip. A MISSING line is a lead only.

## A timed whip round can be lost (21 Oct 2026)

- A recurring whip cron's slot can be lost outright, not just late. A slot that comes due during a busy turn usually fires once the turn ends (the 16:07 slot fired at 16:09:47), but the 16:37 slot of `7,37 13-16 21 10 *` came due while the turn's stop hooks ran (16:36:55 to 16:37:04), and no `scheduled_task_fire` followed. CronList then gave the next run as 17:07, outside the job's 13-16 hours. The cause wasn't found.
- For a round that must run (the last of an ordered series), read `bob fires "<self>" --hours 1` a few minutes after the slot, and run the round by hand if the fire is missing. Name the log after the slot ("round-1637-late"), and say in it that the round was run by hand.
