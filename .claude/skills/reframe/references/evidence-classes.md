# Evidence classes — taxonomy, census recipes, and traps

## The five classes, ranked by reality

Rank every proof artifact and every test into exactly one class. The rank order is the evidence hierarchy the reframed requirements will enforce.

| Rank | Class | Definition | Example |
|---|---|---|---|
| 1 | Live third-party / real-world | A result on infrastructure nobody on the team controls, verifiable by an outsider | A published post URL that answers 200 to an unauthenticated fetch; a paid subscription visible in a vendor dashboard; a real API refusal |
| 2 | Deployed-environment | Runs on the project's own production or staging infrastructure, off the dev machine | A Cloud Run health check; a TestFlight session |
| 3 | Local integration | Real product code exercised on the dev machine against emulators, fixtures, or test doubles | An e2e transcript against a local server + Firebase emulators; a suite where every external service is an in-memory fake |
| 4 | Simulator / demo | The product rendered but not exercised end-to-end in a real environment | iPhone-simulator screenshots; a recorded local demo |
| 5 | Prose / self-report | The team's own words about the above | Reports, negative-control narratives, status docs, blocker files |

A **human-session** artifact (a real person using the product on a real device, on video) sits between ranks 1 and 2 and is usually the cheapest missing class.

## Census recipes

Adapt paths per project; the shapes are stable. Run them live — never copy counts from the project's own reports.

```bash
# Artifact census per directory
for d in proof/*/; do echo "$d: $(find $d -type f | wc -l)"; done
find proof -name "*.png" | wc -l                      # screenshots
find proof -name "*.body" -o -name "*.json" | wc -l   # machine transcripts

# Test census
ls backend/test/*.test.js | wc -l
grep -rhoE "\btest\(|\bit\(" backend/test/ | wc -l    # JS
grep -rc "func test" ios/*/Tests/*.swift              # Swift

# What do the tests actually touch?
grep -n "emulator" backend/package.json               # emulator-gated suite?
ls backend/test/doubles/ && grep -nE "^export (function|const)" backend/test/doubles/*.js
grep -rln "realvendor.com\|googleapis.com" backend/test/   # then READ hits: mocked string or live call?

# Volume proxies
find src -name '*.js' | xargs wc -l | tail -1         # product code
wc -l verify.sh *.md                                  # gate + status prose

# Live-state checks (never trust the docs for these)
ps aux | grep -E "monitor|verify|emulator" | grep -v grep
git status --short | wc -l; git log --format='%h %ad %s' --date=format:'%d %H:%M' | cat
```

Classify class-1 artifacts by listing them individually — there are usually few enough to name one by one. If a class-1 artifact cannot be re-verified from here (a URL fetch, an API read, a CLI exit code), it is class 5 prose about a class-1 event; say so.

## The zeros list

The census is incomplete without the enumeration of what does not exist. Standard zeros to check for a product headed to users:

- Deployed servers (staging, production)
- Real devices the app has run on
- Human users; minutes of human use
- Payments processed; store/marketplace presence
- Push notifications delivered; production sign-ins
- External testers with access

State each as `0 <thing>` explicitly. A report that only lists what exists lets the reader assume the rest; the zeros are the drift signal.

## Known traps

