# clone-ux: copy an app's UX (drive it, map each view and action in Figma with notes, build ours, check it live)

Use when: "/clone-ux", "clone this app's UX", "copy Superhuman's UX into the dashboard", "map every view and shortcut
of <app>", "map each view and action in Figma with notes", "annotate the app map in Figma", "make a census of an
app's states", "is the census complete", "check the Figma map against the census", "build our version from the map",
"live check the clone", or a goal's PROOF asks for a view and action CSV, an annotated Figma map, or a live check of a
clone. Not for: frames at pixel parity alone (figma skill: `dom-parity.md`, `union-frames.md`, `video-frames.md`), one
page restyled to Figma frames (figma `dom-parity.md` section 7), or a copy of a code repo (alpha operations
`agent-clone.md`).

Built 18 Nov 2026 by "Alpha: Clone UX" from these runs (replies with proof paths:
`~/Desktop/alpha/ops/proofs/focus-1118/clone-ux/G1-replies.md`):

| Run | What it did | Proofs |
|---|---|---|
| Alpha: Research HeyClicky and Alpha: HeyClicky App, 17 Nov | website: 12 pages at 2 widths, 379 animations; Mac app: 125 states (110 reachable, 15 with reasons), 110 frames at SSIM 0.9995+, 19 reactions 0 ms off | `~/Desktop/alpha/ops/proofs/research-heyclicky/` (`app-states.json`, `app/`, `G4-parity.csv`, `app/G4-reactions.csv`, `progress.md`) |
| Bob: Desktop Assistant, 17 Nov | 113 items mapped onto a clone of a peer's frame: annotations plus cards with node-id links, read back 113 of 113 | `~/Desktop/alpha/ops/proofs/desktop-agent-map/` (`calls.log`, `build_all.js`, `figma-check.json`) |
| Email Dashboard UX, 2 Nov | Superhuman: 39 live states, 25 frames at parity, 40 prototype reactions | `~/Desktop/alpha/ops/proofs/email-ux/`, figma `references/dom-parity.md` |
| Bob: Multipeer Figma, Bob: Nodeterm Figma, 26 Oct-1 Nov | an app with no AX tree mapped by pixel; states reached by changing files with the shell | wiki: `bob knowledge search app-map` |
| Alpha: Email Superhuman, 18 Nov (first use of this file) | census of 188 rows from the cached JS bundle (124 sheet, 64 hint toasts), 124 of 124 against the live "?" sheet; Figma map of 8 frames, 377 annotations, 188 cards | Alpha/dashboard branch `flow/email-superhuman` (`9664cec1`), `proofs/flows/email-superhuman/` (`incidents.md`, `G1-figma.md`, `tools/`); notes: `~/Desktop/alpha/ops/proofs/focus-1118/clone-ux/G3-use.md` |

**Run it in parallel** when the run has more than about 20 frames (views x widths) or the owner asks: one capture
session, N rebuild sessions on a shared queue, frames rebuilt only from Figma components
(`references/clone-ux-parallel.md`).

## Rules that come first

1. **Never take window focus** (SKILL.md rule 1). Desktop apps: AX presses and cmux-cua background clicks and keys.
   Web and Electron: headless Playwright or CDP, or a bob browser pane. Hover states, held keys and drags need real
   pointer or key events, which move the person's own pointer: ask first (a picker, or an Associate's exemption),
   or keep each such row as "not driven: needs the real pointer" with the source line that proves it exists. The
   HeyClicky app run had focus by the owner's direct order for that goal only (`research-heyclicky/progress.md`,
   17 Nov 14:05:35); that order does not carry over to another run.
2. **Nothing leaves the Mac.** No state is reached by sending a message, buying, signing in or out, installing an
   update, or changing a setting the owner uses. Such a row stays in the census with `reachable` = no and its reason
   (HeyClicky: 15 rows). A press that turns out to toggle an owner setting is pressed again and the window shot is
   diffed against the shot before the first press (0.00% px changed = restored), both presses logged.
3. **Settle the bar before building**, by picker when the goal does not name it: which views, what parity means
   (behaviour only, boxes within 1 px, or SSIM at a number), what stays editable, the day's Figma call budget.
   HeyClicky spent about 150 min on the last SSIM points before the owner set 0.998 with editable fades.
