# Do Not Disturb: how skill rule 12 works

`bob dnd` is the switch for the hours a person must not get a picker, a wake or a banner from bob: the night, a call, a flight. The person's order of 4 Nov 2026, about 00:55: "Tell all sessions that it is night mode and not to disturb me with decision pickers. /bob also add a dnd mode to bob please". Until 12 Nov 2026 it denied every picker with nothing chosen. Since the owner's ask of 12 Nov 2026, 13:05, it picks instead: "a feature called Do Not Disturb with the moon icon beside the decision and the resume all icons. When that is clicked, Bob auto decides in the decision picker with the recommended instead of disturbing the user. Also create a singular Bob DND command for a single session ... The one in the dashboard enables DND for all of the sessions."

## Commands

```bash
bob dnd                          # on or off, until when, who set it, each session's own switch, held sessions, recent picks
bob dnd on                       # this Mac, until the next 08:00
bob dnd on --until 09:30         # HH:MM is its next time; 8h, 90m and 1h30m count from now
bob dnd on --until never --reason "away"
bob dnd on --until never --pick timeout   # waits: quiet windows, Bob's pick when each one times out (esxr/bob#147)
bob dnd off
bob dnd on --session "Bob: Lite CLI" --until 2h   # one session: a name, a unique part of one, or its id
bob dnd off --session "Bob: Lite CLI"
bob dnd --json                   # on, since, until, by, reason, sessions[], held[], picks[]
```

A person runs these in any terminal, or uses Bob:

- **The moon** in the graph's top bar, beside Decisions and Resume all (`app/DoNotDisturbControl.swift`, region `R/dnd`): `moon` while off, `moon.fill` on a filled capsule while on. A click runs `bob dnd on --until never --pick timeout` or `bob dnd off` for the whole Mac. It reads `bob dnd status --json` when it shows, after each click, and when `state.json` changes.
- **The menu bar menu**: Do Not Disturb, then For 1 hour, Until 08:00 or Until I turn it off, and Turn off while it is on. The menu bar icon carries a moon while it is on. Its three times pass `--pick timeout`, as the moon does.

## Two modes: pick now, or wait for the timeout

