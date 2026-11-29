# Disk space on a shared Mac: wipe unused worktrees and data

The owner, Tue 10 Nov 2026, after a 2 TB disk filled up: "save this in the relevant skills ("/bob" "/alpha" etc.) using /skill-development skill to constantly wipe unused workstrees and data please".

What filled it (9-10 Nov 2026, run "Alpha: Disk Cleanup", proofs in `~/Desktop/alpha/ops/proofs/disk-1109/`): 1,947 GB used at the start, 488 GB at the end.

| Source | GB | Why it stayed |
|---|---|---|
| Instruments `.ktrace` files in `$TMPDIR` | 425.6 | `xctrace record` with no `--output` writes there and never cleans up |
| `xrgpu_aps_*` GPU trace files in `$TMPDIR` | 14.0 | same cause |
| Git worktrees `~/Desktop/bob-*` | 119.5 | about 3 GB each with build folders; nobody removed them after the merge |
| Scratch, transcripts and job folders of ended sessions (`/private/tmp/claude-501`, `~/.claude/projects`, `~/.claude/jobs`) | 35.9 | the folders outlive the session |
| Scratch of live sessions, removed by each session when asked | 83.3 | builds, worktrees and traces the task no longer read |
| `~/.local/state/bob/perf/traces` | 40.3 | speed traces kept after the gate read them |
| Xcode copies, simulator runtimes, DerivedData | 169.7 | normal growth, plus copies nobody used |
| Caches (`~/Library/Caches`, `~/.cache`, `~/.npm`, app caches) | 162.4 | normal growth |

GB before minus GB after, summed from `removed.csv`: 1,526.6 GB from ticked items in all (the other 559.2 GB was git-ignored build folders, models, VMs, apps and old projects). The live-session row is the sum of their replies in `run-log.md`; it is not in the 1,526.6.

On a Mac that has the `disk-cleanup` skill (`/disk-cleanup`), use it for a full cleanup: it adds a measure script, the 17 places that held space, the picker format and the traps. This page is the short version that travels with the bob repo.

## The rules

1. **Clean your own scratch when a task ends and before `bob retire`.** Delete the builds, traces, worktrees and copies that your session made and no longer reads: in your scratchpad, in `/private/tmp/<yours>`, in a bench or build folder. Keep notes and every file a proof or report cites. This needs no picker: these are your own files. Report the GB freed in the task's report.
2. **Never write Instruments traces to `$TMPDIR`.** Always run `xctrace record --output <scratchpad>/<name>.trace --time-limit <N>s`, and delete the `.trace` once its numbers are in the proof.
3. **Anything that is not your own goes in a checklist picker first.** `multiSelect: true`, one option per item group with its path and GB. An unticked item stays. Remove only paths read back from the ticked rows, with the scripts below. This covers other sessions' worktrees and scratch, caches, apps and `/Applications`.
4. **A worktree in use stays.** Skip a worktree when its tree is dirty, a commit is not on any remote, it is locked, a process has its cwd inside, a link or LaunchAgent points into it (on 10 Nov `~/.local/bin/bob` ran from the removed `~/Desktop/bob-main`), or it had a commit or checkout in the last 24 h. A worktree with saved edits can go only by its own tick, and `remove_worktrees_patch.sh` saves the edits first.
5. **Never offer:** `~/.claude/skills`, `~/.claude/projects` of live sessions, `~/.local/state/bob` (its `perf/traces` only by its own tick), Keychains, Bitwarden data, the Photos and Mail libraries, `~/.ssh`, `~/.config`, another session's open worktree. `remove_batch.sh` refuses these and their parent folders.
6. **No `sudo`** without a picker yes for that command. For root-owned items (`/Applications/Xcode.app`, `/usr/local/texlive`), write the command into a script file and open a cmux tab with `--focus false` where the owner runs it; never type his password.
7. **Ask a live session; never delete its files yourself.** SendMessage it with the folder and GB, ask it to delete what it no longer reads and reply with the GB freed. On 9-10 Nov, 7 sessions freed 83.3 GB this way in two rounds of messages.

## The routine (constant wipe)

The Alpha standing list (`~/.local/state/alpha/standing.md`, read by the `/alpha` hook) holds the line "Disk hygiene". When it is DUE, the daily agent runs:

