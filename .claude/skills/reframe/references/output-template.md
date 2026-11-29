# Output template — the reframe document

The deliverable is one document with three sections mirroring the three questions, plus a bottom line and self-caveats. Produce it as a scratchpad file, run the STE pass on it, then include the full final text inline in the reply (the user reads the message, not the file).

## Skeleton

```markdown
# <Project> reality audit and new goal plan

## Question 1: how much of the proof is real?

Method: <one line — counted live, not from reports>.

**Evidence census: <N> proof files, in <k> classes.**
| Class | Count | Share | What it shows |   <- one row per evidence class

**Census of automated tests: <N> in total. <How many> touch production.**
- <suite>: <count>, what it runs against, what is doubled/faked
- 0 of the <N> touch <deployed server / real device / real third party>   <- if true

**What is real, with numbers.** <every class-1 outcome, individually counted>

**What is not real:** <the zeros list, explicit>

**Verdict.** <honest-but-local vs inflated; credit real rigor (negative controls,
hardened doubles); name each claim that sounds larger than its evidence class;
end with the class-share split: "X% touches the real world.">

## Question 2: how far have we drifted from the true goal?

The true goal is: <goal>. Distance measured on two axes.

**Axis 1: rollout capabilities. Needs <N>. Has <M> of <N>.**
| Capability | Status | What stops it |   <- stopper: outside wait / user input / nobody-tried
<X> of <N> wait on outside parties. <Y> of <N> are possible now, and nobody tried them.

**Axis 2: where the effort went.**
- <proxy 1: commit shares with window and denominators>
- <proxy 2: yield curve of recurring meta-work, run by run>
- <proxy 3: line/artifact volumes>
- Human use of the product: <minutes>, by <people>, on <devices>.

**Drift number.** <backward share> re-proved the proven; <untried share> went to
self-unblockable items. <credit early meta-work's kills; name the rabbit hole.>

## Question 3: the new goal matrix

| Priority | Goal | Done when | Owner | When |
<rows ordered per SKILL.md Step 4; every row gets a measurable done-when,
an owner, and a time horizon>

**The requirements, reframed as <k> rules.**
<the reframed rules per SKILL.md Step 4: human-use gate, evidence hierarchy,
yield-capped meta-work — adapted to this project>

**Bottom line.** <2–4 sentences: what is strong, what the proof actually is,
the single next physical action.>
```

## The STE pass

1. Load the `ste` skill (or read `~/.claude/skills/ste/SKILL.md` directly if not listed).
2. Write the draft to the scratchpad; lint with the ste skill's linter (`~/.claude/skills/ste/scripts/ste_lint.py`); record the before count.
3. Fix real findings: split long sentences, activate passives, remove gerunds and dashes, swap not-approved words, blank lines between list items so the linter sees short paragraphs.
4. Accept and declare residuals only in these classes:
   - Table rows (the linter concatenates them into fake long sentences) — tables stay; they are the matrices.
   - Technical nouns the official STE dictionary approves but the bundled list flags (e.g., "test" as a noun, "test double").
   - Product and vendor names ("Google billing", "TestFlight", "In-App Purchase").
5. Report the before → after finding delta and the residual list in the reply.

## The self-caveats block

End every reframe with caveats that meet the audit's own standard:

- Name each proxy and what it does not measure ("commit counts approximate activity, not hours").
- State the precision of ~ counts ("classified by directory and file type, exact to within a few files").
- Note anything in flux at delivery time (a gate run still executing, an uncommitted tree) so the numbers carry their timestamp.

## Tone contract

Objective, not cynical. Strong local evidence is called strong local evidence; craftsmanship is credited in the same breath as the drift is named. The reframe changes direction, not the assessment of the work's quality. Numbers first, adjectives only where a number backs them.
