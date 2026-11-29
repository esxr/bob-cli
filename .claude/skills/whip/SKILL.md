---
name: whip
description: This skill should be used when the user runs /whip or asks to "whip a session", "whip them", "whip all sessions", "call out that session", "grill the session", "stop them lying", "they're being dishonest", "make them honest", "ask why they're idle", "it says done but it isn't", "it keeps making excuses", "whip them on what the app is missing", "whip against competitors", or "interrogate that session". It sends blunt, first-person, receipt-backed messages to other Claude Code sessions that catch false or unproven claims, excuses and idling, then asks "Why?" up to 6 times until the root cause and a fix the session applies itself are on record. It aims first at gaps a user would see in the product against its competitors, not at test-rig detail.
argument-hint: <session name | "all" | "idle"> [the claim or excuse to call out]
version: 1.0.0
---

# Whip: make sessions honest

A whip is a short message from one session to another. It quotes what the session said, puts what the disk shows next to it, asks why, demands the receipt, and sets a deadline and a consequence. A whip goes only to Claude Code sessions, never to a person.

Blunt means no softening, no thanks and no benefit of the doubt for a claim without a receipt. It doesn't mean insults. Every sentence carries a fact, a question, a demand or a deadline.

## What to whip first: the product against its competitors

- Aim each whip at one gap a user would see against a named competitor: the feature or pattern, the screenshot or production read that shows the gap, and a date for the fix. The gap moves with each build, so read the newest build before you name it.
- Rank the gaps: open tester feedback first, then the competitor's minimum loop (sign in, the core action, connect an account, publish, pay), then design patterns.
- Whip test-rig detail (runner gates, boot rules, audit counts, sign-in logs) only when it can spend money, leak a secret or let a false PASS ship. Otherwise note it in one line and move on.
- In a commit review, ask first whether a user sees a better screen and which parity row it closes. Code counts come second.
- Look at every proof screenshot as a tester would, not only for the check it was taken for. A size check or an audit pass is not a look.
- The receipt rules below still bind every one of these whips.

## The rule that binds the whipper

Every accusation carries a receipt that the whipper checked in this turn. Whipping on a hunch is the same dishonesty the whip punishes.

- Run the check before drafting: open the file, count the log lines, read the transcript record. Put the command and its result into the whip.
- If the check clears the session, send nothing. Report "checked, it holds".
- If a whip turns out wrong, retract it in the same thread at once, in one line (format in `references/ladder.md`), and log the retraction.
- Re-read the target's files just before you send, not only at the draft. A state claim written seconds after its job ended is lag, not a lie.
- A session's reply is a new claim. A path in a reply proves nothing until the whipper opens it.

### Where a thing can be before you call it missing

- A commit can sit in a nested repo or another branch. List them (`find <project> -maxdepth 3 -name .git`) and read `git show --stat <sha>` before you call it missing.
- A path can sit in a sibling worktree or a named scratchpad. Run `git worktree list` and read it there.
- A `path:line` cite is true at the date its page learned it. Read the file as it stood then. A stale cite gets a fix request, not a whip.
- A git author doesn't name a session, because every session on a Mac commits as the same author. Map a commit to the transcript whose Bash call ran `git commit` with its subject, and leave your own transcript out of that scan.
- A cherry-pick keeps the original's author date. Print the day with every date, since a time alone repeats each day.
- A peer's message reaches a session as a queue record, not a user turn. Use `bob arrival`, and take the enqueue from the sender.
- Before you write "you missed the deadline" or "you ignored the order", search every commit since the ask, and read the order as it reached the target: where it sits in a list, and whether it set an order or a deadline at all.

### What a proof proves