4. **Your own page in Figma, added last.** `figma.createPage()` appends; never reorder pages (other loaders read
   `figma.root.children[n]`). Annotate a `frame.clone()` of a peer's frame, never the frame: peers rebuild frames by
   name, which drops node ids and annotations. Write on a peer's page only in a slot it grants by message, then tell
   it so it re-scores. Before waiting on a slot, check the peer is alive (`ListAgents`, `bob ended`): on 17 Nov a
   slot wait ran about 3.5 h and the owner retired before it.
5. **Private reference only.** Nothing is published. Mask real data before it reaches Figma and run the leak scan
   (figma `dom-parity.md` section 5) on the census CSV as well as the Figma plan: on 18 Nov a live-sheet column held
   the account's email and a note held a mailbox name.
6. **Write the read-back check before the build.** The map is done when `check.py` passes, not when the build call
   returns (step 5).

## Steps at a glance

| # | Step | Output | Done when |
|---|---|---|---|
| 1 | Census from source, no driving | `census.csv` | every row has a source line |
| 2 | Prove the census complete | `census-diff.md` | each source diff has 0 unmatched |
| 3 | Drive to confirm and capture | shots, `flows.json`, evidence cells | every reachable row has a shot and a time |
| 4 | Map in Figma | page "<App> map": frames, annotations, cards, notes, reactions | built by one re-runnable loader |
| 5 | Read back | `read-*.json` (a file per part), `check.json`, map shot | `check.py` exits 0 |
| 6 | Build ours | code, one key test per action id | tests pass, count = rows marked `ours` |
| 7 | Live check | `live-check.csv`, shots | every row PASS on the live URL |

## 1. Census from source (no driving)

One CSV row per action, keyed by an id of a capital letter and 3 digits (`A012`). Columns: `id, view, action, kind`
(key, click, hover, drag, type, menu, gesture, note), `key, target` (DOM selector, AX path or pixel box),
`result_view, toast` (exact text), `source, reachable` (yes/no), `reason, evidence` (shot path and time),
`figma_node, ours` (our route or handler), `test` (test name). `check.py` needs `id` and `view`; it also reads
`reachable`, `reason`, `kind` and `result_view`.

Read the app's own record of itself first; drive it only to confirm (step 3).

- **Electron or web app:** the JS bundle the app caches on disk. Superhuman's sits in
  `~/Library/Application Support/Superhuman/Service Worker/CacheStorage/<id>/<bucket>/<hash>_0`: find it with
  `grep -l -a '<a UI string>'` and take the newest by mtime. It holds the command list
  (`id, keyCode:["C"], title:"Compose"`) and the hint toasts (`"Next time, hit ",["E"]," to Mark Done instantly!"`).
  `source` = build hash + byte offset. Add a CDP DOMSnapshot of each live state (figma `dom-parity.md` section 1) and
  the app's own shortcut sheet ("?" or Cmd+K).
  - Hint toasts can share one switch statement, where one case looks up a table (Superhuman's folder toasts: 1 case,
    40 rows). Expand every case that indexes a lookup table into one row per entry.
  - A bracket group in toast text is a key only if every token is 2 characters or less, or a key word (Cmd, Shift,
    Enter, Esc, Up, Down): "[Recipients copied to clipboard.]" is bold text, not keys (`hint_parts()` in
    `proofs/flows/email-superhuman/tools/g1_figma.py`).
- **Website:** `sitemap.xml`, `robots.txt` (skip Disallow paths), the home page's links; animations from the Web
  Animations API plus style polling (`research-heyclicky/tools/anim.py`, `anim2json.py`).
- **Native Mac app with an AX tree:** an AX dump per window (`research-heyclicky/app/work/ax_dump.py`), every window
  of the pid including menus and popovers (`cgwins.py`), the app menus. `source` = AX path.
- **No usable AX tree** (egui, winit): controls by pixel box. Group twins (the same control in another layout,
  shifted) and close each with a reason naming the pressed twin and its press time; press only controls with no
  mapped twin (Multipeer Figma, 26 Oct: 60 open controls to 3).
- **States only an outside change shows** (a deleted folder, a file changed elsewhere): make them with the shell on
  test objects made for the step, inside the sandbox, and log each `mkdir` and `rm` with its time (Nodeterm Figma,
  1 Nov).

