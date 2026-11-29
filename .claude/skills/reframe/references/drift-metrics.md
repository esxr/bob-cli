# Drift metrics — capability matrix, effort proxies, yield curves, drift number

## The true goal

Default: **real users use the product** (customers complete the core action). Override only with a goal the user states. **Resolve the goal fresh each run**: the session's live goal directive first, then the goal file it names, then the newest `goal-*` file by mtime — never a filename inherited from a prior reframe document; goals supersede each other. Everything else — milestones, gates, audits, coverage — is instrumentation. Drift is effort flowing to instrumentation while the goal-distance stays constant.

## Axis 1 — capability matrix

Derive the 5–8 capabilities the true goal requires. For a consumer app the standard set is: deployed backend, app on a real device, store presence, payments, push, real user feedback. Adjust per project.

Score each capability 0–100% (be blunt: partial infrastructure with no live path is 0%). Annotate each with exactly one stopper type:

| Stopper type | Meaning | Reframe treatment |
|---|---|---|
| Outside wait | An external party must act; a request is filed | Automate the poll + auto-fire; spend zero attention |
| User input | A human the team can reach must provide something small | Batch these; surface as one-minute asks |
| Nobody-tried | No external dependency; simply not attempted | This is the drift; becomes a top priority |

Summarize: "needs N, has M of N; X wait outside, Y are possible now and untried."

**Before scoring a capability 0% ("missing"), search three places**: the client code, the server routes, and the commit subjects (`git log --all --grep=<word>`). Read every grep hit; a word like "forgot" matches code comments as often as features. For a port of an older app, use the old app's surfaces as the denominator (e.g. `find <legacy>/src/app -name page.tsx` and `route.ts`) and map each one, rather than listing gaps from memory.

## Axis 2 — effort shares

Measure where effort went on **at least two independent proxies**, reported separately:

1. **Commit classification.** Bucket every commit in the window: product / verification-meta (audits, gate work, sweeps, doc corrections) / real-world ops (accounts, credentials, filings). Report as n/N per bucket. State the window with both bounds and a time zone (`--since=…T00:00:00+11:00 --until=…`). Count with `--no-merges` and give merges separately: merge commits double-count work. Say which buckets are exact (a subject prefix such as `wiki:`) and which are a reading of subjects. Quote a path glob in a pathspec (`-- 'ios/*UITests*'`) and read the exit code: in zsh an unquoted one aborts with "no matches found" before git runs, and an empty count under a heading reads as 0.
2. **Line volume.** Product code vs test code vs gate scripts + status prose (`wc -l`). This proxy is dominated by big initial commits; use it for stock, not flow.
3. **Artifact counts.** Files per evidence class from the census (references/evidence-classes.md).
4. **Wall time** where timestamps allow (commit times, file mtimes, cadence of recurring runs).

Honesty rules: name each proxy next to its number ("58% of commits — an activity share, not an hours share"). Never average proxies into one figure. Calibrate to project age: measure the project's full span from first commit before calling anything "stalled" or "slow".

## The yield-curve rabbit-hole test

For every recurring meta-activity (hourly audits, repeated gate hardening, re-verification sweeps):

1. List each run with its finding count over its denominator (e.g., sweep 7: 2 false claims / 5 audited; sweep 11: 0 / 4).
2. Plot the trend in prose: the yield curve.
3. Verdict: **earned its cost** while yield was positive (count the false claims it killed); **rabbit hole** once yield is zero for two consecutive runs and the cadence continues unchanged.

This test protects against both failure modes: it credits early meta-work honestly (avoiding overcorrection into no-verification) and names the point where continuation became waste.

**Back-to-back runs are a delta, not a census.** After an outage or a sleep, cron prompts that queued up arrive minutes apart. A run less than 15 minutes after the last one re-measures only what can change in that gap (the deploy, the tag, spend, the one artifact under check), cites the previous document for everything else, and says so in its first paragraph.

## The drift number

Compute two percentages over a stated recent window (e.g., the last 6 hours of commits):

- **Backward share**: effort re-proving what was already proven (re-audits of confirmed claims, gate polish after the gate was validated) — as n/N of the window's commits or hours.
- **Untried share**: effort on capabilities marked nobody-tried — almost always 0%, which is the finding.

State them as a pair: "71% of recent effort re-proved the proven; the 2 self-unblockable rollout items got 0%." The pair is the drift number; a single percentage hides half the story.

## Common drift patterns to check for

- **Certainty polishing**: verification depth grows at the emulator boundary while no evidence class above rank 3 exists.
- **Gate gigantism**: the gate script's line count grows toward the same order as the product's.
- **Audit recursion**: audits of audits; corrections of correction sweeps; a third consecutive confirmation of an already-confirmed claim.
- **Blocked-and-busy**: real external waits exist, and all attention goes to make-work near them instead of to untried capabilities elsewhere.
- **Milestone fixation**: stages close on machine evidence alone, so "8 of 11 done" coexists with 0 humans ever using the product.