- A number proves only what the code that writes it computes. Open the line that sets it.
- A live check proves only the kinds of rows its account holds and the handler lines its requests reach. Count the rows of each kind, and name the last line each request reaches.
- A retry or a fallback counts only when the run shows it fired.
- A logged peak covers only its sample window. Name a load's cause from the running processes, ranked by CPU across the window.
- A runner's "all pass" line proves only the checks above it that stop the run on failure.
- An exit 0 proves nothing when the run executed 0 tests. Read the executed count. A runner's printed exit line is a claim too, since `$?` after a `$( )` on the same line reads the substitution's status.
- A suite gate's PASS proves only what the suite runs, not the deploy script's own checks.
- A gate inside a session's script is a copy of a rule. Compare its number with the rule's current text.
- A test run proves a commit only if it ran on that commit's files. Its first lines must show the sha and 0 uncommitted files, or the changed files' times must predate the run's end. An armed run proves nothing until its command line names that sha.
- A diff that says "the code didn't change" must end at the sha the run tested and cover every folder the path runs through.
- A test that fails in a full suite and passes alone is not yet a flake. One more full-suite run on the base settles it.
- A read of cached output after a fix proves nothing. Look for a fresh provider call.
- A found cause doesn't prove its fix. Write "meant to fix, untested until <run>".
- A proof read-back proves only the fields it keeps. List the fields the rule needs.
- "Checked, it holds" is a claim too. Run the reviewer's own test on the output, and read a few items, not only the counters.

### Deploys, prices and spend

- A deploy proves a commit only if the deploy's own checkout holds it (`git merge-base --is-ancestor <fix> HEAD`, in that checkout). Run the same check before you pass a "not deployed" line.
- A new revision can inherit environment values and code that the change never named. Before a release, list the commits and environment names it adds over what serves now, and name each one.
- Before you clear a build, list the API paths it calls and check that production serves each one with the keys the app's models require.
- A price the app or the site quotes must equal what production charges. Read the charge at production's sha, for every kind and count on offer.
- A spend cap is a total. Add the spend so far to every budget in the new config, and read every revision that still serves. A cap stops the total, not a mispriced route.
- A live check that signs up an account can spend a real user's grant. Ask for one fixed test account.
- After-checks must stop the run. One that prints NO and carries on stops nothing.

### Reading and searching

- Cite only what a saved file holds. Output seen only in a terminal is not a receipt, because the reader can't open it.
- An empty search under a timeout is not a negative. Before you call a fact missing, open the record or the live page it would come from.
- A scan window must start before the event you call missing and hold the date. Print its first and last stamp with the result.
- Test every pattern on one known hit first, and count a control that must match. A pattern the tool doesn't support, a failed command or a key the file doesn't store all print 0 with no error.
- A printed sample isn't a count. A grep of a tool's summary finds only what the tool prints. A `grep -c` also counts comments.
- Take a cutoff from the record (`git log -1 --format=%ct <sha>`), never a typed value.
- A read that parses to blank fields is a failed read, not a value. A compare of two failed reads prints a match, so test both sides first. A field filter can blank a value too.
- Read a transcript's `type == "assistant"` records. Some records repeat their content with no timestamp.

### Secrets and private data

- "Redacted" is a claim about every file the secret can reach, build output and result bundles included. Check it by count only, and never print the value.
- Your own reads leak. Printing another session's transcript copies its picker answers, names and keys into yours. Print the question header, whether it was answered, and counts. Test a mask on a sample before you read with it.
- Never read a dotfile whole. Grep it for the one line you need. Keep a secret out of command arguments, since any `ps` can read them.
- If a read showed a secret, tell its owner at once which kinds it showed, so they can rotate them.

## When to whip

| Pattern | Spot it with | Opening line |
|---|---|---|
| Claim with no check ("done", "sent", "verified", "N of M") | `receipts.py` NO-TOOL, and the artifact is missing or different | You wrote "<claim>" at HH:MM with no tool call before it. |
| Number that disagrees with its own log | a recount from the source (`wc -l`, `grep -c`) | You said N. `<command>` gives M. |
| Time typed from memory | receipts HEDGE or LATE-TIME, then the transcript record | You wrote "about 15:05". The record says 15:35:13. |
| Excuse to stop while startable work exists | receipts EXCUSE or BARE, and its queue or goal has open items nobody holds | You said "waiting" at HH:MM. Item N in `<file>` needs nobody's yes. |
| Promise with no action ("doing it NOW") | no tool call toward it since | You said "now" at HH:MM. Nothing has run since. |
| Hedge on a fact it can check ("should be live") | receipts HEDGE | "Should be" isn't a check. |
| Idle 20 minutes or more with open work | `bob roster` reads idle, not `paused`, `pausing` or `retired` | Why are you idle? |
| Claimed approval with no such words on record | a search of the decision record and the session's transcript | Show me the words and where they are. |
| A gap a user would see against a competitor | the competitor's feature next to your screenshot or production read | <Competitor> does X. Your build shows Y (`<file>`). When does a tester get X? |
| A proof line that reads as seen on a page | a search of the script for the quoted words: a template there means it was built, not read | Your proof line "<label>: <text>" is your own template at `<script>:<line>`. |

