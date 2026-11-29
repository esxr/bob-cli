# bob

bob runs full Claude Code sessions side by side on your Mac (or a Linux server) and lets them work as a team: it starts,
lists, messages, restarts and retires them, gives each one a goal, and lets them share one wiki.

- `bin/bob`: the whole CLI, one Python file with no dependencies beyond the standard library.
- `.claude/skills/bob` and `.claude/commands/bob.md`: the `/bob` skill and command for Claude Code.
- `.claude/skills/{ste,llm-wiki,reframe,whip}` and `goal/create-goal`: the skills bob builds on.
- `helper/bob-host.sh`, `helper/bob-gate.sh`, `helper/stub/`: setup, the door other Macs call, and the wait hook's stub.
- `docs/reference.md`: every command and how it works.

## Install

From a clone: `./install.sh --no-helper`, then `bob help`.

Without a clone: `curl -fsSL https://getbob.sh/lite | sh`, then `bob lite`.

Bob, the Mac app (the graph, the decision window and the menu bar), is a separate product and is not in this repo.

## Contributing

Pull requests are welcome. Run `python3 -m py_compile bin/bob` before you send one, and say what you tested.

## Licence

FSL-1.1-ALv2 (`LICENSE`): you can read, change and use bob for any purpose except a competing commercial product.
Each version becomes Apache-2.0 two years after its release.
