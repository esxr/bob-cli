# Heavy jobs on a shared Mac

Twenty-odd sessions share one Mac with a person working on it. Simulator suites, archives, gitleaks scans and emulators each take the machine for minutes, and two at once make both fail or time out. bob holds spawns and restarts while RAM is low (90% held, or macOS memory pressure), and no longer reads the load for them. This page covers the jobs bob doesn't start (Conference item I11, 20 Oct 2026). It adds no command.

## A heavy job holds its own queue line

Write `BOOT <owner> from <time> (<note>)` to the project's queue file (Beta: `sim-queue.md`) before the job, and close it in an EXIT trap so a crash can't leave it open. Beta's `hold_boot` and `release_boot` in `beta-ops/scripts/ops-env.sh` do this (Mac A only):

```bash
hold_boot "tag v1.4 gitleaks"; trap release_boot EXIT
```

A clear wait is not a lock. On 20 Oct a tag passed its wait with no line of its own, and its gitleaks scan ran inside a boot window another session opened 11 s later.

## Check the queue inside each heavy step

Count open BOOT lines by each owner's newest line, and do it inside every heavy step's own command, not once at the start of the script. A wait at the top of a script is stale by the third step.

## Yield by what a process is doing, not by its name

`pgrep <suite name>` also lists waiters and a log watcher's shell wrapper. A runner holds the queue only when its newest stdout line is a boot-gate read. Read it with `lsof -p <pid> -a -d 1` and the file's last line.

## Count processes with a bracket pattern

To count another job's processes, match its interpreter line with a bracket in the pattern, so the reader's own grep and its zsh wrapper don't count:

```bash
ps -axo command= | grep -cE '^bash .*(b15c-g[o]\.sh)'
```

Give every waiter that other jobs wait on a cutoff time. A waiter with no cutoff holds everyone behind it after its own job has died.

A wait with a fixed number of tries and a `break` on a low read has no refusal: `for i in {1..30}; do ...; (( l < 12 )) && break; sleep 60; done; npm test` runs the job at any load once the tries run out, since both ends of the loop lead to the next line. On 22 Oct 2026 Delta: Helper's server suite printed "start 13:26:35" at a 1-minute load of 425 after 30 tries. Use a gate that returns 3 at its cutoff and a caller that exits on it (`load_gate 120 || exit 3`), and test both paths before a run: rc 3 at a high load with a 0-minute cutoff, rc 0 with `sysctl` stubbed as a shell function that prints a low load (central note 7a5b2a8).

Size a cutoff from the floor's mean, not its dips. A gate that needs the 1-minute load under X on 2 reads 60 s apart takes its first read because it is low, and the second lands nearer the mean: on 20 Oct 2026 at midday a row 6b chain gated under 8 read 4 first reads under it (6.33 to 7.78) and 4 second reads over it (9.05 to 11.67), and missed a 14-minute cutoff with no boot (central note `2026-10-20-beta-2-a-two-read-load-gate-fails-on-the-second`). Read the mean of the last 10-20 reads before setting a short cutoff, and log both reads of every pair.

A two-read gate holds no claim between its reads, so a job whose gate passes on one read under a looser cap takes the slot in that minute. On 20 Oct 2026 U5's retry, next in the FA's order (cap 10), read 8.46 at 16:23:37; a tag deploy's one-read hold step (under 15) opened a BOOT line at 16:24:34, and U5's second read, 9.95, failed on the open line (central note `2026-10-20-beta-2-a-two-read-load-gate-holds-no-claim-betw`). Write the queue line at read 1 with a note ("floor read 2 due") and release it in the EXIT trap if read 2 fails. A third claim landed between chain10's reads at 16:31:27 the same day. Read 2's open-line count must then leave out your own line, or it always fails on it, and only while you hold it: an older open line under your owner name at read 1 still blocks. Beta #2's U5 run 4 subtracts 1 from the count while its flag says it holds a line (`others()`); a dry run of 5 floor cases against a scratch queue file passed all 5 (Beta `proof/ux/social-build/u5-run4-dry.txt`).

Gate before a heavy step, not right after it with the same cap: the check reads the step's own load. U5's runner passed its floor (8.25 under 10), ran `simctl clone`, and 6 s later read 10.48 against cap 10 and stopped with no test run (central note `2026-10-20-beta-2-a-load-check-right-after-a-heavy-step-re`). After the step, check only what it can't change (booted count, open lines, heavy jobs), and define every function the EXIT trap calls before the trap, outside any branch: that runner's trap called a function defined only on its build path and printed "command not found".