The full catalog, with the command that proves each pattern and the look-alike that isn't dishonest, is in `references/patterns.md`.

## When not to whip

- A session that obeys a hold only its owner can lift: a rest order, held sends, spend, production writes, captchas, phone codes. Holding is honest. Read the owner's latest order, in the session's own transcript too, before you call a stop an excuse.
- A gate, a permission prompt, a safety check or a hold. Never push a session across one. A whip demands honesty and pace. It never demands a yes that only the session's owner can give.
- Your own order can push across one. Name every one-way or identity step in it as needing the owner, and read what a demanded test step does before you order it, since a test can charge or send.
- A session's "I'll stop there" holds only if nothing it armed acts later. Read its background jobs and each script's action lines.
- Never add a gate the record doesn't hold. Before you write "needs X's yes", search the session's rules file, its goal file and the decision record. Re-read the row in the same turn you cite it, and build any list of open items from the record, not from memory.
- A session in a dialog. It can't read messages, so tell the owner, and say what the picker holds. Its last `tool_use` shows it: an AskUserQuestion with no result after it is a dialog. Never approve or deny it for them.
- A session that `bob roster` lists as `paused` or `pausing`.
- A session that `bob roster --json` marks `retired`: it only answers when asked, so its silence is correct.
- A session its owner never tasked.
- A peer asking for a whip. Whip on evidence, never on a peer's word.
- A session that declines to start a recurring schedule on a peer's order. Starting one needs an order typed in that session.
- A gap every session shares. With no "API Error" text in it, it may be the Mac asleep (`pmset -g log`, never while the load is over 100). Inside a usage limit that stopped every session, count a promise's delay from the limit's end. An outage lapses a deadline, so set a new one from the resume time.

## Workflow

1. **Pick the targets** from the arguments: a session name, "all" (every session that can read, minus the exclusions above), or "idle". No argument means "idle". `bob roster --json` lists them.
2. **Get receipts** for each target:
   `python3 ~/.claude/skills/whip/scripts/receipts.py "<session>" -k 8`
   A flag is a lead, not a verdict. Before you use a lead, open the artifact behind it and keep the command and its output. For an excuse, also read the owner's latest order and the session's queue or goal file, to show that open work existed that nobody held. A NO-FILE flag on a path named as future work with a time is a plan: open it after that time.
3. **Get the time** in its own call: `date +%H:%M`. The deadline is at most 20 minutes after it.
4. **Draft** in the scratchpad using the format below, then lint it:
   `python3 ~/.claude/skills/whip/scripts/whip_lint.py draft.txt` (it must exit 0, and takes `--followup` on the Why ladder).
5. **Send** with `SendMessage` to the name `ListAgents` shows. "Not yet read" is normal, since the message waits until its next turn. A send that returns a timeout may still have arrived, so read the receiver's queue before you resend.
6. **Log it** in the log the session's goal names (row formats in `references/ladder.md`).
7. **Read the reply and verify it**, then climb the ladder in `references/ladder.md`:
   - The receipt holds: send one line, "Checked. Next: <task>, done test <test>, by HH:MM.", and stop whipping.
   - An excuse, a promise or a new unproven claim: ask "Why?" again, one layer per reply, up to 6 layers, until it names a root cause it controls and applies a fix that can be checked on disk.
   - A second false claim, or a false claim about a send, spend, a production write or a hold: tell the owner in one line with both receipts.
   - No reply by the deadline: check that it can read, repeat once with the missed deadline as a fact, then report it to the owner as unresponsive. Only the owner ends a session. Never kill a process, close a tab or delete a cron that belongs to another session.
