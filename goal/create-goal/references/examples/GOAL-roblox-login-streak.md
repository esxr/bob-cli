# GOAL: Daily login streak live on the TEST place by 2026-10-06 17:00 AEST

Game: `games/hello-saraswati`. TEST place only; PROD needs the owner's "ship" in chat. Times AEST.

**MOST IMPORTANT: no PROD publish**
- `scripts/publish.sh` runs with the TEST place ID only. A PROD publish fails the goal, even if the build works.

**Rules**
- The server owns the streak; the client only displays it. Remotes live in `net/game.blink`.
- Rewards live in `src/shared/Config.luau`: `STREAK_REWARDS = {10, 20, 30, 40, 50, 75, 100}` coins.
- Run `scripts/check.sh games/hello-saraswati` after every change.

**Proof: made by the agent from the running game; the founders check nothing**
- Save proofs in `games/hello-saraswati/proofs/2026-10-streak/` as `G<n>-<what>.<ext>`. Open every image before citing it; retake a loading screen, error or blank frame.

**Wiki and skills: before G1, then every 3 h; reframe every 3 h**
- First run `/llm-wiki` on login streaks; check existing skills (`/economics-design`, `/ui-design`); `skills.md` (proofs folder): skill per G, gaps.
- Gap = a step done ≥ 2× with no skill: propose a skill, or a sub-skill (mode + `references/` file in the skill it specializes); build or update skills only via `/plugin-dev:skill-development`.
- `/llm-wiki unsupervised: ingest this run's new findings, skip if none; update the skills and sub-skills they touch` every 3 h: a recurring `CronCreate` `m */3 * * *` (m not 0 or 30; not `/loop 3h`); `CronDelete` it at Done.
- `/bob reframe the live /goal: proof on disk vs claims, drift; act on its goal matrix` every 3 h: run it once; each run arms the next with a one-shot `CronCreate` 3 h after it ends; `CronDelete` it at Done.

## G1: Streak logic passes 12+ tests
- TO-DO: `StreakService` counts UTC days; a missed day resets to day 1; day 8 wraps to day 1.
- NOT TO-DO: No `os.time()` on the client. No DataStore calls outside `DataService`.
- PROOF: Test run output: 12+ passed, 0 failed, covering same-day rejoin, next day, 2-day gap and the day 7→8 wrap; `check.sh` ends with `ALL CHECKS PASSED`.
- NOT-PROOF: "Tests written". A run with tests skipped.

## G2: Streak survives a rejoin on a Studio server
- TO-DO: Save `LoginStreak` and `LastLoginDay` in `Types.PlayerData` and `PROFILE_TEMPLATE`.
- NOT TO-DO: No streak reset on a same-day rejoin.
- PROOF: Studio MCP console log of 2 playtest sessions: both print `streak=1` with the same `day=` value; 0 errors in the Output.
- NOT-PROOF: A log from edit mode. A mocked profile.

## G3: Reward popup fits 3 screen sizes with 0 clipped text
- TO-DO: The popup shows day N of 7 and the coin reward within 2 s of spawn; a tap anywhere closes it.
- NOT TO-DO: No purchase prompt on the popup.
- PROOF: 3 device-emulator screenshots (iPhone SE, iPad, 1080p desktop): all 7 day tiles, the reward number and the close hint visible, 0 clipped text.
- NOT-PROOF: The Figma frame. One desktop screenshot.

## G4: TEST place runs the build with 0 server errors for 30 min
- TO-DO: `scripts/publish.sh` to TEST; join from the Roblox app on a phone; play 30 min across 2 sessions.
- NOT TO-DO: No PROD place ID anywhere in the command.
- PROOF: Open Cloud publish response with `versionNumber`; F9 server-log screenshot with `streak=` lines and 0 errors; phone recording of the popup, ffprobe duration ≥ 60 s.
- NOT-PROOF: A Studio playtest. A recording of a different place.

## Done when
G1-G4 PROOFs are in the proofs folder; `skills.md` maps G1-G4; `git log -- llm-wiki/` shows this run's wiki commits; the owner replies "ship" in chat.