## A chain reads a verdict from the file its run writes

When one script waits for another session's run, read the verdict from the file that run itself writes (its stdout log), not from a name you guessed. Treat "no verdict line" as a stop, never as a pass or a retry. A chain that read `se-run7.txt` while the run wrote `se-run7.log` would have read a PASS as "no line".

To put a new slot into a running chain, re-arm only the waiter right behind it, and keep what the waiters further back match. On 20 Oct 2026 a ruling put se-run9 between U5 and a re-shoot chain, while row 6b's chain matched the re-shoot by its file name (`row8-chain8\.sh`) and read voids from its log. The new script kept that file name in a new folder (`chain9/row8-chain8.sh`), appended to the same log, and started before the old one stopped, so 6b never read 0 waiters ahead. Put the new slot's wait before the verdict read of the run ahead, so a stop on "no verdict" still holds the chains behind until the new slot ends, and print the new slot's void as a line that starts with the word the chain behind matches (`VOID`). A runner already at its floor gate reads no new slot's process, so the new slot's runner must wait for it, or both pass the same floor pair (Beta `proof/ux/social-build/chain9-arm-1405.txt`, 8 dry cases).

A waiter counts only the jobs ahead of it in the order, never one behind it. On 20 Oct 2026 a U4 runner, next after 6b, counted `u5-run` processes, while U5 run 4, behind it, waited for the U4 runner by name, so both would have waited until their 18:00 cutoffs once 6b ended. Its owner caught it 94 s after U5 started and re-armed the runner to count only 6b's scripts (central note `2026-10-20-beta-2-two-queue-waiters-that-each-count-the-ot`). Before arming, match each waiter's pattern against every other runner's command line, and name a run exactly (`u5/u5-run3`, not `u5-run`).

A waiter armed for the next day's slot reads only that day's queue lines. The queue has times but no dates, so record its line count at 00:00 and read past it: on 20 Oct 2026 a token time taken from the whole file's newest build line would have come from a 20 Oct line and pushed a 21 Oct mint wait past its cutoff. Count the session ahead by its scripts, not its session id: `pgrep -f <session id>` matched its claude, its Chrome profile, a mail watcher and bob's `_reap`, so it would never read 0; match an interpreter running a script in its scratchpad instead (`^(/bin/|/usr/bin/env )?(ba|z)sh ([^ ]*/)?<session id>/scratchpad/[^ ]+\.sh`). Narrow it to the run's own folder when the session keeps long-lived scripts there too, and print the pattern's matches with `ps` before arming: on 21 Oct 2026 the whole-scratchpad pattern for Associate: Beta matched its U4 retry runner and two watchers (`watch-asc-cmux.sh`, `watch-phone-prod.sh`) at the scratchpad root, so it could never read 0. The re-armed waiter matches `<session id>/scratchpad/u4r/[^ ]+\.sh`, the retry runner only (Beta `proof/ux/social-build/de21-6e.sh:34`). "Its lines are all closed" can't see a run that ends before it writes a line (no slot by its cutoff, a failed build), so take a go file written on the owner's hand-off line as the first signal, and start on queue evidence only when its lines are closed, 0 are booted and 0 of its scripts run on 2 reads 300 s apart (Beta `proof/ux/social-build/b21-dry.txt`, `de21-dry.txt`, 11 dry cases each; central note `2026-10-20-beta-2-a-next-day-queue-waiter-read-only-the-da`).

## Change bin/bob in a worktree, never in the shared tree

`~/.local/bin/bob` is a symlink to `~/Desktop/bob/bin/bob`, and every session's hooks (the `AskUserQuestion` hook, `bob fires`, `bob seed`) run that file. A save to the shared `bin/bob` is live for all of them at once, so a half-done check denies other sessions' pickers or breaks their hooks. To change `bin/bob` or `tests/run.sh`:

1. Make a detached worktree of HEAD in the scratchpad: `git -C ~/Desktop/bob worktree add --detach "$S/wt" HEAD`. Edit and test there; `bash tests/run.sh` in the worktree runs the worktree's own `bin/bob`. Run the hook against a fixture with `python3 "$S/wt/bin/bob" _decide hook < fixture.json`.
2. For a "HEAD control" (the new tests fail on the old code), make a second clean worktree at HEAD, copy only the new `tests/run.sh` into it, run the new section, and keep its failures as proof.
3. Commit from the worktree with `bob commit --repo "$S/wt" ... -- <your paths>`, move `main` with a compare-and-swap (`git update-ref refs/heads/main <new> <old>`), then apply only your commit's patch to the shared working files (`git -C ~/Desktop/bob diff C^ C | git -C ~/Desktop/bob apply`), so other sessions' uncommitted hunks stay, and run `git reset -q -- <your paths>` on the shared index. The change goes live only at that step, with its tests passing. In the bob repo, the next `bob commit` on main or `bob _sync-main` takes that commit to origin.

