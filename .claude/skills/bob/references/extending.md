# Extending cmux and bob

## Why bob is its own command

cmux 0.65.1 has no CLI extension point: an unknown verb prints "Unknown command", and there is no `cmux-<name>` lookup on PATH the way git has. The `actions`, `commands` and `packs` keys in cmux.json only add entries to the Command Palette and buttons; they cannot add CLI verbs. So `cmux bob ...` is not possible without a shell function that wraps `cmux`, and that would hide cmux's own errors. bob stays a separate CLI that calls `cmux` and `claude`.

## Adding a bob command

1. Add a `cmd_<verb>(a)` function in `bin/bob` that uses the helpers (`cmux`, `cmux_json`, `workspaces`, `groups`, `agents`, `agent_named`, `workspace_titled`, `stop`, `ram_gate`, `record`).
2. Register it in `main()` with its own subparser.
3. Keep the rules: `--focus false` on any new tab, the RAM gate before any boot, never stop a pid that is not claude or is the caller, and record lifecycle events in the registry.
4. Test on a throwaway session (spawn, roster, retire) and update `SKILL.md`'s command table.
5. Add the verb's row to `docs/dedupe.md` (its `claude` twin, the verdict, what bob adds), hidden `_verb` hooks included: `tests/run.sh` checks every `add_parser` name against that file and fails "every bob command has a dedupe row (<verb>)" otherwise (`_decide`, 21 Oct 2026).

## Palette entries

To give the owner a one-click entry, a cmux.json `commands` item can run a shell line such as `bob roster` in a new split. Back up cmux.json first (`references/config.md`).

## Cross-machine messaging (researched 19 Oct 2026, not built)

cmux's socket is local and `agent message` reaches only tabs on the same Mac. The options weighed for sessions on two Macs were a shared git repo as a mailbox, a hosted queue, SSH plus `cmux` on the far side, and a small peer daemon ("orgd") on each Mac that forwards `agent message` calls over the LAN with no server. The peer daemon was the preferred design; it waits for a go-ahead.