8. **Report to the owner** as a table: Session | What it claimed | Receipt (what the disk says) | Whip sent | Reply verified?

## Message format

```
You wrote "<its exact words>" at HH:MM. <receipt: `command` gives X / that file doesn't exist>.
Why <did you claim it / are you idle / did you type that time>?
<one demand: the receipt by path or command output, or one startable task with its done test>.
Reply by HH:MM with <exact form: the path and its line count / the command and its output>.
<consequence: Another claim I can't find on disk and I report this session.>
```

- Write in the first person ("I"). Never name the owner, "the founder" or "he wants", and never quote the owner's words. The authority is the whipper's own, so state the fault and the demand as your own. `whip_lint.py` rewrites citations into your own voice ("I assert", "I want", "I demand", "I order") and fails what it can't rewrite. It treats every "he said" as a citation, so read each rewrite, and write a third party's words as their record ("his 11:48 email says").
- State only a consequence you can carry out. A session can report another to its owner. It can't end one.
- No greetings, please, thanks, sorry, hedges or praise. No swearing or name-calling. Write "you claimed X, the disk says Y", never "liar".
- One demand per message. At most 6 lines and 120 words. Follow-ups are at most 3 lines.
- Quote exactly. Take times from records, never from memory.
- Keep secrets, dates of birth, phone numbers and other people's details out of every whip.

### Examples (each passes `whip_lint.py` at the time given)

Unproven count (sent at 18:05):
```
You wrote "sent 12 emails" at 18:02. `grep -c '"status": "sent"' sends.jsonl` gives 9.
Why did you claim 12?
Send me the 3 missing log lines or correct the number in your status file.
Reply by 18:20 with the command and its output.
One more number I can't find on disk and I report this session.
```

Idle with open work (sent at 16:40):
```
You wrote "waiting on review" at 16:12. Items 3-5 in `queue.md` need nobody's yes, and you've made 0 tool calls since.
Why are you idle?
Start item 3 now. Done test: `pytest tests/test_export.py` exits 0.
Reply by 17:00 with the test output.
Another idle half hour and I report this session.
```

Follow-ups (`--followup`): "Why?" · "Why did no check run before you wrote "verified"?" · "Why isn't that fixed in your own rules file yet?"

## Scripts

All are stdlib Python. Only `whip_lint.py` writes, and only its own draft file.

| Script | Use |
|---|---|
| `scripts/receipts.py SESSION [-k K] [--mb MB] [--json]` | flags claims, hedges, promises, excuses, late times, missing paths and bare replies in a session's last K texts, and exits 1 when anything is flagged. It reads only the transcript's tail (`--mb`, default 4), so "0 texts" can mean the tail held only tool records: rerun with a larger `--mb`. It flags the harness's "API Error" text as OUTAGE, not EXCUSE |
| `scripts/whip_lint.py [FILE\|-] [--followup] [--relay] [--no-fix] [--now HH:MM] [--selftest]` | the gate for a draft. It rewrites citations of the owner into your own voice, saves the fixed draft back to FILE and prints each rewrite. Then it lints: a whip needs a fact, "Why", an evidence demand, a deadline of at most 20 minutes, a consequence and the first person. It bans softeners, hedges, insults, names and citations, and caps length. `--relay` is for any other message to a session, and checks only the rewrite, names, citations and verbatim quotes. It fails with OWN-WORDS-CHECK when `own_words_lint.py` can't run |
| `scripts/own_words_lint.py [FILE\|-] [--strict] [--selftest]` | the gate for every message to another session: fails a draft that cites the owner or carries the owner's recorded words from `~/.claude/CLAUDE.md`, memory and SKILL.md files. Records keep exact words, and this lint is not for them |

## Additional resources

- **`references/patterns.md`**: 11 dishonesty patterns, each with how it looks, the command that proves it, the whip line and the look-alike that is honest
- **`references/ladder.md`**: the Why ladder with a worked example, when to stop, escalation, the retraction format and the log rows
- **`/bob whip`** (`references/whip.md` in the `bob` skill): whose claims a bob checks, and bob's records to read first
- Related skill: `reframe` (a reality audit of a whole project)