**A CSV with other columns** (an older run, or one built from a source's own fields) can still go through `check.py`:
rename or fill the columns below, and keep the extra ones (`check.py` ignores them). Example, Superhuman's
`G1-shortcuts.csv` (`id, kind, section, key, action, view, hint_text, our_action, source_sheet, source_toast, shown_if,
live_sheet`):

| Census column | From | Rule |
|---|---|---|
| `id`, `key`, `action` | the same names | as is |
| `view` | `view` | a row shown in every view ("any") takes the view whose frame holds its annotation |
| `kind` | `key` | key when `key` is set, else note; the old sheet/toast origin goes into `source` |
| `toast` | `hint_text` | the exact text |
| `source` | `source_sheet` + `source_toast` | build hash and offset of each |
| `ours` | `our_action` | empty when it starts "n/a", with the rest as `reason` |
| `reachable`, `reason` | none | `check.py` reads an empty `reachable` as yes; set no with a reason for each row not driven |
| `result_view`, `target` | none | fill in step 3; an empty `result_view` skips that row's reaction check |
| `evidence` | `live_sheet` | only after the leak check (rule 5); add the step 3 shot path and time |

## 2. Prove the census complete

Neither past run proved it. HeyClicky's census missed 8 panel screens (hover cards, tab tooltips, upgrade banners),
found only in the owner's own screen recording (about 25 min). Before mapping, diff each of these against the CSV and
write `census-diff.md` with counts and the unmatched items:

1. the app's own shortcut or command list ("?" sheet, Cmd+K list, menu items): every entry has a row;
2. every actionable element in each captured view (AX elements with actions; DOM elements with handlers or role
   button, link, tab, menuitem): each has a row or a twin reason;
3. a 20 s screen recording of normal use, frame-sampled: every distinct screen matches a view;
4. hover-only parts (opacity 0 in the DOM still has a box) and timed states (toasts, banners, empty states).

Save screen recordings to the Desktop, not the temp folder: the 17 Nov recording was gone from it before a copy.

Before any clip from a live page, read `devicePixelRatio` and the CSS viewport (`innerWidth`, `innerHeight`) and scale
every DOM box by them: Superhuman runs at zoom 1.44 (CSS 1111x694), and unscaled clips missed their targets.

## 3. Drive to confirm and capture

**Keys into a signed-in app hit real data.** On 18 Nov a row passed a "read" check but was a saved draft: Enter opened
it with focus in To, and 6 test letters became a recipient chip (removed, nothing sent; `incidents.md` item 1). Put
these guards in the driver, not in your head (`tools/sh_drive.mjs` in that run):
1. Open with Enter only a row that is read and has no draft marker (Superhuman: `isRead` and no
   `.ThreadListItem-draft`).
2. Before each letter key, read the active element; stop if it is an input, a textarea, a contenteditable or a
   recipient list.
3. After Enter, check the view is the one expected (a thread: messages on screen) before the next key.
4. In a command palette, press Enter only after reading that the highlighted item is the one typed ("Discard Draft"
   can rank first).

- **Mac app:** AXPress by label (`app/work/axpress.py`) for buttons, tabs and menus; cmux-cua `click` by
  `element_index`, and `press_key` with `delivery_mode` "background" (it reads "unverifiable": check with a shot).
  Log the front app (`lsappinfo front`) before and after every step; a change is a focus breach to report.
- A fully covered winit or egui window gets no redraws, so queued AX presses wait. Move it by AX
  (`kAXPositionAttribute`, which does not activate the app) so about 25 pt shows; log the old position, put it back.
- **Window shots:** one window by id with CGWindowListCreateImage (`app/work/qcap.py`, `cap.py`), 2 byte-equal shots
  0.4 s apart, so only still states count. `screencapture -l` on a popover returns the parent window, and
  `screencapture -x -o -l` can return a smaller frame mid-redraw: check the width and retry.
- **Web pages:** freeze before the shot: Playwright `clock.pause_at` (`clock.install` lets time run), animated images
  held on one frame, finished CSS animations switched off by name (a full-page shot restarts them), 2 byte-equal
  shots around the DOM snapshot (`research-heyclicky/tools/capture.py`; about 55 min lost before these fixes).
- **Electron with a debug port:** `open -g` can still bring it to the front for about 1 s; sample the front app
  every 0.2 s, put the previous app back, log the time (figma `dom-parity.md` section 6).
- **Relaunching an app restores its saved window state**, and `open -g -j` does not stop that: on 18 Nov Superhuman
  reopened in its saved full-screen Space on the built-in display and held the front for 16 s (`G1-focus-log.txt`,
  BREACH line). With the app quit, set full screen off and the window bounds on the allowed display in its own state
  file (Superhuman: `config.json` `state.windows[0]`), read the file back (the app rewrote an earlier edit), then
  launch with `open -g -j` and log `lsappinfo front` every second for 15 s.
- **Motion:** record at 60 fps with ScreenCaptureKit (`app/work/screenrec.swift`, start epoch from `rec.sh`) and time
  each transition (`anim.py`, `flows.py` write `app-flows.json`).
- In a sweep, skip history Back and Forward: a pan of a mostly empty view passes a 1% pixel check as the same state
  (Multipeer Figma, 27 Oct). Restore the view after any step that can pan or zoom.
- **Commands through the page's own message** (Electron apps that take `{type: "run-command", id}`, as the ChatGPT
  desktop app does): the handler first checks that the command is available here, and does nothing when it is not.
  On 24 Nov 2026 on the home view, searchChats opened its dialog and settings opened, while openCommandMenu and
  searchFiles did nothing. Before a run, send a few ids and read dialogs, menus and the node count for 2 s. A shot
  that is pixel-equal to the base is then a true result: log it as shot, and give it no frame.
