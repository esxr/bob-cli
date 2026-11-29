# ASD-STE100 Vocabulary — Working Reference

How the STE **Dictionary** works, how to recognize words you may keep, and a categorized cheat-sheet of **not-approved → approved** swaps. Use this together with `writing-rules.md`.

> **Licensing / accuracy note.** The official STE Dictionary (~900 approved words + ~1,200 not-approved words) is **copyright ASD and is not reproduced here**. The swaps below are **APPROXIMATED** from publicly published STE examples and from standard plain-English guidance that matches STE's "simplest common word" principle. Entries marked **[STE]** are documented in official or primary STE sources; entries marked **[approx]** are consistent with STE but not individually verified against the licensed Dictionary. When in doubt, keep the meaning and rewrite the whole construction (rule 9.1) instead of swapping word-for-word.

---

## 1. The core principle

- **One word = one part of speech = one meaning.** Every approved word is allowed as a single part of speech, with a single approved meaning. Example: `test` is approved as a **noun** only (`do the test`), not as a verb (`to test`). `oil` is approved as a **noun** only (`the oil is dirty`), not as a verb (`oil the valve`). Source: <https://en.wikipedia.org/wiki/Simplified_Technical_English>
- **Simplicity and frequency decide the approved word.** When English has several synonyms, STE approves the simplest, most frequent one and forbids the rest. Official example: STE uses **`start`** instead of `begin`, `commence`, `initiate`, or `originate`. Source: ASD-STE100 Issue 7, *General introduction*.
- **Approved meaning is fixed.** Official example: `fall` is approved only as "to move down by the force of gravity" — **not** "to decrease." Source: ASD-STE100 Issue 7, *General introduction*.
- **Spelling:** American English (Merriam-Webster): `color`, `center`, `canceled`, `anodize`.

### How the Dictionary lists words
Each entry has four columns: **(1) word + part of speech**, **(2) approved meaning OR approved alternatives**, **(3) an STE example**, **(4) a non-STE example**. Convention:
- A word in **UPPERCASE** is **approved** (e.g., `ACCESS`, `START`).
- A word in **lowercase** is **not approved**; the entry then gives one or more **UPPERCASE approved alternatives**. The first alternative usually has the same part of speech, but not always — so you may need to change the construction. Source: ASD-STE100 Issue 7, *Highlights* / *Dictionary introduction*; <https://www.acrolinx.com/blog/a-guide-to-simplified-technical-english-improving-your-technical-documentation/>

---

## 2. Technical Names and Technical Verbs — words you KEEP

STE lets writers add field-specific vocabulary on top of the general Dictionary. These are the **most important thing to preserve** when rewriting: never "simplify" a real product, part, or standard name into a plain word.

### Technical Names (TN) — nouns you may keep
A Technical Name is a noun (or noun phrase) that names a real thing: a part, assembly, material, tool, substance, location, circuit, document, or state. Recognize them as concrete named objects with no simpler correct equivalent. Rules 1.1 and 1.5–1.13 permit them.
Examples: `propeller`, `overhead panel`, `aural warning system`, `landing gear`, `grease`, `oxygen`, `circuit breaker`, `torque wrench`, `hydraulic fluid`. Product/brand/standard names (`Boeing 747`, `ASD-STE100`, `Torx`, `NAS1149 washer`) are Technical Names.

### Technical Verbs (TV) — action verbs you may keep
A Technical Verb is a field-specific action with no plain-word equivalent. Rules 1.1, 1.12, 1.13 permit them, including **manufacturing**, **computer**, and **operational** actions.
Examples: `ream`, `drill`, `solder`, `anodize`, `machine`, `crimp`, `download`, `reboot`, `calibrate`, `bleed` (the brakes).

### How to apply this while rewriting
1. If a word names a real part/material/tool/process and has no simpler correct word, **treat it as a Technical Name/Verb and keep it**.
2. Keep product names, model numbers, standard numbers, UI labels, and code identifiers **exactly**.
3. Only swap **general-language** words (the connective tissue: verbs like `utilize`, connectors like `however`, modifiers like `sufficient`).

Source: ASD-STE100 Issue 7, *General introduction* ("company-specific or project-oriented technical words … technical names and technical verbs") and *Subject-to-rule index*.

---

## 3. Not-approved → approved cheat-sheet

Match **case-insensitively, whole word / whole phrase**. After a swap, re-read the sentence and fix grammar (rule 9.1). Keep the **first** alternative unless the sentence needs another.

### 3a. Verbs (action words)
| Not approved | Approved | Tag |
|---|---|---|
| begin, commence, initiate, originate | start | [STE] |
| terminate, cease, discontinue, halt | stop | [approx] |
| conclude | end, finish | [approx] |
| utilize, utilise, employ (a tool) | use | [approx] |
| assist | help | [approx] |
| endeavour, endeavor, attempt | try | [approx] |
| obtain, acquire, procure | get | [approx] |
| accomplish, achieve, perform, execute | do | [approx] |
| ascertain, determine | find out, calculate | [STE] |
| comprehend | understand | [approx] |
| indicate, display, illustrate, demonstrate, list (as a verb) | show | [STE] |
| view (as a verb), observe | look at, see | [STE] |
| modify, alter | change | [approx] |
| eliminate | remove | [approx] |
| facilitate | help, make easy | [approx] |
| fabricate, manufacture (general use) | make, build | [approx] |
| purchase | buy | [approx] |
| request (as a verb), inquire | ask | [approx] |
| require | need | [approx] |
| verify | make sure, check | [approx] |
| ensure | make sure | [approx] |
| proceed | continue, go | [approx] |
| prohibit | do not let, do not allow | [approx] |
| permit (as a verb) | let | [STE] |
| provide | give, supply | [approx] |
| retain, maintain (= hold) | keep | [approx] |
| transmit | send | [approx] |
| transport | move, carry, send | [approx] |
| rotate | turn | [STE] |
| depress, press | push | [STE] |
| actuate | operate, push | [STE] |
| avoid | do not | [STE] |
| follow (an instruction) | obey | [STE] |
| describe | tell (about) | [STE] |
| oil (as a verb) | apply oil, lubricate | [STE] |
| grease (as a verb) | apply grease | [STE] |
| copy (as a verb) | make a copy, record | [STE] |
| render | make | [approx] |
| generate | make, cause | [approx] |
| comprise, constitute | be, include, have | [approx] |
| incorporate, integrate | include, add | [approx] |
| conflict (as a verb) | be different | [STE] |