Bob: Picker Context (26 Oct 2026) and Bob: Picker Action (31 Oct 2026) both built picker checks this way.

## Stop only your own process; find who holds a lock

`pkill -f <path>` matches every session's process with that path. On 30 Oct 2026 one session's `pkill -f core/server.py` stopped the dev servers of all the Alpha Dash sessions on the Mac. Stop yours by the pid you saved when it started (`echo $! >| server.pid`), or by an absolute path that only your worktree has.

When a job waits on a lock in a shared local Postgres, read who holds it before you name a cause (read only):

```sql
SELECT pid, pg_blocking_pids(pid), state, xact_start, client_port, left(query, 60)
FROM pg_stat_activity WHERE datname = '<db>' AND state <> 'idle';
```

`lsof -nP -iTCP:<client_port>` gives the client's pid, and `lsof -a -p <pid> -d cwd` its folder, which names the session. Message that session; never kill its process. On 30 Oct 2026 a calendar job's `UPDATE dash.person` waited from 16:15:10 on another session's sandbox server, which sat `idle in transaction` from 16:10:17 (both times from `pg_stat_activity`). In your own jobs: commit before any long network step, so no transaction stays open across it; set `lock_timeout` (30 s) and skip the one blocked item, so one stuck holder can't stall every run behind your run lock; and take `pg_try_advisory_lock` at the start when a timer's run and a hand run must never overlap (central raw note `2026-10-30-alpha-dash-email-triage-shared-mac-postgres-dash-find-a-lock-hol`).

That holder was a click-test sandbox: a dev server that loads one day of data inside a single transaction and gives every request a savepoint, so nothing commits and a stop rolls it all back. Such a server keeps every row it wrote (and the `person` rows its upserts touched) locked for as long as it runs. Run it only on a scratch database of your own (a schema-only copy), and make it exit on the shared database's name: on 30 Oct 2026 Meetings Today's `sandbox_server.py` held `dash.person` locks from 16:10:17 to 16:25:30 and stalled the calendar job and Email Triage's Gmail sync until it was stopped by its own pid (its SIGTERM handler rolled back; a killed process's dropped connection rolls back the same way). Central page `shared-mac-processes-and-db-locks`.

## Guard a scheduled send

Before a cron sends mail, check that the last `pmset -g log` power event is `Wake`, not `DarkWake`, and that the 1-minute load is under 12. A send that fires on a dark wake or a hot Mac can fail mid-send and invite a blind resend (central wiki raw note `2026-10-19-alpha-recruitment-sending-crons-need-a-full-wake-guard-dar.md`). A boot gate's load reads at a dark wake or just after a full wake show the wake's storm (94 to 272 with 0 booted on 20 Oct 2026, under 40 two minutes after the full wake), and a cutoff that passed during the sleep ends the run at the first dark wake: read `pmset -g log` before calling either a load fault (raw note `2026-10-20-beta-2-a-load-read-at-a-dark-wake-or-just-after.md`).

## A scratch door for a client under test

To test a door client (the phone app, a new Helper) without touching the live door, run a throwaway `sshd` with the door's settings:

- Use a port of its own. Never 2222 (the live door), 22922 (`tests/run.sh` runs its own door there) or another session's port. Refuse a taken port: `lsof -nP -iTCP:PORT -sTCP:LISTEN`.
- Bind `ListenAddress 127.0.0.1`, and never advertise it on Bonjour: other Macs' beacons knock on any `_bob._tcp` door, and a stray client's keys reach it.
- Keep its host key and logs out of the repo.
- Label every value it serves "scratch door, not proof". A proof of a door feature runs against the real door.

Examples: `ios/BobKit/Tests/scratch-door.sh` (a real `sshd` and a stub gate, for `DoorLiveTests`), `proofs/iphone/fork/tools/stub/run.sh` (made-up rows, for screen tests).

## Back up off the Mac when it is quiet

Post-commit hooks skip the iCloud copy at load 12 or more, so a backup can lag for hours. Run a catch-up only when the load is under 10, no BOOT line is open, no heavy job runs (xcodebuild, gitleaks, a fix gate, emulators; skip `tail` and `grep` log readers and their shell wrappers) and no `.git/index.lock` exists. Copy once, then check the copy.