- **Mocked URLs that look real.** `googleapis.com` appearing in a test file usually means a fixture string, not a network call. Grep finds the reference; only reading the hit classifies it.
- **Substituted infrastructure recorded as "pass".** A "CDN pass" against a local stand-in, a video hosted through a vendor's pipeline because the real bucket is blocked. The substitution may be legitimate and documented — but it is class 3, not class 1 or 2. Name these in the inflation check.
- **Fixtures presented at the wrong rank.** "HEIC 30/30" from simulator camera fixtures proves the transcoder (class 3), not the phone-to-server path (class 2).
- **Gates that cannot fail.** A check that greps prose, passes on "no failure found", or has never been seen red proves nothing. Credit negative controls where they exist (deliberate breaks, each producing a distinct diagnostic); flag their absence where they do not.
- **Tests of a symptom's marker.** A check for the visible sign of a defect (an ellipsis, an error string, a status code) passes once the sign is removed, even if the defect stays. Test the property itself (each line ends a sentence), or the count that measures it. A test of a precondition fails the same way. Check the outcome in the place it happens (the TTL listing), not the field that would allow it.
- **Permissive test doubles.** A fake looser than the real system (e.g., a transaction double that never aborts) passes broken code. Look for positive controls on the doubles themselves.
- **Self-referential proof.** Reports citing reports. Trace every load-bearing claim to its terminal artifact and rank the terminal artifact, not the citation chain.
- **A route is not a capability.** A server endpoint that no UI calls, or that sits behind a fail-closed guard, gives a user nothing. Before you score a capability, trace the full path: which screen calls the route, which guard runs first (budget, memory, entitlement), and what that guard says on prod today. A write-free probe (a request with a bogus id, where the guard runs before any lookup) proves a refusal with no side effect. Before a probe, read the handler's early returns: an account that fails a precondition (no angles, no brand, no credits) proves only that the route exists. For a provider callback, probe the address the provider calls, not only the service URL.
- **Credits are not output.** A fix that grants credits does not let a user make a post if a fail-closed spend guard covers the same path. Score the capability by the path's last gate, not by its first.
- **Placeholder outputs.** A "saved post" that holds the same stock image for every user proves the save plumbing (class 2), not a user outcome. Never count it as "a user made a post".
- **Patterns from one sample.** "All N outputs look like X" from one run of a generator is one sample, not N. A model writes each batch fresh, so the next batch can differ. Before a report calls something a pattern, read a second sample.
- **Absent keys read as zeros.** A log line or document that lacks a counter does not say the counter is 0: the code may skip the write when a step doesn't run, or the field may have been renamed. Find where the code writes the key and when it skips it before you report a 0.
- **Zeros without a positive control.** A filtered query that returns 0 can be a broken filter or a broken URL. Run the unfiltered (known non-empty) query in the same command before you report a 0.
- **Outage windows read as quiet windows.** "0 commits, 0 deploys, 0 sign-ins" across a window where the network or the machine was down measures the outage, not the project. Before reading a quiet window, count the session's API-error turns and check the sleep log (`pmset -g log`), and a watch that exited in that window may have exited on an error. App traffic right after a wake can be a simulator on the same Mac resuming, not a user: compare the source address with the machine's own before you call it a real phone.
- **Partial reads of a peer's proof (deflation).** Reading only the lines a check needs (a rollback line, an env dump) can miss stronger evidence further down the same file, so the report undersells what is proven and the next decision rests on less than exists. Read the whole terminal artifact before ranking it.
- **Test hooks that skip the user's step.** A DEBUG hook that feeds a fixture in place of a picker, a camera or a sign-in proves everything after that step, not the step. Name the skipped step in the census.
- **A fix proven on a case that never had the defect.** A live read on an input where the old code already behaved passes but can't fail. Check that the old code fails on the same input, or read the input the fix names.
- **One branch read as the whole repo.** `git log` on the checked-out branch misses a peer's other branches and worktrees. Use `git log --all` and `git worktree list` before you state "last commit" or report a fault. A read also goes stale between the check and the send: run it again just before a report about a fast-moving peer goes out.
- **A counter that can't change.** A log counter that reads the same value on every run may be computed so it can't take another one. Read where the code computes it before it backs a claim.
- **Evidence deleted by cleanup.** A test account's cleanup also deletes what the test made (decks, posts, uploads), so nobody can re-read it later. Count only what was saved to a file before the delete, and name who saved it.
- **Local-only proof.** A proof folder that git ignores lives on one machine; a lost disk or a cleanup takes the evidence with it. Run `git check-ignore -v <proof file>` and `git ls-files <proof dir> | wc -l` in the census and name untracked proof in the caveats.
- **Suite-count inflation.** "N tests" where the suite reports fewer executed (skips, nesting). Report both the written and the executed count when they differ.
