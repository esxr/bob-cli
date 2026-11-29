# ASD-STE100 Writing Rules — Working Reference

Use this file to rewrite any document into **Simplified Technical English (STE)**. It is written for another Claude instance to apply while editing. Apply the rules in the order a reader meets them: fix **words** first, then **noun clusters**, **verbs**, **sentences**, then **procedural / descriptive / safety** structure, then **punctuation**.

## What STE is (context you can rely on)

- **STE = ASD-STE100**, a controlled natural language and international standard for technical documentation. It is owned by **ASD** (AeroSpace and Defence Industries Association of Europe, Brussels) and maintained by the **STE Maintenance Group (STEMG)**. Source: <https://www.asd-ste100.org/> and <https://www.asd-ste100.org/about_STE.html>
- STE has **two parts**: **Part 1 — Writing rules** and **Part 2 — a controlled Dictionary**. The current edition is **Issue 9 (January 2025)**. Part 1 has **53 writing rules in 9 sections**; Part 2 lists **~900 approved words** plus **~1,200 not-approved words** with approved replacements. Source: <https://www.asd-ste100.org/about_STE.html>, <https://en.wikipedia.org/wiki/Simplified_Technical_English>
- The rule count was **reduced from 65 to 53 at Issue 7 (2017)** — older summaries that say "~65 rules" refer to pre-2017 editions. The 9-section structure and rule numbering below are stable across Issues 7, 8, and 9. Source: ASD-STE100 Issue 7 (2017), *Highlights* page HI-1.
- STE uses **American English** spelling and meanings (Merriam-Webster). Source: ASD-STE100 Issue 7, *General introduction*.

### Licensing / accuracy note
The specification text and Dictionary are **copyright ASD** and are **not reproduced verbatim** here. Rule **numbers** below are taken from the ASD-STE100 Issue 7 *Table of contents* and *Subject-to-rule index* (a reliable anchor for which rule covers which subject). Rule **wording** is **paraphrased**, not quoted. Where a specific sub-rule number is not verifiable, the rule is described by its section only. Do not invent rule numbers.

### The 9 sections (official titles, Issue 7 Table of contents)
1. **Words** · 2. **Noun clusters** · 3. **Verbs** · 4. **Sentences** · 5. **Procedural writing** · 6. **Descriptive writing** · 7. **Safety instructions** · 8. **Punctuation and word counts** · 9. **Writing practices**

---

## Section 1 — Words

### 1.1 Use only approved words (plus Technical Names / Technical Verbs)
Choose words from the STE approved Dictionary. The only words you may add are **Technical Names** and **Technical Verbs** (see vocabulary.md). If an ordinary word is not approved, replace it with its approved alternative.
**Why:** A small, controlled vocabulary removes synonyms and rare words that confuse non-native readers.
✅ `Start the pump.`
❌ `Commence operation of the pump.` (`commence`, `operation of` not approved)

### 1.2 Use an approved word as ONE part of speech only
Each approved word keeps the single part of speech given in the Dictionary. Do not turn an approved noun into a verb (or the reverse).
**Why:** "One word = one part of speech" removes ambiguity about what the word is doing in the sentence.
✅ `Apply oil to the bearing.` (`oil` = noun)
❌ `Oil the bearing.` (`oil` used as a verb — not approved)

### 1.3 Keep the ONE approved meaning of each word
Use a word only with the meaning the Dictionary approves. Do not use a second meaning, even a common one.
**Why:** Many English words carry several meanings; STE keeps exactly one so an instruction cannot be read two ways.
✅ `The part can fall from the shelf.` (`fall` = move down by gravity)
❌ `The pressure will fall.` (here `fall` means "decrease" — a second meaning, not approved; write `The pressure will decrease.`) Source: ASD-STE100 Issue 7, *General introduction*.

