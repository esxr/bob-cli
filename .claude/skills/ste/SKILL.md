---
name: ste
description: This skill should be used when the user asks to "convert to Simplified Technical English", "rewrite in STE", "apply ASD-STE100", "simplify this document to STE", "make this STE-compliant", "check STE compliance", or runs the /ste command. It converts any document or passage into ASD-STE100 Simplified Technical English (short active sentences, approved words, simple tenses) while preserving code, math, quotations, URLs, and Technical Names.
---

# STE — convert a document to ASD-STE100 Simplified Technical English

ASD-STE100 Simplified Technical English (STE) is a controlled language from the AeroSpace and Defence industries. It makes technical text easy to read and easy to translate. It has two parts: a set of **writing rules** (short active sentences, simple tenses, one idea per sentence) and a **controlled dictionary** (one word = one meaning = one part of speech).

Use this skill to rewrite a document into STE and to prove the rewrite reduced the rule violations. The skill pairs a deterministic linter (objective checks) with the STE reference rules (the judgement calls).

> **Licensing note.** The official STE Dictionary is copyright ASD and is not reproduced here. The bundled word list (`scripts/data/ste_words.json`) is an **approximation** built from published STE examples and plain-language equivalents. Treat its swaps as strong defaults, not the licensed corpus.

## When to use this skill

The target can be a file path, a pasted passage, or the current selection. The default action is **rewrite the text into STE and show a before/after diff**.

## The conversion workflow

Follow these six steps in order. Do not skip the two lint passes — they turn a subjective rewrite into a measurable one.

### 1. Resolve the input

Determine what to convert:
- A **file path** → read the file and convert it in place (rewrite + diff).
- **Pasted text** or a **selection** → convert it and return the STE version inline.
- **Nothing given** → ask for the file or the text.

### 2. Lint first (the deterministic pass)

Run the bundled linter to get an objective list of violations with line numbers:

```
python3 ~/.claude/skills/ste/scripts/ste_lint.py <file>
```

Pipe text through stdin with `-` (`printf '%s' "$text" | python3 ~/.claude/skills/ste/scripts/ste_lint.py -`). Add `--json` when machine-parsing the findings helps. The linter checks sentence length (>20 words warn / >25 error), paragraph length, em/en dashes, passive voice, `-ing` gerunds, contractions, not-approved words, and coordinated instructions. It already **skips code, math, and URLs**, so its findings are all real prose to fix. Record the finding count — this is the "before" number.

### 3. Load the rules you need

Read the references on demand (do not inline them — they are large):
- `references/writing-rules.md` — the writing rules, grouped by the 9 STE sections with rule numbers, each with a compliant and a non-compliant example.
- `references/vocabulary.md` — the dictionary system, how to recognize **Technical Names / Technical Verbs** to keep, and a categorized not-approved → approved cheat-sheet.
- `references/preservation.md` — the do-not-touch list. Read this every time.
- `references/examples.md` — 10 worked before→after conversions to pattern-match against.

### 4. Rewrite into STE

Rewrite the prose to satisfy the rules. Apply, in roughly this priority:
- **Approved words** — replace not-approved words with the linter's / cheat-sheet's approved alternative (for example `utilize`→`use`, `prior to`→`before`, `commence`→`start`). Keep one word for one concept across the whole document.
- **Short sentences** — one idea per sentence. Keep procedural sentences to 20 words or fewer, descriptive sentences to 25 or fewer. Split run-ons; do not drop words to cheat the count.
- **Active voice** — put the actor first. Convert "The valve was closed by the operator" to "The operator closed the valve."
- **Simple tenses** — use simple present, past, or future. Remove perfect and progressive tenses.
- **No `-ing` verbs, no contractions, no em/en dashes** — replace `-ing` verb forms with a plain verb, expand contractions, and replace dashes with a period or a comma.
- **Procedures** — start each instruction with the command verb. Write one instruction per sentence. Use a vertical list for a sequence of steps or a set of conditions.
- **Short paragraphs** — one topic per paragraph, 6 sentences or fewer.

**Preserve everything in `references/preservation.md` verbatim** — code, math (including the U+2212 minus), Technical Names, quotations, URLs, numbers, and units. When a word is a real part, product, or standard name, keep it even if it looks "not approved."

### 5. Verify — re-lint

