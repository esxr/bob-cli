# The parity-board sub-skill: an hourly judge of every state on main

Field record: Bob: Parity Judge, 2 Nov 2026 (GOAL-p-judge.md G3). 5 builder sessions each make one area of nodeterm's
507 states on their own branch; the Judge alone decides PASS, and only on a build of main. Boards on main: 2e985a98
(19:36, 10 of 507), 937d151a (20:44, 16 of 507), each with 0 of 572 baseline parts lost. The scripts live in the bob
repo's `proofs/parity/tools/`: `board.sh`, `main-fails.sh`, `check.py`, `outlines.py`.

## What one board does

1. **Take main's newest head** into a detached worktree of its own (`~/Desktop/bob-p-judge-main`): the newer of the
   local `main` and `origin/main`. Run the script from the Judge's own worktree, never from the checkout it judges,
   since the run moves that checkout.
2. **Build** with `helper/build.sh --app-only --key none --out <state dir>/build` under
   `/usr/bin/lockf -t 1800 /tmp/parity-build.lock`, so only 1 parity build runs at a time on the Mac. The build stamps
   `BobBuiltAt` (the commit time) in Info.plist: read it to know which sha a build is.
3. **Check with main's own `check.py`** (and its own `features.json`, `areas.json`, `baseline.json`) over every state:
   `--all --jobs N --out <dir>`. A builder may run the check on a branch build to work, but only a main build counts.
4. **Write the board** (`proofs/parity/board.md`): a header with the main sha, the time, the app path, the PASS count,
   the lost count and the check's `--jobs`; a table of PASS per area; one row for each state (state, area, PASS or the
   first failing part with its reason). Commit that one path with `bob commit -m ... -- proofs/parity/board.md`.
5. **Log** each step with a time to `run.log` in the state dir (build seconds, check seconds, the board line, the
   commit). A board proof reads these lines, not a summary.

A run holds a pid lock file; a second run exits 3 while that pid lives. The cron step reads the lock first: a live pid
logs "board <pid> still running" in the fire log and goes on to the steps that don't need a new board.

## Pace and load

- Build about 11 min and check about 23 min for 507 states at `--jobs 4` with the 1-min load at 120 (2 Nov 2026
  20:10-20:44). The whole run fits an hour; a slower one makes the next fire find it still running, and the board can
  then reach 2 h old.
- Run the check at `--jobs 2` while any `bash tests/run.sh` runs (its false FAILs come with load), else `--jobs 4`
  (bob-4a, 2 Nov 20:27). Write the value in the header.
- Builders run `check.py --jobs 1`; only the board uses more.
- **Never check on a locked screen.** Bob's in-process AX reads find no element and posted clicks do nothing while the
  screen is locked: on 3 Nov 2026 (locked from 00:40:30) 2 states at `--jobs 1` read "baseline 542 lost of 572" on a
  build whose board had 0 lost. A dark display alone is not the cause (2 Nov 19:56-23:14 the display was off and boards
  passed): read the lock, `ioreg -n Root -d1` `"CGSSessionScreenIsLocked"=Yes` (count with `grep -c`, since
  `grep -q` under `pipefail` can return 141). `board.sh` waits while it reads Yes, samples it every 10 s during the
  check, and commits no board whose check saw a lock (exit 6). A state whose run spans the lock moves to FAIL (tab-rename
  on board 90476996): recheck it at `--jobs 1` after the unlock before telling its builder it broke.
  A builder's part 5 falls under this too, and `check.py` prints no warning: on 4 Nov 2026 rc31's part 5 (20:11-23:26) and
  X Theme's (21:29-23:22) both ran locked and both were thrown out. Wrap it: wait for the unlock, sample
  every 10 s, stop and restart on a lock (`proofs/next-ux/` report, "rc31"). A 3.5 h `--jobs 1` run rarely fits between locks.
  A goal that measures only part 5 needs no full run: `reachable()` counts an item when a probe prints it or this run's
  screens show it, so `--states` of 3 can only read the same or more lost than all 507, and it takes 90 s (rc31, 5 Nov 2026).
- **The suite on rc30 or rc31's notarized Bob fails 7 more rows** in "skill install" ("cli installs the skills bob builds on" and 6 more):
  they have no reframe, whip, ste or llm-wiki, because `helper/skill-clean.approved` had no `skills:` line (rc31 read 9 failed on
  the notarized binary, 2 on a test build of its sha). The owner's yes added that line on 5 Nov 2026 14:41:30, so later notarized
  builds carry them. A `--notarize --app-only` build shows what one holds, with no notary step: "skill install" read 43 passed.

## Keep the long suite apart

Never put the full test suite inside the board run. On 2 Nov 2026 the first board's suite step would have held the
board lock for hours behind 3 queued suites on the shared test lock. Run it as its own script with its own lock
(`main-fails.sh SHA`):

- Copy the board build (`ditto`) only when its `BobBuiltAt` equals the sha's commit time, and do it before the next
  board rebuilds that folder. The app's plugin folder is read-only: `chmod -R u+w` the old copy before `rm -rf`.
