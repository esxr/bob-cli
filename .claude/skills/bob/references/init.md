# Mode: init (`/bob init`, the first setup of bob on a Mac)

`/bob init` sets bob up for the person at this Mac in one pass: tabs grouped by folder, one picker on what they want
from bob, hooks and the /bob skill, Bob.app, and the Macs nearby. It ends on https://getbob.sh. It is for a person's
own session; a session bob spawned never runs it unasked. Answers go in `~/.local/state/bob/init.json`; while that file
is missing, `bob seed` asks a person's session to offer `/bob init`, and Bob.app's first start runs it (below).

## The flow, in order

1. **Setup**: `bob init setup`. It turns on the hooks when one is missing (`bob seed --install`: the SessionStart
   seed, the door inbox and the AskUserQuestion `_decide hook`), installs the /bob skill from Bob.app's copy when
   there is none, and reads the parts from Bob.app's `bob-host.sh status` (door, beacon, menu, awake, cli, hooks,
   skill). That read raises no macOS prompt. A Bob.app that isn't running starts with `open -g -a` (never in front).
   With no Bob.app (a CLI-only install), it prints the link https://getbob.sh, and the picker asks about it.
   `--no-show` reads only.
2. **Picker**: `bob init picker --json` prints up to 4 questions and saves what it showed in
   `init-pending.json`. Ask them in **one** `AskUserQuestion`, as printed: no rewording (the questions passed the
   STE check that `bob _decide hook` runs; `bob init picker --lint` shows the findings, 0 expected).
   - "bob for you" (multiSelect): Share compute, Decide for me, Long sessions, Team context. Each option's
     example is a real run (sources: `proofs/app/init/G2-picker.txt`).
   - "Groups", only when the plan changes something: its preview is the exact plan (`bob init groups`).
   - "Bob.app", only when there is no Bob.app.
   - "Macs nearby", only when `bob nearby` finds Macs with no bob door: up to 3, plus "None".
   Open it only when the person is at the Mac (HIDIdleTime < 120 s, or a typed prompt that isn't cmux's "continue").
3. **Answer**: `bob init answer '<the answers JSON>'` (or `-` for stdin), the `answers` object of the picker's
   result. It acts on the questions it showed and nothing else: the groups only on "Group them (Recommended)", an
   invite (`bob invite`: a 6-digit code, 30 min, and its getbob.sh/hi link) only for each Mac picked, and only when
   this Mac's door is open. It writes `init.json`, records `init_done` and prints a last line that ends on
   https://getbob.sh. Give the person each line it prints: the codes and links are theirs to send.
4. A picker that times out or is closed picked nothing: run no `answer`, say so, and offer `/bob init` again later.

## Groups (`bob init groups [--json] [--apply]`)

- One group per folder: a tab's folder is the git top level of its cwd, else the cwd. A group named "<emoji> <Name>":
  the emoji and SF Symbol come from words in the folder or the group's old name (`INIT_ICONS`), else a spare one.
  A name that has an emoji already keeps it. Colours are all different. Every group the plan doesn't take keeps its
  colour, so no planned group may use it: bob's own, and a group left with only cmux's generated anchor tab (its one
  tab moved out, or it never had one). A planned group keeps its own colour when no group before it has that colour.
  On 24 Oct 2026 the first live run gave Beta #E5C07B, the colour of "Delta App", whose one tab it took.
  Only Associates and Shared were reserved then, so the plan's preview showed no clash. tests/run.sh "init" now has an
  anchor-only group in the first colour bob would pick.
- "Associates" and "Shared" are kept as they are (`INIT_KEEP`): governors and shared pairs stay where bob put them.
- A group that already holds most of a folder's tabs is renamed and gets the rest; else `workspace-group create
  --from`. No tab restarts or closes. cmux's create selects the new group's first tab, so bob selects the tab that
  was in front before, once, at the end (the only select call).
- Without `--apply` it changes nothing. On the person's own Mac, apply only after a yes to the picker's preview of the
  exact plan.

## Bob.app's "init" step

`bob-host.sh status` prints `init=on` (init.json), `started` (`init-start.json`: a start made its session) or `off`.
Bob.app's setup appends the step `init` last, after cli, when Claude Code is here and init is `off`, so it runs once:
`bob init start` writes `init-start.json` first, then spawns "Bob: Init" in group "bob" with a plain-words prompt
(`INIT_PROMPT`; a `--bg` session drops a first prompt that starts with "/"). It runs in a cmux tab when the caller
reaches cmux, else `claude --bg` in a folder Claude trusts (`agent_cwd`); its pickers then show in Bob's decision
windows. `bob init start --dry-run` prints the route. `Bob --setup-steps` lists the step (tests/run.sh "skill install").

## Proofs and tests

- tests/run.sh "init": a fake cmux (6 tabs, 3 folders → 3 groups, 3 colours, 0 focus calls but the one restore), a
  scratch HOME (hooks off → on; no Bob.app → the link; a stub Bob.app → `open -g`), the invite section's `dns-sd`
  stub (2 Macs + None; 0 invites before the answer, 1 after a yes), seed both ways, and `init=` in all 3 states.
- `proofs/app/init/`: GOAL-bob-init.md's proofs (this Mac's plan, the picker and its sources).