Run the linter again on the rewrite. Confirm the finding count dropped toward zero. Fix the remaining fixable findings. A few residual findings are expected and acceptable:
- a preserved **Technical Name** or product name,
- a **passive-voice or gerund false positive** on a valid adjective (for example "operating pressure"),
- a quotation that must stay long and verbatim.

Do not mangle preserved or correct text only to silence the linter. If a finding is intentional, note why.

Two splitter limits cause false length findings (seen 2026-10-08):
- A period right after a digit never ends a sentence (`(?<!\d)` in `_TERMINAL_PUNCT_RE`), so "a floor of 0.5. It found ..." or "bge-small-en-v1.5. Is that ..." counts as one long sentence. Move the number away from the sentence end ("The floor was 0.5 for this run.").
- A list with no blank lines between its items is one paragraph, so 7 short items give a paragraph-length warning. Put a blank line between items, or end each item with a period when the items join into one long sentence.

### 6. Present the result (rewrite + diff)

- For a **file**: apply the edit, then show the before/after diff and the before→after finding counts.
- For **pasted text**: output the STE version, then a short bullet list of the notable changes and the finding-count delta.

State any residual findings that were left on purpose (and why).

## HTML artifacts — also apply these formatting guidelines

If the input is an **HTML artifact** (a self-contained `.html` document, report, or memo), the STE text conversion is only half the job. A "shiny" web page fights the reader; a minimal, professional document lets the substance lead. After the text is STE, also flatten the presentation. Change only the look — never the content, the structure, or the STE text.

Apply these, in the same spirit as STE (one idea per sentence → one job per style):

- **One restrained accent.** Pick a single accent color. Use it only for small cues: kickers, links, one emphasis rule, one chart series. Everything else is ink, gray, and hairlines. Drop any second accent (for example a warning amber) and every color-coded fill.
- **Flatten the components.** Keep the structure (cards, tables, grids, chips), but remove bright fills, tints, and color-coded blocks. Separate with hairline borders and whitespace, not color. A "danger" or "success" block becomes a neutral box with a plain text label.
- **Remove emoji and decorative glyphs.** Strip every emoji, icon, badge dot, and star (for example 🎯 🚪 ⌘ ★). Replace a glyph that carried meaning with a plain text label (for example "Gate", "Milestone", "Save as PDF").
- **No gradients, no heavy shadows.** Replace a gradient with a flat surface, and a drop shadow with a 1px hairline. Depth comes from spacing and rules, not effects.
- **Strong, quiet typography.** Let type carry the hierarchy: a serif or heavy heading, a calm body, a mono for labels and numbers. Generous whitespace. A narrow measure (about 70–90 characters).
- **Quiet tables.** Hairline rows, a muted header, numbers in mono. Mark a key row with weight or a thin rule, not a fill.
- **Keep it print-ready.** A neutral document prints to a clean PDF. Keep a print stylesheet that hides the chrome and avoids a page break inside a card.

Do it as a **presentation swap, not a rewrite**: replace the stylesheet and strip the glyphs, and leave every text node and every tag/class in place. Verify it the way you verify the text — confirm the `<style>` swap, that the tag/attribute skeleton and the content are unchanged, and that the STE finding count did not move.

## What never to change

Read `references/preservation.md` for the full list and detection heuristics. The headline items: fenced and inline **code**; **math** and the U+2212 minus sign; **Technical Names / Technical Verbs** (products, parts, standards, UI labels, identifiers); **quotations**; **URLs and file paths**; **numbers, units, and dates**. When in doubt, preserve.

## Additional Resources

### Reference files
- **`references/writing-rules.md`** — the STE writing rules (9 sections, rule numbers, examples). The authority for how to rewrite.
- **`references/vocabulary.md`** — dictionary principles, Technical Names/Verbs to keep, and the not-approved → approved cheat-sheet.
- **`references/preservation.md`** — the do-not-touch list. Consult on every conversion.
- **`references/examples.md`** — worked before→after conversions across procedural, descriptive, and business prose.

### Scripts
- **`scripts/ste_lint.py`** — the deterministic linter (Python 3, standard library only). Run it before and after the rewrite. `--json` for structured output; exit code 1 when any error-severity finding remains.
- **`scripts/data/ste_words.json`** — the approximated not-approved word list the linter reads. Extend it as new swaps are confirmed.
