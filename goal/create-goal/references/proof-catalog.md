# Proof catalog

A PROOF is an artifact that exists outside the agent's own notes, comes from the real system (the live page, the running game, the remote repo, the production API), has a pass threshold, and was opened by the agent before it was cited. A NOT-PROOF is the nearest look-alike.

Every proof is:
- **real:** produced by running or observing the system, not written by the agent;
- **specific:** names the data it shows (a row, a log line, a field value, a count);
- **thresholded:** says what passes ("0 errors", "≥ 60 s", "HTTP 200", "12+ passed");
- **stored:** saved at a stated path with a subgoal prefix (`proofs/G3-phone.png`) or reachable by a stated command;
- **checked:** images are opened (Read tool) and described; recordings are measured (ffprobe) and sampled; logs are grepped for the claimed line.

Retake any screenshot of a login wall, 404, error, loading or blank screen.

## General

| Evidence | Produce with | PROOF wording | NOT-PROOF |
|---|---|---|---|
| Screenshot of a live page or app | built-in browser (full page), Playwright, `screencapture` | "full-page screenshot of <URL> showing <named data>, saved to `proofs/G1-*.png`" | a mockup; a login, error or blank page |
| Screen recording | OBS, `screencapture -v`, Playwright video | "recording ≥ 60 s (ffprobe duration) showing <event>" | a still frame; a file never watched |
| Command output | shell | "`<cmd>` exits 0 and prints `<line>`" | "it compiles"; output with errors hidden (`|| true`) |
| Tests | the project's test runner | "N+ passed, 0 failed, 0 skipped, covering <cases>" | tests skipped, mocked away or never run |
| Logs | app or server logs, `gh run view --log` | "timestamped log lines showing <event> × N; 0 errors" | a log statement added but never triggered |
| Remote state via API | `curl`, `gh api`, SDK | "`curl … -w '%{http_code}'` → 200; field `x` = `y`" | JSON saved earlier; a local file |
| CI | `gh run view <id> --json conclusion` | "conclusion `success` on commit `<sha>`" | a local run |
| Git | `git log origin/main -1` | "commit `<sha>` on `origin/main`" | an unpushed local commit |
| Dashboards and analytics | screenshot or export | "dashboard screenshot: <metric> ≥ N for <date range>" | the agent's own tally; a projection |
| Email, messages, calendar | Sent folder, thread, event page | "Sent screenshot: recipient, subject, timestamp"; "event with organizer, guest and Meet link" | a draft; "sent" said in chat |
| Public posts and replies (forums, Reddit, Discord) | logged-out fetch (`curl -s -o /dev/null -w '%{http_code}'`, a private tab); for login-only channels (Discord, Slack, private groups) a screenshot plus a read-back of the message | "each row's URL returns 200 logged out with the text shown; Discord rows: screenshot + read-back per row". Name a proof for every channel the goal counts | "each URL resolves logged out" for a channel that has no logged-out view (9 Oct 2026: 3 Discord rows could never meet GOAL-distribution G5); a logged-in view for a public claim |
| Platform access requests (developer apps) | the platform's app or products page; the Gmail API for its mail | "per platform: app id, a status-page screenshot reading submitted, in review or granted, and the confirmation mail's message id; where the platform sends no mail (a self-serve grant), the saved 0-result mail query in that cell" | a draft app; a form not sent; a "none" with no saved query |
| Documents and pages | fetch the page (connector or browser) | "fetched page shows 5 'Hypothesis N:' lines and 1 link to <page>" | "updated the page" with no fetch |
| Media files | `ffprobe`, contact sheet | "ffprobe: h264, 1920×1080, 2-4 min, audio stream; 6 stills viewed" | a render that finished but was never watched |
| Human sign-off | chat reply | "<person> replies 'ship' in chat" | silence; a thumbs-up on something else |

## Roblox games