### 1.4 Prefer short, common, simple words
When several words mean the same thing, use the simplest, most frequent one.
**Why:** Simple, high-frequency words are recognized faster and translate more reliably.
✅ `Use the tool to remove the cover.`
❌ `Utilize the implement to facilitate removal of the cover.`

### 1.5–1.13 Technical Names and Technical Verbs are allowed
You may keep specialized nouns (Technical Names) and specialized action verbs (Technical Verbs) that name real parts, materials, tools, states, or processes — even if they are not in the general Dictionary. Do **not** invent replacements for real product, part, or standard names.
**Why:** Technical documentation must name real things precisely; forcing them into general words would be wrong.
✅ Keep: `propeller`, `overhead panel`, `aural warning system`, `grease`, and verbs like `ream`, `drill`, `solder`. Source: ASD-STE100 Issue 7, *Subject-to-rule index* (Technical names 1.1, 1.5–1.13; Technical verbs 1.1, 1.12, 1.13); examples per multiple STE explainers.

### 1.12 Technical Verbs for computer / manufacturing / operational actions
Manufacturing, computer, and operational actions may use approved technical verbs specific to the field.
**Why:** Words like `download`, `reboot`, `machine`, `anodize` have no plain-word equivalent and must be kept.
✅ `Download the software.` `Anodize the surface.`

### 1.14 Use American English spelling
Spell words as in Merriam-Webster.
✅ `color`, `center`, `canceled`, `anodize`
❌ `colour`, `centre`, `cancelled`, `anodise`

---

## Section 2 — Noun clusters

