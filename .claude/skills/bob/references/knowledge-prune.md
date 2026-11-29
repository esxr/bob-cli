# Prune the central wiki (`bob knowledge prune`)

The owner asked for this on 15 Nov 2026 (esxr/bob#26): "a LIFO approach pass on all the bob knowledge, and gives a decision picker every 2-3 days (or at appropriate times; maybe when new knoeldge is being made) on pruning out some knowledge components, keeping the size of the skills manageable and the skills upto date."

## When

- `bob knowledge prune --due` exits 0 when a picker is owed: 2 days since the last pass (`BOB_PRUNE_EVERY`, seconds) and at least 1 candidate. Run it in each 3-hour `/bob knowledge unsupervised` tick.
- `bob knowledge put` prints one stderr line when a pass is owed. New knowledge is the time to drop old knowledge, so act on that line in the same turn.
- Do Not Disturb holds the picker, as it holds every picker.

## The pass

1. `bob knowledge prune -n 4 --json`. Pages come newest first (LIFO). A page is a candidate for 1 or more reasons:
   - orphan: no page links to it;
   - same words: 60% or more of its uncommon words are also in a named page;
   - big: over 8,000 bytes;
   - stale: `updated` more than 30 days ago.
   Overview and project pages never show (`bob knowledge sync` keeps them).
2. Read each candidate (`bob knowledge get SLUG`), and for a same-words page read the named page too. Check that each reason holds. A same-words page whose facts are not in the other page gets merged first (put with `--base`), then pruned.
3. Open one `AskUserQuestion` picker, 1 question per page (at most 4). Options: "Prune" (moves it out), "Keep" (skips it until it changes), "Merge into [[other]]" when it has the same words. Each option ends with `Action: none`. The question's Context line gives the page's summary and its reasons.
4. Act on the answers in the same turn:
   - `bob knowledge prune --apply SLUG... -m "picker <time>"` moves pages to `raw/pruned/` and commits. A source page's raw note moves with it, so it doesn't show as not ingested.
   - `bob knowledge prune --keep SLUG...` marks pages read.
   Either one starts the 2-day clock again.
5. Skills: when a pruned page was the source of a line in a skill (search the skill folders for the slug), cut or update that line through `/plugin-dev:skill-development` in the same piece of work.

## Undo

A pruned page stays in git. To put it back: `git -C "$(bob knowledge path)" mv raw/pruned/SLUG.md wiki/<folder>/SLUG.md`, then commit it.