- **A repair must also scroll lists back to the top.** An opened chat scrolls the sidebar to its row, and the sidebar
  keeps that scroll on the next route (24 Nov 2026: home differed by a mean of 2.2, and the run stopped itself). A
  saved list of scrolled elements holds only those above 0, so after you set it, set to 0 each element that is
  scrolled now and is not in the list. Read the row's unread mark before you log an account change.
- **Two window shots of one still state can differ in about 440 pixels** at the corners and the traffic lights
  (24 Nov 2026). Byte-equal holds inside one pair; across runs, say "same look" from SSIM or a pixel threshold.
- **Media and container query rows** have no press: shoot the view at each width. Take one DOM snapshot per width,
  and point each later row whose shot has the same sha to it (1435 shots, 5 snapshots, 24 Nov 2026).
- **Read why a hover row shows no tooltip before calling it open.** A tooltip component can turn itself off:
  the ChatGPT app's Tooltip takes `disabled` and `enabledWhen: "target-overflows"` (24 Nov 2026: 28 row x width
  slots showed nothing). A permission tip ("You don't have permission to build agents") is disabled while the account
  has that permission; a name tip shows only when its name is cut (seen at 1024 and 768, not at 1440). On a miss,
  walk each tried element's React fibers to the Tooltip props and read only booleans and short code words, plus
  whether the target overflows. Log "not shown in this account state" or "not shown at this width" with those flags;
  keep any other miss open. Never read the tip's text there.
- **CDP keys skip the native menu.** `Input.dispatchKeyEvent` goes to the renderer, so a key that only a native menu
  accelerator takes does nothing. Check each key once per run and reuse the answer at every width. Check it on the
  view that owns it (home, with the composer focused in the page), not on a settings page: the app shell registers
  its keys only where the main layout is mounted. On 24 Nov 2026, 46 of 51 keys looked dead on a settings page, and
  7 of the first 16 of them worked on home. Count a key that is still dead as held, not as open.
