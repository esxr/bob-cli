# ASD-STE100 — Worked BEFORE → AFTER Examples

Ten conversions that show the rules firing. Use them as patterns. Rule numbers refer to `writing-rules.md`. The mix is deliberate: procedural, descriptive/technical, and general business/marketing prose — STE generalizes past aerospace.

---

## A. Procedural / instructional

### Example 1 — Chained procedure with passive voice
**Before:**
> Prior to commencing the installation, the mounting bracket should be positioned and the four securing bolts must be tightened, after which the cover can be reinstalled.

**After:**
> Before you start the installation, do these steps:
> 1. Put the mounting bracket in position.
> 2. Tighten the four bolts.
> 3. Install the cover again.

*Rules applied:* 1.4 (`prior to`→before, `commencing`→start), 3.6 (passive→active/imperative), 5.# (one instruction per sentence), 5.3 (command verb first), 4.3 (vertical list), 5.1 (each step ≤20 words).

### Example 2 — Software / IT procedure
**Before:**
> In order to configure the application, the user should navigate to the settings panel and, once there, the API key field will need to be populated prior to saving.

**After:**
> To configure the application, do these steps:
> 1. Open the settings panel.
> 2. Put the API key in the API key field.
> 3. Save the changes.

*Rules applied:* 9.1 (`in order to`→to, rewrite construction), 3.6 (active/imperative), 3.2/3.3 (simple tenses, no `will need to be`), 5.# (one instruction per sentence), 4.3 (vertical list). `API key`, `settings panel` kept as Technical Names.

### Example 3 — Consumer appliance instruction
**Before:**
> Depress the power button and, while holding it, rotate the dial to the desired setting; the appliance will then commence heating.

**After:**
> Push the power button. Hold the button and turn the dial to the setting you want. The appliance starts to heat.

*Rules applied:* 1.1 (`depress`→push, `rotate`→turn, `commence`→start), 8.1 (no semicolon → separate sentences), 3.5 (no `-ing` verb: `holding`→Hold), 4.1 (one idea per sentence).

---

## B. Descriptive / technical explanation

### Example 4 — System description with a long sentence and noun cluster
**Before:**
> The aircraft cabin air temperature regulation subsystem controller, which is located beneath the floor panel, continuously monitors and subsequently adjusts the airflow that is being supplied to the passenger compartment.

**After:**
> The controller for the cabin air temperature is under the floor panel. It monitors the airflow to the passenger compartment. It adjusts the airflow when this is necessary.

*Rules applied:* 2.# (7-word noun cluster → broken with `for`/`of`), 6.3 (one 34-word sentence → three ≤25-word sentences), 3.5 (`is being supplied`→supplied; no progressive), 1.4 (`subsequently`→removed/`when this is necessary`), 3.6 (active voice).

### Example 5 — Software feature description
**Before:**
> The platform utilizes a sophisticated caching layer that has been engineered to dramatically reduce latency, thereby ensuring that end-users will experience significantly faster page loads.

**After:**
> The platform uses a cache layer. The cache layer decreases latency. Because of this, pages load more quickly for users.

*Rules applied:* 1.4 (`utilizes`→uses, `sophisticated`/`dramatically`/`significantly` removed), 3.3 (`has been engineered`→simple present `uses`), 6.3 (split long sentence), connectors (`thereby`→`Because of this`). `latency`, `cache layer` kept as Technical Names.

### Example 6 — Reference/technical note with hidden verbs
**Before:**
> Performance of a calibration of the sensor is required prior to the initial utilization of the device.

**After:**
> You must calibrate the sensor before you use the device for the first time.

*Rules applied:* 3.7 (`Performance of a calibration`→`calibrate`; `utilization`→`use`), 1.4 (`prior to`→before, `initial`→first time), 4.2 (keep subject `You`), active voice. `calibrate`, `sensor` kept as Technical Verb/Name.

---

## C. Safety instructions

### Example 7 — Buried, vague warning
**Before:**
> Be careful when working near the terminals, as the residual voltage present in the capacitors is potentially hazardous and could cause injury if contact is made.

**After:**
> WARNING: THE CAPACITORS KEEP A VOLTAGE AFTER POWER-OFF. THIS VOLTAGE CAN KILL YOU. DO NOT TOUCH THE TERMINALS UNTIL YOU DISCHARGE THE CAPACITORS.

*Rules applied:* 7.# (WARNING label, safety statement placed before the action), 7.# (condition → consequence → action), 3.6 (active/imperative), 1.3 (`hazardous`/`potentially`→plain `can kill you`), 4.1 (one idea per sentence).

---

## D. General business / marketing prose

### Example 8 — Marketing sentence
**Before:**
> Leveraging cutting-edge technology, our solution empowers organizations to seamlessly optimize their workflows and accelerate time-to-value.

**After:**
> Our software uses new technology. It helps companies to make their workflows better and to get results more quickly.

*Rules applied:* 1.4 (`leveraging`→uses, `empowers`→helps, `optimize`→make better, `seamlessly` removed), 3.5 (`Leveraging`→`uses`; no `-ing` verb), 4.1 (one idea per sentence), 6.3 (≤25 words), plain connectors. Note: STE removes hype adjectives (`cutting-edge`, `seamlessly`).

### Example 9 — Internal memo / policy
**Before:**
> In order to ensure compliance, all personnel are required to submit their expense reports prior to the end of the month; failure to do so may result in delayed reimbursement.

**After:**
> All staff must send their expense reports before the end of the month. If you do not send your report before this time, your payment can be late.

*Rules applied:* 9.1 (`in order to ensure compliance` removed as empty; rewrite), 1.4 (`personnel`→staff, `prior to`→before, `may`→can), 8.1 (semicolon → two sentences), 3.6 (active voice), 4.1 (one idea per sentence).

### Example 10 — Support-doc / help-center prose
**Before:**
> Should you encounter any difficulties during the setup process, please do not hesitate to reach out to our support team, who will endeavour to assist you as expeditiously as possible.

**After:**
> If you have a problem during the setup, send a message to the support team. The support team will try to help you quickly.

*Rules applied:* 1.4 (`endeavour`→try, `assist`→help, `expeditiously`→quickly, `Should you encounter`→`If you have`), GR2/plain (`do not hesitate to reach out`→`send a message`), 3.6 (active voice), 4.1/6.3 (short sentences, one idea each).

---

## Patterns to reuse
- **Procedure pattern:** `Command verb + the + object + (location).` One command per sentence. Steps in a numbered vertical list. (§5)
- **Description pattern:** `The + thing + simple-present verb + the + object.` One idea per sentence, ≤25 words. (§6)
- **Result pattern:** `The + thing + comes on / opens / starts.` (simple present, active)
- **Safety pattern:** `WARNING/CAUTION: <condition>. <consequence>. <imperative action>.` before the step. (§7)
- **Marketing→STE:** delete hype adjectives and adverbs; turn one long claim into two plain facts; use `use/help/make … better/get`. (§1, §4)
