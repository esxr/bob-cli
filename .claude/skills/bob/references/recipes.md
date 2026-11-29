# Recipes: where a solved job already lives

Pointers to tools other bobs built and used, one line each on when to use them (Conference item I14, 20 Oct 2026). This page runs nothing. Read the target before using it, and check `bob knowledge search <terms>` for newer notes. Paths under `~/Desktop` are on Mac A only; skills under `~/.claude/skills` are on any Mac that installed them.

| Job | Where | When to use it |
|---|---|---|
| App Store Connect reads and writes | `~/.claude/skills/asc-api` (skill) | Any iOS session: builds, testers, review state. An altool JWT; one-way steps are refused without a ref. |
| Do testers use a build? | delta-ops `references/testflight-release.md`, "To check whether testers use a build", on the Delta branch `oct/jamie-feedback` (worktree `~/Desktop/epsilon/delta/.worktrees/jf-int-ios`, Mac A only) | Before calling a TestFlight build done. Sum `betaBuildUsages` per build with `jq group_by` and read an older build as a control. A VALID build is offered, not used: one build sat 13 h with 0 installs. |
| Static site deploy | `~/Desktop/epsilon/beta/.claude/skills/beta-ops/references/site-deploy.md` (Mac A only) | Before any static deploy: find the branch the live site came from, diff the live config, print the undo release first. It caught a deploy that would have rolled a site back. |
| Scrape a page with no browser | `~/Desktop/iota/scripts/fc_check.sh` (Mac A only) | Find an address an agency publishes after a bounce (550 5.4.1). Firecrawl to an md5-named JSON, with one retry at the 12-a-minute rate limit. |
| Is the iPhone in a call? | `in_call()` in `~/Desktop/iota/proofs/shortlist/scripts/sms_send.py` (Mac A only) | Before any WDA tap: POST `/session/<sid>/wda/apps/state` with `{"bundleId":"com.apple.InCallService"}`; state ≥ 3 means a call, so tap nothing. A call with the screen dark is not in the app's WDA tree. |
| WDA when iproxy sees no device | `~/.claude/skills/iphone/references/wda.md` | When WDA logs `127.0.0.1:8100` but nothing answers: read "Tunnel IP Address" from `xcrun devicectl device info details` and use `http://[<tunnel>]:8100`. |