### 3b. Connectors and transitions
| Not approved | Approved | Tag |
|---|---|---|
| however, nevertheless, nonetheless | but | [STE] |
| therefore, thus, hence, consequently | so | [approx] |
| moreover, furthermore, in addition, additionally | also | [approx] |
| since (for a cause) | because | [STE] |
| whilst | while | [approx] |
| amongst | among | [approx] |
| in order to, so as to | to | [STE] |
| prior to | before | [approx] |
| subsequent to, following (= after) | after | [approx] |
| regarding, concerning, pertaining to, with regard to, with respect to | about | [approx] |
| via | by, through, on | [approx] |
| per | for each | [approx] |
| due to the fact that, owing to the fact that | because | [approx] |
| in the event that, in the event of | if | [approx] |
| in accordance with | per, follow | [approx] |
| in conjunction with | with | [approx] |

### 3c. Modifiers (adjectives / adverbs / quantifiers)
| Not approved | Approved | Tag |
|---|---|---|
| sufficient | enough | [approx] |
| additional | more, other | [approx] |
| numerous, multiple, various, several | many, some | [approx] |
| approximately | about | [approx] |
| currently, presently | now | [approx] |
| previously | before | [approx] |
| frequently | often | [approx] |
| adjacent to | near, next to | [approx] |
| close (as an adjective = near) | near | [STE] |
| prescribed, certain (= specified) | specified | [STE] |
| optimum, optimal | best | [approx] |
| toxic | poisonous | [STE] |
| may (= permission/possibility) | can | [STE] |
| should, shall (= obligation) | must | [STE] |
| commence (as "commencing") | start | [STE] |

### 3d. Wordy phrases → plain STE
| Not approved | Approved | Tag |
|---|---|---|
| at this point in time | now | [approx] |
| until such time as | until | [approx] |
| with the exception of | except | [approx] |
| in close proximity to, in the vicinity of | near | [approx] |
| a number of | some, many | [approx] |
| the majority of | most | [approx] |
| is able to, has the ability to, has the capability to | can | [approx] |
| make an adjustment to | adjust | [approx] |
| give consideration to, take into consideration | consider | [approx] |
| for the purpose of | to, for | [approx] |
| in the near future | soon | [approx] |
| e.g. | for example | [approx] |
| i.e. | that is | [approx] |
| etc. | (list the items; do not use "etc.") | [approx] |
| aforementioned, said (= this) | this, these | [approx] |

### 3e. Nouns
| Not approved | Approved | Tag |
|---|---|---|
| danger | risk | [STE] |
| job | task | [STE] |
| technique | method | [STE] |
| data (general use) | information | [STE] |
| component | part | [approx] |
| portion | part | [approx] |
| personnel | persons, people | [approx] |
| acceptance (as a noun) | accept — rewrite as a verb (`before you accept…`) | [STE] |

---

## 4. Homograph traps (part-of-speech matters)
These words are **approved as one part of speech but not another**. A whole-word linter cannot tell them apart, so a human must confirm the part of speech:
- **oil** — approved noun; **not** a verb → `apply oil`.
- **test** — approved noun; **not** a verb → `do a test`.
- **list** — approved noun; **not** a verb → `show`.
- **close** — approved verb (restricted meaning: move together / operate a circuit breaker); **not** the adjective "near".
- **view / copy / grease** — nouns are fine; the **verb** forms are not approved.

## 5. Do-not-touch list
See `preservation.md` for the full do-not-touch list (code, math and the U+2212 minus, Technical Names, quotations, URLs, numbers, and units).

## Sources
- Official: <https://www.asd-ste100.org/about_STE.html> · ASD-STE100 **Issue 7 (2017)** *General introduction*, *Highlights* (dictionary change list: `avoid`→DO NOT, `danger`→RISK, `job`→TASK, `technique`→METHOD, `certain`/`prescribed`→SPECIFIED, `determine`→CALCULATE, `list`(v)→SHOW, `view`(v)→LOOK, `actuate`→PUSH, `conflict`→DIFFERENT), *Subject-to-rule index*.
- <https://en.wikipedia.org/wiki/Simplified_Technical_English> (one-word/one-part-of-speech; `oil`/`test` examples)
- Practitioner word set (`but` not however; `because` not since; `can` not may; `must` not should/shall; `obey` not follow; `push` not press): STE practitioner guides indexed via <https://www.asd-ste100.org/> and community STE skills.
- Acrolinx, ClickHelp, Instrktiv, Shufrans TechDocs, HandWiki (see writing-rules.md Sources).
