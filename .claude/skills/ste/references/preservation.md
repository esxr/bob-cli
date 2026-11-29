# STE Preservation — what to never change

STE applies to **your own prose**. It does not apply to code, math, quoted source text, or the real names of things. Rewrite the connective language around these items, but keep the items themselves byte-for-byte.

> **Rule of thumb: when in doubt, preserve.** A wrong "simplification" of a part number, a formula, or a quotation is a defect. A slightly wordy sentence is not.

## Code
- **Fenced blocks** (```` ``` ```` and `~~~`) — keep every character, including comments and long lines. Do not reword comments, do not shorten lines, do not expand contractions inside code.
- **Inline code** (`` `like_this` ``) — keep verbatim.
- Detection: the linter already masks these regions; treat any span inside backticks or a fence as off-limits.

## Math
- Keep all math verbatim: `$…$`, `$$…$$`, `\(…\)`, `\[…\]`, and any inline formula.
- **The U+2212 minus sign `−` is sacred.** Never alter it and never convert it to a hyphen-minus `-`. It is mathematics, not punctuation. This is a hard project rule.
- Detection: any token containing `−` (U+2212) is math — leave the whole token and its expression alone.

## Technical Names and Technical Verbs
These are the words most often destroyed by a careless rewrite. Keep them exactly, even when a word looks "not approved."
- **Technical Names** — products, models, parts, assemblies, materials, tools, standards, and UI labels. Examples: `OpenSlate ThermaGuard 9000`, `Boeing 747`, `ASD-STE100`, `Torx`, `landing gear`, `circuit breaker`, the `Save` button.
- **Technical Verbs** — field-specific actions with no plain-word equivalent. Examples: `anodize`, `crimp`, `solder`, `reboot`, `calibrate`, `bleed` (the brakes).
- See `vocabulary.md` §2 for how to recognize them. Only swap **general-language** words (`utilize`, `however`, `sufficient`); never swap a real named thing.

## URLs, paths, and identifiers
- Keep URLs, file paths, environment variables, config keys, function and variable names, and command names exactly (`https://www.asd-ste100.org/`, `/etc/hosts`, `PSI_LOW`, `MATHPIX_API_KEY`, `git push`).

## Quotations and citations
- Do not reword text inside quotation marks or block quotes. STE governs what you write, not what you are quoting.
- Keep citation strings, reference numbers, and figure/table labels as written.

## Numbers, units, measurements, and dates
- Keep the **values** and **units** exactly: `5 − 2 bar`, `90 °C`, `NAS1149 washer`, `2026-08-20`.
- The wording *around* a number may change; the number, unit, and symbol may not.

## After a rewrite
Some of these preserved items will still show up as linter findings (a Technical Name that resembles a not-approved word, a valid `-ing` adjective, a long verbatim quote). That is expected. Leave them, and note that they were preserved on purpose.
