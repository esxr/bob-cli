---
description: Spawn, list, message, restart or retire Claude Code sessions as cmux tabs with the bob CLI; also other Macs as hosts, the shared wiki, cmux settings, group icons, shortcuts and moving sessions into cmux
argument-hint: "[init | spawn <group> <name> --goal GOAL.md | roster | tell <name> <text> | restart <name> | retire <name> | hosts | doctor | knowledge <sync|search|get|put|note|inbox|lint> | <question about cmux>]"
allowed-tools: ["Skill", "Read", "Bash", "Write", "Edit"]
---

## Context from `bob help` (this Mac, now)

!`bob help 2>&1 || echo "bob is not on PATH: run install.sh in the bob repo"`

## Request

Load the `bob` skill and follow it for this request:

$ARGUMENTS

**A big task starts with a goal** (owner, 19 Nov 2026, esxr/bob#156: "if a big task is given THE FIRST MOST IMPORTANT THING "/bob" COMMAND MUST DO IS "/create-goal""). When the request changes files, ships something, or takes more than about 10 minutes, the first step is `/create-goal` for it (`verify_goal.py` PASS), then `set_goal.py` to make it this session's `/goal`, then the work. The only exceptions are one-off or short-lived queries: a question, `roster`, `doctor`, `tell`, `knowledge search`, a status read.

With no request above, summarise the context in five lines (who this session is, what runs, what needs attention) and run `bob doctor`.

For `knowledge`, follow the skill's knowledge mode (`references/knowledge.md`): it is the llm-wiki skill applied to the central wiki in `~/.cache/bob/wiki/`, written only through `bob knowledge`.

For `init`, follow the skill's init mode (`references/init.md`): `bob init setup`, `bob init picker --json` as one `AskUserQuestion`, `bob init answer`, and end on https://getbob.sh.

For `add me` or `adopt me`: bob does not hold this session unless the seed says so. Ask the person with one picker (Add to the folder's group, another group, or not now; `Context:` and `Action:` lines as the skill's rule 8 says), and on a yes run `bob adopt --self [--group G]`. Never run it without the yes.

For `spawn`, the goal comes first: write it with `/create-goal` until `verify_goal.py` prints PASS, then pass it with `--goal`.

If the Skill tool does not list `bob`, read `~/.claude/skills/bob/SKILL.md` (or `.claude/skills/bob/SKILL.md` in the bob repo) and follow it directly.