| Evidence | Produce with | PROOF wording | NOT-PROOF |
|---|---|---|---|
| Quality gate | `scripts/check.sh games/<game>` | "ends with `ALL CHECKS PASSED`, exit 0" | a partial run; a skipped step |
| Unit tests | the template's test runner (Jest-Lua or Lune) | "N+ passed, 0 failed, covering <cases>" | a test with the DataStore or remotes mocked away, for a claim about real saves |
| Playtest console | Studio MCP console output during a playtest | "Output shows `<line>` in 2 sessions; 0 errors, 0 warnings over 3 min" | logs from edit mode; code review |
| In-game screenshot | Studio MCP screen capture, device emulator | "3 screenshots (phone, tablet, desktop) showing <named UI>, 0 clipped text" | the edit-mode viewport; a Figma frame |
| Gameplay recording | Studio or phone recording, OBS; `ffprobe` | "recording ≥ 60 s on the TEST place showing <moment>" | a clip from another place or version |
| Live server logs | F9 Developer Console (server tab), Creator Hub Error Report, Open Cloud Luau execution logs | "server log screenshot: `<line>`, 0 errors for version N over 30 min" | Studio-only logs for a claim about live servers |
| Published version | Open Cloud publish response; place versions API | "publish response `versionNumber` = N for the TEST place ID" | a local `.rbxl`; a publish to the wrong place |
| Performance | MicroProfiler capture, Developer Console memory, frame counter | "p95 frame ≤ 16.7 ms over 60 s; client memory ≤ 1,200 MB on the phone" | "no lag in my playtest" |
| Saved data | Open Cloud DataStore entries API; rejoin test | "entry for test user shows `LoginStreak` = 2 after rejoin" | a mocked profile |
| Monetization | game pass and developer product APIs; Creator Hub sales | "pass N on sale at 99 R$ (API JSON); receipt log for a test purchase" | a pass created but off sale |
| Analytics | Creator Hub Analytics screenshots | "D1 ≥ 15% for the 2026-10-10..16 cohort; median session ≥ 8 min" | pre-launch estimates |
| Store page | experience page, thumbnails API | "game page shows icon, 3 thumbnails and version date ≥ 2026-10-06" | a local PNG |
| CI | `gh run view` | "`check` job conclusion `success` on `<sha>`" | a local `check.sh` run for a claim about CI |

## Wiki and skills (every goal)

The goal's Done line carries these thresholds; the agent that runs the goal never reads this catalog.

| Evidence | Produce with | PROOF wording | NOT-PROOF |
|---|---|---|---|
| Wiki read first | `/bob knowledge search <terms>` (or `/llm-wiki` query; `git log --format='%cI %s' -- llm-wiki/`) | "the search in the transcript, or a `wiki:` commit, dated before G1's first commit" | "checked the wiki" in chat; a query logged after the work |
| Skill map | `skills.md` in a tracked folder | "`skills.md` names the skill used for each G and lists every gap" | a skill list with no G mapping; a map in a gitignored folder |
| New skill | `/plugin-dev:skill-development`; the project's reviewer (e.g. the `plugin-dev:skill-reviewer` agent) | "`SKILL.md` with `name`, `description`, `version`; reviewer report with 0 critical issues; listed by the Skill tool" | a draft in chat; a skill never loaded |
| Sub-skill | the same | "parent skill diff shows the mode section, the `references/` file and the version bump; reviewer 0 critical" | a new top-level skill that duplicates the parent's triggers |
| Wiki loop | `/bob knowledge unsupervised: ...` (or `/llm-wiki`) every 3 h, a recurring `CronCreate` | "`bob knowledge log -n 200 \| grep \"<session name>\"` (or `git log -- llm-wiki/`) shows ≥ 1 entry per 3 h of active run; `CronList` shows no wiki loop after Done" | one manual ingest at the end; a loop left running after Done |
| Reframe loop | `/bob reframe the live /goal: ...` every 3 h, self-armed | "1 `reframe-<HHMM>.md` (or its 'no change since' line) per 3 h of active run, no two runs under 2 h apart, each naming the goal source it scored against; `CronList` shows no `/reframe` job after Done" | one reframe at the end; a reframe scored against an old goal file; a matrix that no later step follows |

## Common NOT-PROOFs

- The agent's summary, CRM cell, checklist tick or chat message.
- A file that exists but was never opened; a count of rows the agent wrote itself.
- Mocks, stubs, dry runs and local runs, when the claim is about the real system.
- A run that "mostly worked"; steps done by hand mid-run; retries with the failing step removed.
- A screenshot of the wrong place, account, version or environment.
- Evidence older than the change it's supposed to prove.