### 2.# Do not use a noun cluster of more than three words
A "noun cluster" is a string of nouns/modifiers used as one term. Keep it to **three words maximum**; break longer clusters with prepositions (`of`, `for`, `in`) or a relative clause.
**Why:** Long noun stacks hide which noun is the head and how the others modify it.
✅ `the control panel for the runway lights`
❌ `the runway lights control panel wiring diagram` (5-word cluster) Source: Subject-to-rule index (Noun clusters 2.#).

### 2.2 Hyphenate established compound modifiers
Join a compound modifier with a hyphen where the Dictionary/style does.
✅ `high-pressure valve`, `two-position switch`
❌ `high pressure valve` (ambiguous)

### 2.3 Keep articles and demonstratives — do not drop `a`, `an`, `the`, `this`, `these`
Do not delete articles to save space.
**Why:** Articles tell the reader whether a noun is general or specific; dropping them creates telegraphic, ambiguous text.
✅ `Remove the bolt from the bracket.`
❌ `Remove bolt from bracket.` Source: Subject-to-rule index (Articles 2.3).

---

## Section 3 — Verbs

### 3.2 / 3.3 Use only the approved verb forms
Permitted forms only: **infinitive** (`to install`), **imperative** (`Install…`), **simple present** (`the valve opens`), **simple past** (`the valve opened`), **simple future** (`the valve will open`), and the **past participle used as an adjective** (`the installed unit`). Do **not** use perfect tenses, progressive/continuous tenses, or compound auxiliary constructions.
**Why:** Simple tenses map cleanly to one time and one event; compound tenses add helper verbs that non-native readers parse slowly.
✅ `The lamp comes on when you push the switch.`
❌ `The lamp will have been coming on once the switch has been pushed.`

### 3.4 Use the passive voice only in descriptive text, and only when the doer is unknown or unimportant
Procedures must not use the passive.
✅ (descriptive) `The filter is installed in the return line.`
❌ (procedure) `The filter should be installed.` → write `Install the filter.`

### 3.5 Do not use the `-ing` form as a verb
The `-ing` form is allowed **only** inside a Technical Name or as a participial adjective — never as a verb tense.
**Why:** `-ing` verb forms (progressive) are a frequent source of confusion for non-native readers.
✅ noun/adjective: `the housing`, `the landing gear`
❌ verb: `The pump is starting.` → `The pump starts.`

### 3.6 Write in the active voice (especially all instructions)
Name the doer and put the action in the active voice.
**Why:** Active voice states who does what, which is essential in a procedure.
✅ `The technician removes the panel.` / `Remove the panel.`
❌ `The panel is removed by the technician.` Source: Subject-to-rule index (Active voice 3.6).

### 3.7 Use a verb for the action — do not hide it in a noun
Do not replace a verb with a noun phrase (nominalization).
**Why:** The verb form is shorter and states the action directly.
✅ `Inspect the seal.`
❌ `Do an inspection of the seal.` / `Carry out an examination of the seal.` Source: Subject-to-rule index (Action 3.7).

---

## Section 4 — Sentences

### 4.1 Write one topic (one idea) per sentence
Keep each sentence to a single idea; put a second idea in a new sentence.
**Why:** One idea per sentence is easier to read, check, and translate.
✅ `The tank holds 40 liters. It has one drain valve.`
❌ `The tank, which holds 40 liters and has one drain valve, must be checked.` Source: Subject-to-rule index (Topics per sentence 4.1).

### 4.2 Do not omit words to make a sentence shorter
Keep the subject, the verb, and articles. Do not create "telegram" style.
**Why:** Removing structural words creates ambiguity, not clarity.
✅ `Make sure that the switch is off.`
❌ `Switch off — confirm.`

### 4.3 Use vertical lists for complex material
Turn long conditions, sequences, or enumerations into a vertical (bulleted or numbered) list introduced by a colon.
**Why:** Lists make parallel items and steps visible at a glance.
✅
```
Do a check of these items:
- the oil level
- the tire pressure
- the battery voltage
```
❌ `Check the oil level and the tire pressure and the battery voltage and the coolant.` Source: Subject-to-rule index (Vertical lists 4.3).

### 4.4 Connect only related ideas, with approved connectors
Join clauses only when the ideas are related, and only with approved connecting words (for example `and`, `or`, `but`, `then`, `because`).
**Why:** Unrelated ideas joined in one sentence force the reader to find the link.
✅ `Push the switch, and the lamp comes on.`
❌ `Push the switch, and the manual is in the cabinet.`

### Sentence length (mechanics in Sections 5, 6, 8)
- **Procedural sentence: 20 words maximum** (Section 5, rule 5.1).
- **Descriptive sentence: 25 words maximum** (Section 6, rule 6.3).
- Word-count method is defined in Section 8 (rules 8.4–8.7).
Source: Subject-to-rule index (Length of sentences 4.1, 4.2, 4.3, 5.1, 6.3, 8.4–8.7).

---

## Section 5 — Procedural writing

### 5.# Write one instruction per sentence
Give exactly one command in each sentence. Put a second action in the next sentence or the next numbered step.
**Why:** One command per sentence prevents a reader from missing the second half of a step.
✅
```
1. Remove the four bolts.
2. Remove the cover.
```
❌ `Remove the four bolts and then take off the cover and put it on the bench.`

### 5.1 A procedural sentence has 20 words maximum
Keep every instruction sentence to 20 words or fewer.
**Why:** Short commands are read and done correctly under time pressure.
✅ `Loosen the two clamps on the hose.` (7 words)
❌ A single 30-word instruction that chains three actions together.
Source: Subject-to-rule index (Length of sentences … 5.1; Cautions 7.#, 5.1).

### 5.3 Start each instruction with the command verb (imperative)
Begin the sentence with the verb in the imperative. Use the pattern **verb + object + (location)**.
**Why:** The action word comes first, so the reader knows immediately what to do.
✅ `Open the drain valve.`
❌ `The drain valve is to be opened by the operator.`

### 5.5 Use NOTES for extra information (not for actions)
A **NOTE** gives helpful information. A note must not contain an instruction, a warning, or a caution.
✅ `NOTE: The valve is easier to reach from the left side.`
❌ `NOTE: Remove the valve.` (an instruction does not belong in a note)

---

## Section 6 — Descriptive writing

### 6.3 A descriptive sentence has 25 words maximum
Keep sentences that give information to 25 words or fewer.
**Why:** Long descriptive sentences hide the main fact in subordinate clauses.
✅ `The fuel system has two tanks. One transfer pump moves fuel between them.`
❌ A single 40-word sentence with three nested clauses.
Source: Subject-to-rule index (Length of sentences … 6.3).

### 6.5 Write one topic per paragraph; start with the topic
Each paragraph covers one topic. State the topic in the first sentence.
**Why:** A single-topic paragraph that opens with its topic lets a reader scan and find information fast.
✅ First sentence names the subsystem; the rest describes only that subsystem.
❌ A paragraph that mixes the fuel system and the electrical system.

### 6.6 Write six sentences maximum in a paragraph
Do not write more than six sentences in one paragraph.
**Why:** Short paragraphs keep one idea visible and prevent overload.
✅ A 3–5 sentence paragraph on one topic.
❌ A 12-sentence paragraph.
Source: Subject-to-rule index (Length of paragraphs 6.6).

### 6.2 Use consistent key words and approved connectors
Repeat the same key word for the same thing across the paragraph; do not switch to a synonym. Connect ideas with approved connecting words.
**Why:** Reusing the exact key word tells the reader it is the same item; a synonym implies a different item.
✅ `the valve … the valve … the valve`
❌ `the valve … the unit … the device` (for the same part)

---

## Section 7 — Safety instructions

### 7.# Put the WARNING or CAUTION BEFORE the step it protects
Place the safety statement immediately **before** the action, never after. Definitions:
- **WARNING** = a risk of injury or death to persons.
- **CAUTION** = a risk of damage to equipment.
- (**NOTE** = information only; not a safety statement — see 5.5.)
**Why:** The reader must see the hazard before doing the action, not after.
✅
```
WARNING: THE FLUID IS POISONOUS. DO NOT GET THE FLUID IN YOUR EYES.
1. Open the drain valve.
```
❌ `Open the drain valve. WARNING: the fluid is poisonous.`
Source: Subject-to-rule index (Warnings 7.#, Cautions 7.# / 5.1, Notes 5.5); definitions per <https://www.asd-europe.org/standards-specifications/simplified-technical-english/>.

### 7.# State the condition, then the consequence, then what to do
Write the hazard as: the condition, its result, and the action to avoid it. Use the imperative for the action.
**Why:** Cause → effect → action is the fastest safe reading order.
✅ `WARNING: IF YOU TOUCH THE HOT SURFACE, YOU CAN GET BURNS. LET THE SURFACE BECOME COOL BEFORE YOU TOUCH IT.`
❌ `Be careful of heat.`

---

## Section 8 — Punctuation and word counts

### 8.1 Do not use unusual punctuation — no semicolons
Use only simple, common punctuation. Do not use the semicolon; write two sentences instead. Avoid the slash `/` for "and/or".
**Why:** Unusual punctuation is read inconsistently; two short sentences are unambiguous.
✅ `The pump starts. The lamp comes on.`
❌ `The pump starts; the lamp comes on.`
Source: Subject-to-rule index (Semicolons 8.1; Punctuation 8.1–8.3).

### 8.2 / 8.7 Use hyphens consistently
Hyphenate compound modifiers and the same terms the Dictionary hyphenates; be consistent through the document.
✅ `self-test`, `left-hand side`

### 8.3 / 8.5 Use parentheses and abbreviations carefully
Keep parenthetical text short. Define an abbreviation or acronym at first use.
✅ `the auxiliary power unit (APU)` … then `the APU`
❌ Using `APU` with no definition.

### 8.4 Introduce a vertical list with a colon; count words correctly
Use a colon to introduce a list. When you count words for the 20/25 limits, count the lead-in sentence and each list item by the Section 8 method (8.4–8.7).
✅ `Do these steps:` followed by numbered items.

### 8.6 Write headings, titles, units, and acronyms consistently
Keep headings short and parallel. Write units of measurement and acronyms the same way every time.
✅ `10 mm`, `28 V DC` (consistent throughout)

---

## Section 9 — Writing practices

### 9.1 Do not do a blind word-for-word replacement — rewrite the construction
Replacing a not-approved word one-for-one often breaks the sentence. Rewrite the whole construction so the result is still natural STE.
**Why:** STE approves *constructions*, not just words; a mechanical swap can create nonsense.
✅ `in order to charge the battery` → `to charge the battery`
❌ `in order to` → `for the reason to` (mechanical, wrong)
Source: Subject-to-rule index (Word-for-word replacement 1.2, 9.1).

### 9.2 Keep the approved meaning and part of speech (reinforces 1.2 / 1.3)
When you edit, confirm each remaining word still uses its one approved meaning and part of speech.

### 9.4 Be consistent
Use the same word, spelling, term, and format for the same thing everywhere in the document.
**Why:** Consistency tells the reader that identical wording means an identical thing.

### Grammar practices GR1–GR4 (Section 9)
- **GR1 — use `that`:** keep `that` to introduce a clause; do not drop it. ✅ `Make sure that the switch is off.`
- **GR2 — avoid ambiguous `with`:** do not use `with` to join actions or show cause. ✅ `Remove the panel. Use the special tool.` ❌ `Remove the panel with using the special tool for access with the wiring.`
- **GR3 — keep pronoun references clear:** repeat the noun if `it`/`they` could point to more than one thing. ✅ `Disconnect the hose from the pump. Then remove the pump.` ❌ `Disconnect it and remove it.`
- **GR4 — use `this`/`these` + noun, not alone:** ✅ `Do this test again.` ❌ `Do this again.`
Source: Subject-to-rule index (That 9-GR1, With 9-GR2, Pronouns 9-GR3, This 9-GR4).

---

## Fast rewrite checklist (apply in this order)
1. **Words:** swap every not-approved word for its approved alternative; keep Technical Names/Verbs. (§1)
2. **One meaning / one part of speech:** no noun-as-verb, no second meanings. (§1)
3. **Noun clusters:** break any string of more than 3 nouns. (§2)
4. **Articles:** restore every `a`/`an`/`the`/`this`. (§2.3)
5. **Verbs:** simple tenses only; active voice; no `-ing` verbs; no nominalizations. (§3)
6. **Sentences:** one idea each; ≤20 words (procedure) / ≤25 words (description). (§4–6)
7. **Procedures:** one imperative command per sentence; vertical lists for steps. (§5)
8. **Paragraphs:** one topic, topic-first, ≤6 sentences. (§6)
9. **Safety:** WARNING/CAUTION before the step; condition → consequence → action. (§7)
10. **Punctuation:** no semicolons/unusual marks; define acronyms; be consistent. (§8–9)

## Sources
- Official site: <https://www.asd-ste100.org/> · About STE: <https://www.asd-ste100.org/about_STE.html> · ASD standards page: <https://www.asd-europe.org/standards-specifications/simplified-technical-english/>
- Primary spec used for section titles + rule numbers: **ASD-STE100 Issue 7 (2017)** — *Table of contents*, *Subject-to-rule index*, *General introduction*, *Highlights*.
- Wikipedia: <https://en.wikipedia.org/wiki/Simplified_Technical_English>
- Vendor / practitioner explainers (cross-check): Acrolinx <https://www.acrolinx.com/blog/a-guide-to-simplified-technical-english-improving-your-technical-documentation/> · ClickHelp <https://clickhelp.com/clickhelp-technical-writing-blog/what-is-simplified-technical-english/> · Instrktiv <https://instrktiv.com/en/simplified-technical-english/> · Shufrans TechDocs <https://www.shufrans-techdocs.com/writing-in-asd-ste100/> · HandWiki <https://handwiki.org/wiki/Simplified_Technical_English>