```bash
LOG_DIR=~/Desktop/alpha/ops/proofs/disk-$(date +%m%d)
mkdir -p "$LOG_DIR"; taskpolicy -b ~/.claude/skills/bob/scripts/disk/disk_scan.sh "$LOG_DIR/scan.tsv"
```

`disk_scan.sh` deletes nothing. It prints a total per group to stderr and writes one row per item (`group<TAB>path<TAB>GB<TAB>why`):

- `wt-clean`: a worktree that passes rule 4.
- `scratch-dead`: `/private/tmp/claude-$UID/<project>/<session-uuid>` of a session that has no `bob roster` row, whose transcript has not grown for 24 h, and that has no open file inside. If `bob roster` returns nothing, it skips this group.
- `traces`: `*.ktrace`, `xrgpu_aps_*` and `*.trace` in `$TMPDIR` and `/private/tmp` that are older than 60 min and not open.

It runs in about 3 minutes (the `du` of each worktree takes most of the time). Then:

1. If the rows add up to under 10 GB and the disk is under 60% used, set the standing line's `next` to the next weekday and stop.
2. Else ask live sessions first (rule 7). Then open one checklist picker: one option per group, or per item when a group has 4 or fewer, each with its path and GB.
3. Write the ticked rows to their own list files and run the removal scripts:

```bash
awk -F'\t' '$1=="wt-clean"' ticked.tsv > wt.tsv; awk -F'\t' '$1!="wt-clean"' ticked.tsv > rest.tsv
LOG_DIR=... ~/.claude/skills/bob/scripts/disk/remove_worktrees_patch.sh wt.tsv 1
LOG_DIR=... ~/.claude/skills/bob/scripts/disk/remove_batch.sh rest.tsv 1
```

4. Read `removed.csv` back: every row should have `0.000` in the GB-after column and a non-zero `ls` exit. `run-log.md` lists each `HOLD` (a file was open) and `SKIP`. Update the standing line with the GB freed and the df.

## Traps that cost time on 9-10 Nov

- **`git -C <folder>` walks up.** On a plain folder inside a repo, it reports the parent repo's branch and status. `ios-release-artifacts` (a git-ignored folder of Delta release builds) looked like a clean worktree that way. Test `[ -f "$w/.git" ]` first: a worktree has a `.git` file, a main repo has a `.git` folder.
- **`~/.claude/projects/*/memory` is not a session.** A filter on "not in the roster" caught 140 `memory` folders. Match only session-uuid names (`^[0-9a-f]{8}-...-[0-9a-f]{12}$`).
- **"Git-ignored" is not "unused".** Drop `.env`, `.claude/worktrees`, settings and lock files from ignored-folder lists.
- **`xcrun simctl runtime delete` returns at once.** The runtime is removed in the background; check `xcrun simctl runtime list` a few minutes later before you report the GB.
- **Names can be wrong.** "Old Xcode copies" took Xcode-27.0, the release Xcode for Delta's App Store builds. Before you offer an app, check `xcode-select -p`, the project's build notes and `mdls -name kMDItemLastUsedDate`. Label an item by what it is used for, not by its version number.
- **`du` overcounts APFS clones** (simulators, Xcode copies). `df` after each batch is the only true number.
- **A Trash is not free space.** `xcodes` and Finder move files to `~/.Trash`; only the owner empties it (it needs Full Disk Access to read, so ask in the picker).
- **Other sessions keep writing.** On 10 Nov the disk grew by 45 GB during the day while batches ran. Measure `df -H /System/Volumes/Data` before and after each batch (the scripts append to `df-batches.txt`).

## Files

- `scripts/disk/disk_scan.sh [OUT.tsv]`: the read-only scan above (`MIN_GB`, default 0.2; `SCAN_ROOTS`, default `~/Desktop /private/tmp`).
- `scripts/disk/remove_batch.sh LIST.tsv BATCH`: `rm -rf` on the listed paths only, with the root and protected-path checks, an `lsof` hold, and `removed.csv`, `df-batches.txt` and `held.tsv` in `$LOG_DIR`.
- `scripts/disk/remove_worktrees_patch.sh LIST.tsv BATCH`: for each worktree, it saves `git diff HEAD --binary`, a tar of untracked files (it lists secret-like names but does not copy those files), the branch, HEAD and unpushed count to `$LOG_DIR/patches/`, then runs `git worktree remove --force --force`. The branch stays in the main repo, so `git worktree add <path> <branch>` and `git apply` bring the worktree back.