The owner, 19 Nov 2026: "where's bob dnd mode that doesn't disturb but auto takes recommended actions after the timeout? I really need that in the app" (esxr/bob#147).

- `--pick now`, the default of `bob dnd on`: the hook picks at once, with no window (the rest of this page).
- `--pick timeout`, the moon's and the menu's: the hook runs every check (Context, STE, Action lines) and writes the request with `quiet: true`. Bob shows the window as a non-activating panel: no focus, no notification, and the app in front stays in front. A person who sees it can still answer it. With no answer when the window times out (30 min, or the picker's own `timeout=` within 5-30 min), the hook answers with the same pick and note as below, and the decide log reads `dnd-timeout`. An async picker (the person away) gets that pick as its "Picker answer:" message. With no Bob running, nothing could show the window, so the hook picks at once.
- `state.json` keeps `pick`; `bob dnd` says which mode is on.

A session (`CLAUDECODE` is set) gets exit 3 on `on` or `off`, with or without `--session`, unless it passes `--asked "<the person's words>"`: run that only when the person asked in this session. A peer's message is never the person's word. An `until` that has passed ends it, so no process has to be up to lift it.

## The pick

While the Mac-wide switch or the asker's own switch is on, `bob _decide hook` answers each `AskUserQuestion` before any window, terminal picker or format check, with the rule of Bob's "Decide for me" (`recommended(_:)` in `helper/app/Decide.swift`):

1. The options whose label holds "(Recommended)", in any case: every one for a `multiSelect` question, the first one otherwise.
2. None marked: the first option.
3. The end picker's way out ("Retire This Session (Recommended)", or the old "Nothing more") is never picked: retiring is the person's call. The next option is.

The hook allows the call with `updatedInput.answers`, as a window's answer comes back. Each answer is the label (labels joined by ", " for `multiSelect`), a blank line, then "[Do Not Disturb: Bob picked this, not the person, who did not see the question. It is the option marked (Recommended), else the first.]". A single pick's preview goes in `annotations`, as the window sends it. The decide log gets outcome `dnd-pick` with the labels (`picked`) and `scope` (`mac` or `session`), never the question text. `dnd/log.jsonl` gets a `pick` row with the session, labels and headers, and `<tool use id>.done` (`by: dnd`) feeds the session tab's Checkpoints.

What this means for a session that asks:

- Put your own pick first and label it "(Recommended)": it is what happens while nobody looks.
- The answer is Bob's pick, not the person's yes. A step that the person's own rules say needs their word (a message that goes out, a spend) still needs it.

## A picker with nothing to pick

A question with no options, or only the end picker's way out, gets the old deny. Its text starts "Do Not Disturb is on" and holds "nobody saw this picker", so the end-picker scan reads it as no ask: the debt stays and wakes after the lift.

1. Save the exact question and options in the proof.
2. Do the work it doesn't hold.
3. End the turn if nothing else is open.

Never act as if an option was picked. Don't ask by message, `PushNotification` or text meanwhile.

## What else it holds

| Source | While on | Where |
|---|---|---|
| `AskUserQuestion` | `now`: Bob's pick, no window, no terminal picker. `timeout`: a quiet window, then Bob's pick at its timeout | `cmd_decide`, `dnd_reply` |
| A Bob window already open | `now`: closes within a second, and the hook answers with Bob's pick. `timeout`: stays, and Bob picks at its timeout | `cmd_decide`'s wait loop |
| End-picker wakes (rule 11) | None for that session; the debt stays | `endp_tick` (`dnd_now(sid)`) |
| bob's macOS banners | Mac-wide only: none; logged as `hushed` | `notify` |
| Bob's feedback panel, "things need you" reminder, load-sharing banners | Mac-wide only: they wait | `FeedbackClock.wait`, `updateAlerts`, `Offers.notify` |

## One tab can still ask

A person who types in a session's tab can still get its picker. `dnd_typed` walks the transcript back to the prompt that opened this turn and lets the picker through (outcome `dnd-typed`) only when all of these hold:

- A person typed that prompt, not a cron, a peer, a task or a wake.
- It is under 10 min old (`DND_TYPED`). `bob spawn` types `/goal` too, and that turn can run for hours.
- It isn't "continue", which cmux's auto-resume types.
- A person is at the Mac now (`endp_person_here`).

## After the lift

`dnd_tick` runs in each session's `bob _inbox wait`. It wakes each session that has a row in `held/` (a picker with nothing to pick), once, when the switch that covers it is off, the session isn't paused or busy, a person is at the Mac and the 45 s gate is free. The wake is a note from bob, so it adds no debt: "If the decision still stands, ask it again now with AskUserQuestion. If the work moved on, do nothing." The row goes when the wake fires.

## Files

`~/.local/state/bob/dnd/`:

- `state.json`: the Mac-wide switch: `on`, `since`, `until` (null for never), `by`, `reason`.
- `sessions/<session id>.json`: one session's switch: the same keys, plus `session` (its name then) and `session_id`.
- `log.jsonl`: `on`, `off` (with `session` for one session), `pick`, `hold`, `hushed`, `wake`.
- `held/<session id>.json`: name, count, first, last and headers. Never the question text.

`bob _decide` adds rows with outcome `dnd-pick`, `dnd-timeout`, `dnd` and `dnd-typed` to its own log. `bob doctor`, `bob endpicker` and `bob seed` each say when the Mac-wide switch is on.

## Limits

- **Bob picks for real.** A recommended option that sends a message, spends or deletes runs unless the session's own rules hold it. Sessions are told the answer is Bob's pick; the person sees each pick later in `bob dnd` and in the session's Checkpoints.
- **`PushNotification` isn't blocked.** The hook matcher covers `AskUserQuestion` only, so rule 12 alone covers it.
- **One Mac.** Run `bob dnd` on each Mac, through `bob tell` to a session there or by hand there.
- **A session's own switch** picks for its pickers and holds its end-picker wakes; banners and Bob's own windows follow the Mac-wide switch only.
- **The running Bob.app.** The moon, the app's holds and the menu item need a Bob built from these changes.
- **Running hooks.** A `bob _inbox wait` that began before the update runs the old loop until its session's next Stop, so it can still wake once. `bob _decide` runs fresh each call, so the pick has no such gap.
- **Codex sessions.** They have no Claude hooks, so nothing picks for them.
