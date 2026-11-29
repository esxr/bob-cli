# Sharing one Chrome between sessions

Several bobs drive the same Chrome over CDP: the headed Eta profile on 9223, and headless ones such as 9287. A session that touches another session's tab breaks that session's work. A session that opens a tab on a headed Chrome takes focus from the person at the Mac. Every rule on this page comes from one of those two failures (Conference item I10, 20 Oct 2026).

## Each session has its own browser-harness state

`bob spawn` and `bob restart` start each session with `RC_STATE_DIR=~/.cache/browser-harness/<session slug>`. browser-harness's `rc.mjs` keeps its tab id and lock in that folder as `rc_tab_<CDP_PORT>.json` and `.lock`, so one folder per session already separates the ports. A session that bob did not start (or one started before 20 Oct) still uses the shared default folder: set `RC_STATE_DIR` yourself before calling rc.mjs.

- Close only a tab id from your own state file. The default state file is shared, so the id in it can be another run's tab. `RC_CLOSE_TAB=1` is ignored unless `RC_STATE_DIR` is set.
- Exit 6 (`ABORT: tab locked by pid N`) means another driver holds the lock. Wait and retry. Never delete a lock whose pid is alive.
- On a headed Chrome, run checks with `RC_NO_CREATE=1`: when its tab is gone, rc.mjs exits 5 instead of opening a tab (opening one activated 9223 on 10 Oct).

## Take a page by its URL, read-only

To use a page another session or the person opened, poll `curl -s localhost:<port>/json/list` and pick the page whose `url` matches (for example the one with `linkedin.com`). Never pick by position, never attach to a page you didn't find this way, and never create a tab on a headed Chrome to get one.

## Decide headless from the launch flags

Before any CDP request, read the listening pid's flags: `lsof -nP -iTCP:<port> -sTCP:LISTEN -t`, then `ps -o args= -p <pid>`, and look for `--headless`. A `/json/version` User-Agent check is not enough: a `--headless=new` Chrome with a custom UA looks headed, and the request itself already reaches a headed Chrome. `~/.claude/skills/linkedin-outreach/scripts/headless_guard.mjs` does this check.

## Read the front app with lsappinfo

`lsappinfo info -only pid "$(lsappinfo front)"` takes about 16 ms and needs no TCC permission. An `osascript` System Events read from a process without that permission can raise a dialog that takes the front, which is exactly what it was meant to check. Log the front pid before and after a browser step to give any focus take a name.

## One session's gate Chrome is that session's alone

A headless Chrome that a session started for its own gate or checks belongs to that session: never point your checks at its port. On 22 Oct 2026 Bob: Site Copy ran render checks on CDP 9394, Bob: Site Multipeer's gate Chrome, and both failing gate runs of c02ac45 (21:09:07, 21:18:15) overlapped its calls while the run between passed (central 0ba97ba). Before calling a gate failure a regression, list the port's clients (`lsof -nP -iTCP:<port>`) and grep the other transcripts for that port in the failure window.

## A fresh background tab per check on a headless Chrome

A Gmail tab left open on a headless Chrome for about 10 h hung its renderer at 420% CPU. For a repeated check, open a background tab (`Target.createTarget({url, background:true})`), read, and close that tab every time. `~/Desktop/iota/scripts/inbox_check.sh` (Mac A only) does it for Gmail replies. It prints hex thread ids unmasked, so a reply can be routed without a second search, and masks the snippets.

## Notion's app redirect takes focus

On a Mac with Notion.app, a Notion URL in a browser tab can land on Notion's `/native` page. Clicking its "Or, continue in your browser" link put Notion.app in front at 15:45:40 on 20 Oct 2026 (`~/Desktop/alpha/projects-setup/blocker.md`). Never click it. Read and write through Notion's web API from a tab that already shows the page, and log the front pid before and after each page load (wiki `front-app-change-triage`).