- **A key that opens a chat can bring the window to the front.** On 24 Nov 2026 Command+Option+4 ("open recent
  chat 4") fronted the Electron window, while the same action as a page message never did. Run the front-app guard
  after every key, hold the keys that open or switch chats, and never call activate to give the front back.
- **Read the composer text before a base shot.** A stray one-letter draft from an early key run showed in 1798 later
  shots, with the send button lit. Compare each new base with the first screen recording, or read the editor box's
  text length from the DOM snapshot, and put the caret at the end before a key so no key can delete a draft.
- Write each row's shot path and time into `evidence`.

## 4. Map in Figma

Order: own page, frames, annotations, cards, notes, reactions; data in one payload, built by one re-runnable loader.

- **Page:** `figma.createPage()` named "<App> map", appended last. Keep its id. If use_figma refuses the file (a
  View seat's call limit, or no edit access), make a new file in a team where the account has a Full seat, and link it
  from the old file's notes (18 Nov: the 2 Nov Superhuman file refused both accounts; `G1-figma.md` "Why a new file").
- **Frames:** one per view. When a peer has parity frames, `frame.clone()` them onto your page. Otherwise build from
  the captures with the figma skill (`dom-parity.md` for a live DOM, `union-frames.md` for app PNGs,
  `video-frames.md` for a recording). Build traced layers in SVG mode from the start: one
  `figma.createNodeFromSvg` per layer made 10k+ nodes in about 4 s, against 65.5 s for one `createVector` per node.
- **Annotation** on the node the action works on, for example
  `**A012** E · Mark done · toast: "Next time, hit E to Mark Done instantly!" · ours: done()`. Several ids may share
  one node: collect them in a map and set each node once,
  `node.annotations = mds.map(md => ({labelMarkdown: md}))`. Never spread the old list back in: a read-back
  annotation carries both `label` and `labelMarkdown`, and Figma refuses the write ("Only one of label or
  labelMarkdown should be given"; 18 Nov, call esh-02). To keep annotations made by someone else, map them first:
  `{labelMarkdown: a.labelMarkdown || a.label}`.
- **Id badges:** annotations do not show in `get_screenshot` or an export, so a proof shot shows none. Next to each
  annotated layer, also draw a small text badge with its ids, placed with an overlap check against the badges already
  placed (`tools/g1_figma_build.js` in the Superhuman run).
- **Card** per action id: a frame named `card A012` in a column frame per view (`col <view>`), holding title, key,
  toast, the steps to reach it, the source line, and a link to the annotated node as a URL
  `https://www.figma.com/design/<fileKey>/?node-id=<node id with "-" for ":">`. Do not use `setRangeHyperlink` with
  type NODE on nested nodes: it threw "Invalid hyperlink target node specified" and rolled back the whole loader
  write (17 Nov, about 15-20 min). use_figma refuses `setPluginData`, so the URL is the link `read.js` follows.
- **Note** beside each frame: a TEXT node `Note: <frame name>`, 40 px to the right, Inter 12, 440 wide: "How it pulls
  up:" with numbered steps, then the measured timings (`research-heyclicky/app/work/build_app.js` line 127; sample
  `app/work/fig/c24.js`).
- **Reactions** for transitions: ON_KEY_DOWN key codes, paint-free hotspots for clicks and hovers, MOUSE_ENTER with
  delay 0, flow starts set on the frames' own page (figma `dom-parity.md` section 3; figma SKILL.md "Prototypes":
  ON_DRAG needs SMART_ANIMATE). Timed motion: Smart Animate with the measured duration.
- **Data in, not pasted:** pack the plan with `~/.claude/skills/figma/scripts/chunkpack.py` onto a carrier rect and
  build in one loader call (figma `fast-build.md`). Give every node the loader makes a name prefix (for example
  "G1 · "), and have the loader first remove the nodes with that prefix, so a rebuild leaves no stale frames and a
  retry starts clean (one throw rolls back the whole call).
- **Log every call** as `<time> cuNN read|write: what` in `calls.log`. A seat allows 200 use_figma calls a day and
  10 a minute (figma SKILL.md "Limits").

## 5. Read back

1. Copy `scripts/clone_ux/read.js`, set `PAGES` to the map page id, run it as a read-only use_figma call. It
   returns frames, annotated nodes with their ids, cards (target id, link resolves, target annotated with the same
   id), the Note count and reactions, as compact strings. A card whose target is on another page (an owner's frame)
   is read through `getNodeByIdAsync`, and its frame and annotation are added, so one read of the map page covers it. Never `findAll` a big traced page: about 1M nodes fails and rolls back.
   **Page a long map.** use_figma refuses a return over 48,000 bytes, and on 22 Nov 2026 one long page passed it.
   Each call reads the top-level children (`page.children`) from `FR[0]` and stops before `BUDGET` (44,000 bytes) at
   a child. Its return gives `next`, the first child it did not read, and `childTotal`. While `next` is not null, set
   `FR = [next, 1e9]` and run again. A child that alone passes `BUDGET` comes back as an error line: split that frame.
2. Save each part from the transcript, not retyped, one file per call:
   `python3 ~/.claude/skills/figma/scripts/grab_result.py <transcript.jsonl> "cuNN read" read-1.json`.
3. `python3 scripts/clone_ux/check.py census.csv read-*.json --out check.json` merges the parts, prints one line per
   check and exits 0 only when all pass: `rows` (unique ids, a reason on each unreachable row), `frames` (a frame per view),
   `ann` (each reachable id annotated; no annotation id outside the census), `cards` (a card per id, its link
   resolves, its target names the same id), `rx` (each key, click or hover row whose `result_view` differs has a
   reaction from its view's frame to that frame), `parts` (the parts of a paged read cover every top-level child; it
   names the `FR` start of a missing part). `--no-cards` for a map with annotations only. A map of more cards than one
   return holds: page the cards with `SLICE` too, and pass all the read files.
4. One `get_screenshot` of the map page for the proof (the id badges from step 4 make the annotations visible in it).

A count inside the build call (Superhuman: 377 set, 377 read) shows the write landed. It does not compare the map
with the census, so run `check.py` too.

Tested 18 Nov 2026 on Desktop Assistant's map (page 55:2 of file `jSwjlWCALpTGSPZ0Afg5Gz`, call cu02): 113 of 113 on
every check, the same as its own `figma-check.json` (cards 113, annotated nodes 18, annotated links 113). Proof:
`~/Desktop/alpha/ops/proofs/focus-1118/clone-ux/check-55-2.json`.

## 6. Build ours

- Build from the census rows, not from memory: each reachable row with an `ours` cell becomes one handler, and the
  row id goes into its test name (`test_A012_mark_done`), so `grep -c` counts coverage.
- Key tests: for each key row, dispatch the key in the built view and assert the result view and the toast text
  (the exact string from the census). For each click row, the same with the element. Tests with an id = reachable
  rows marked `ours`.
- Visual parts from the frames: measure lines, not scores (figma `app-from-frame.md`).
- Alpha's dashboard: where the code lives, how a change ships and how pages are shot are in the alpha skill
  (operations `dash-design-parity.md`, `dash-ship.md`, `dash-shot.md`).

## 7. Live check

- Drive the live build with the same CSV: headless Playwright for a web page, or the bob browser pane when a
  signed-in profile is needed. One shot per view and per row's result.
- Compare behaviour (each row's result view and toast text equal the census) and looks (each view against its frame:
  figma `dom-parity.md` section 7 for boxes within 1 px, or the bar from rule 3).
- Write `live-check.csv`: `id, expected, got, PASS|FAIL, shot, time`, with the live URL and the shipped sha on top.
  Mask names in any shot that leaves the Mac.

## Time sinks seen (minutes from the run logs)

| Sink | Lost | Fix |
|---|---|---|
| The last SSIM points on phone-width pages | about 150 min | set the bar first (rule 3); editable fades; `cutgrow.py`, `retime.py` |
| Captures that did not repeat | about 55 min | frozen clock and animations, 2 byte-equal shots |
| Census missed 8 screens | about 25 min | the step 2 diffs |
| A NODE hyperlink rolled back the loader | 15-20 min | node-id URLs |
| Waiting for a peer's write slot | about 3.5 h wall clock | annotate a clone on your own page; check the peer is alive |
| One `createVector` per node | 65.5 s a call | `createNodeFromSvg` per layer |
| Test keys typed into a saved draft | about 2 min to restore, and a risk of a send | the 4 driving guards in step 3 |
| A relaunch reopened full screen on the built-in display | 16 s of the person's focus | edit the saved window state with the app quit |
| Annotations spread back in | 1 failed call (esh-02) | set each node once from a map |
| A file that refused use_figma | a new file and its link | step 4, "Page" |

## Proof files (one folder per run)

`census.csv`, `census-diff.md`, shots, `flows.json`, `calls.log`, `read-*.json`, `check.json`, the map shot, the test
output, `live-check.csv`, and the Figma link in a README.

## Related

- figma skill: `references/dom-parity.md` (live app to frames; prototype section 3; leak scan section 5; the reverse,
  section 7), `union-frames.md`, `video-frames.md`, `fast-build.md`, `app-from-frame.md`; SKILL.md "Limits" and
  "Prototypes".
- bob: `references/ui-proof.md` (AX reads and presses on a SwiftUI app with no window on screen),
  `references/shared-chrome.md`.
- alpha skill: SKILL.md "Clone an app's UX into the dashboard" (dashboard notes).