- Wait until no `bash tests/run.sh` runs (main's suite goes last; short builder runs go first), then run the suite
  minus `## fleet` on its own detached worktree, and write the FAIL lines to `proofs/parity/main-fails/<short>.txt`.
- Run it only for the newest boarded sha. A run for an older sha that waited behind other suites is stale once main
  moves: on 2 Nov the 9e1d1a6b run waited 61 min and was stopped.
- "No `bash tests/run.sh` runs" is not enough to go last: on 3 Nov 2026 at 00:21:19-20 main's suite and a builder's
  waiter both saw none and started, and main's suite took the test lock first. Each session's waiter writes
  `/tmp/parity-<name>.pid`; main's suite also waits while any such pid other than its own lives, looks again 10 s
  later, and writes its own (`/tmp/parity-judge-main-fails.pid`) (program.md, 3 Nov 00:22).

## A builder's landing suite against main's list

A builder lands on main only with 0 new FAIL lines against main's list (program rule 3). Read its suite that way:

1. Compare FAIL lines by name with the newest `proofs/parity/main-fails/<short>.txt`, with numbers and temp paths
   taken out of both sides (a pid, a count, `/tmp/bob-tests.XXXX`). A compare of counts hides one FAIL that swaps
   for another.
2. For each new name, read the line under it in the log (`grep -n -A1 "<name>" LOG`). The line `bob: 1-min load still
   >= 100 after 300 s; not booting a session` (`>= 12` at a sha before 4 Nov 2026; `RAM still low after 300 s` from 18:19 that day on) is `bin/bob`'s boot gate (`LOAD_MAX`, now `RAM_MAX`), which exits 3. The `bob
   reopen` tests that expect exit 3 then fail on their text alone, so a run at or over that sha's gate adds them.
3. Call it a load fault only when `git diff --stat SHA main -- bin/bob tests/run.sh` prints nothing and the branch
   changes no file under `bin/`, `tests/`, `helper/` or `.claude/` against its merge base. Write the line, the load
   and both checks in the suite record, and tell the coordinator. A rerun of that section passes only under that sha's gate.
   On 3 Nov 2026 Onboarding's landing 4 suite (7dd811b6: 783 passed, 8 failed) had 1 new FAIL by name, "reopen
   refuses while a tab of that name is open", at load 28. bob-4a counted it as not new and asked for no rerun, since
   a rerun at load 30 would fail the same way. The same test failed in Onboarding's 0272db2d run and Menus' suite4,
   and passed in the 0272db2d rerun (wiki note "A new bob reopen FAIL in a landing suite can be the load gate").
4. A rerun of some sections (`BOB_TEST_ONLY='a|b'`) also needs the sections that make their tools. `## pause` makes
   `pb` and `$T/bin-pause`, which `sessions in tmux` calls. On 2 Nov 2026 the 0272db2d rerun without `## pause` gave 3
   new FAILs there (exit 127), and all 3 passed in a short run with `pause` in the filter.

## After each board

1. Make the outline sync script from the board's `check.json` and compare its PASS set with the last synced set; on a
   change, one `use_figma` call (figma skill, outline-sync mode), then a shot of each newly outlined frame for the
   proof (that mode's `fetch_shots.py` and `shot_sheet.py`).
2. Tell each area's builder about each state that moved PASS to FAIL or FAIL to PASS (`bob lint` the text first).
3. Commit the fire log, the call log and the synced set on the Judge's branch, land them on main by path
   (`proofs/app/graph-terminals/merge-by-path.sh BRANCH MSGFILE`, after merging main into the branch; then push and
   `git merge -s ours main` on the branch).
4. Push the board commit: the builders read `origin/main`. `board.sh` pushes `main:main` after its commit and logs a
   failed push (bob-4a, 2 Nov 2026 21:59: 56d12477 sat 1 ahead of origin until pushed by hand).

## The cron

A recurring `CronCreate` at a minute that is not 0 or 30, with the steps above in its prompt. A cron fires only while
the session is idle, and a replaced job loses the hour (19:xx on 2 Nov had no fire after the job was replaced at
19:40). `bob fires "<session>"` lists the fires, and the board header gives the time. A board run by hand counts for
the board's age, not as a fire.

## Check changes after the first board

Once a board has run, a change to the check moves states, so it goes to the owner first: queue each ask with its
reason in a file (`check-changes.md`), measure the states it moves by running the check as on main and a scratch copy
with the change on the same build at `--jobs 1`, then ask in one picker. Kinds that came up: a HAND row (a control
whose press can't reach its `to`, such as a field that needs typing), a SKIP row (a control the shot doesn't hold), and
a name rule (a study name cut at 80 characters). Run the measure as a script that waits while the screen is locked,
writes `/tmp/parity-<name>.pid` so a main-fails waits for it, and samples the lock every 10 s during its runs: a run
with a lock sample counts for nothing (C8-C13, 3 Nov 2026, queued while the screen was locked).

Read a FAIL's time before telling a builder. Part 1 or 3 "front app changed" means the front app changed during that
state's run; until rule C7 is on main any app named Bob counts, so the owner bringing his own /Applications/Bob.app forward
failed 6 Settings states on board de926e7f (2 Nov 23:14:45-23:15:55) that passed 6 of 6 at `--jobs 1` on the same
build. C7 (waiting on the owner's pick, 3 Nov 2026) compares the new front app's bundle path (`lsappinfo info -only bundlepath ASN`) with the app under check.
