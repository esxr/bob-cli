# clone-ux in parallel: one capture session, N rebuild sessions

Use when a clone-ux run has more than about 20 frames (views x widths), or when the owner says "parallelize",
"several sessions", "one captures and the others rebuild", or "rebuild only from Figma components". The owner's order
(24 Nov 2026, "Bob: Clone Chatgpt"): one session clones the app and pastes the screenshots into Figma, and other
sessions remake each frame only from Figma components at SSIM 0.998, in parallel. Read `clone-ux.md` first: its rules
1-6 hold for every session here.

## Roles

| Session | Count | Owns | Never |
|---|---|---|---|
| Spawner (the one that ran `/clone-ux`) | 1 | the bar, the goals, `bob spawn`, the queue's health, the end report | builds frames itself |
| Capture | 1 | steps 1-3 (census, diffs, driving the app, shots), page "<App> shots", later steps 4-5 (map, read-back) | edits the rebuild or components pages |
| Rebuilder `R1`..`Rn` | 2-4 to start | one claimed frame or component at a time, on pages "<App> rebuild" and "<App> components" | touches the app being copied; edits a node it did not claim |

Only the capture session drives the app, so focus and "nothing leaves the Mac" stay one session's job. Rebuilders
read shots from disk and Figma only.

## The queue

`scripts/clone_ux/queue.py` keeps one JSON file in the run's proofs folder (`proofs/queue.json`). Every change takes
an exclusive flock, so 5 sessions can claim at once and no item gets two owners (tested 24 Nov 2026: 3 claims at the
same instant got 3 different items; a 4th got exit 1). Keys: `<view>@<width>` for a frame, `comp:<name>` for a
shared component.

```
Q=proofs/queue.json; S=~/.claude/skills/bob/scripts/clone_ux/queue.py
$S init $Q --items frames.txt --state wait --bar 0.998   # spawner: every frame key from the census
$S ready $Q home@1920                             # capture: the shot frame is on the shots page
$S add  $Q comp:sidebar                           # rebuilder: a new shared component, ready to claim
$S claim $Q --who R2                              # rebuilder: prints the key, exit 1 when none is ready
$S done $Q home@1920 --who R2 --ssim 0.9986 --node 812:44   # refused (exit 3) under the bar or by a non-owner
$S fail $Q home@1920 --who R2 --note "blur on the sidebar; tried 3 ways"   # back to ready, note kept
$S reopen $Q home@1920 settings@768 --note "comp:sidebar changed"
$S hold $Q pets@1024 --note "pet art waits for the owner"   # spawner: ready -> wait; claimed or done: exit 3
$S stale $Q --minutes 90                          # spawner, hourly: claims of dead workers go back
$S status $Q
```

A worker on a long claim (a component set) runs `$S touch $Q --who R2` at least every 60 min, or `stale` hands its
work to another worker. A frame is `done` only through `queue.py done` with the SSIM number from the read below. A worker that ends early
runs `release`.

## Figma layout contract (names never change)

- File: one file all sessions can edit. Each rebuilder gets its own Figma account where possible (the MCP servers
  `figma-admin`, `figma-alpha`, `figma-eta` are three seats), because a seat allows about 200 use_figma calls a
  day and 10 a minute (figma SKILL.md "Limits"), and N sessions on one seat share that. Give each account edit access
  first; name the server in each rebuilder's goal.
- Page "<App> shots" (capture): one frame per `<view>@<width>`, size = the window in points, the PNG as an image
  fill at scale 1, locked. Grid: a column per view in census order, a row per width, 200 px gaps. The PNG also stays
  on disk at `proofs/shots/<view>@<width>.png`, which the SSIM read packs.
- Page "<App> components" (rebuilders): every component and component set. One `comp:<name>` key per component.
- Page "<App> rebuild" (rebuilders): one frame per key, the same name and the same x, y as its shot frame, so
  `get_screenshot` of both pages lines up.
- Every node a worker's loader makes carries the worker's prefix (`R2 · `). A loader removes only nodes with its own
  prefix before a rebuild: never a prefix sweep over the page.

## The components rule

"Only from Figma components" means: every visible node in a rebuild frame is an INSTANCE of a component on the
components page, or a plain layout FRAME (no fill, stroke, effect or text) that holds instances. No loose text, no
loose vector, no image fill of the shot. No traced picture either: a vector with one fill per colour region passes the script but
is not a part anyone can edit, so it is allowed only for icons, logos, avatars and glyph masks. Boxes, rows, buttons,
inputs and dividers are real frames and rectangles (fill, radius, stroke, padding) with auto layout where the app
uses flex. A part that can't reach the bar that way goes in `proofs/rebuild/<worker>/limits.md` with its SSIM. `scripts/clone_ux/components_only.js` (read-only use_figma call) prints
`name|instances|loose|foreign|ids` per frame and a `TOTAL` line; the bar is `loose = 0` and `foreign = 0`. Run it on
a frame before `queue.py done`, and on the whole page at the end.

Shared parts (sidebar, composer, top bar, menus, buttons, list rows, icons) go in first. Order of work:

1. First hour: R1 builds the shared components from the most-used parts in the census (`comp:` keys), while R2..Rn
   take frames whose parts already exist or build a part they need under a new `comp:` key (`add`, then `claim`).
2. To change a component someone else made: `claim` its `comp:` key, change it, `done` it, then `reopen` every done
   frame that uses it (read the instances with `getInstancesAsync()`), because its SSIM may have moved.
3. A width variant is a component property or a variant (`width=1920|1440|...`), not a copy.

## Capture checks (24 Nov 2026, ChatGPT run)

- Shoot by window id only (CGWindowListCreateImage with the window's id): a screen-region shot drew another app's
  window over the home shot.
- One file per row: `stat -f %l` is 1 for every shot. A hard link or a copy of another row's shot hides a state that
  was never reached (305 of 493 shots were one home image).
- Each shot's size equals the window's: a 979x484 file among 1920x950 ones is a crop or a scale error.
- Before `ready`, check the view changed (route or title) from the step before.
- Save a DOM snapshot (CDP DOMSnapshot) with every shot, in the same still moment, to
  `app/snap/states/<key>@<width>.json`: rebuilders place parts from it, and a live app changes (on 24 Nov a new
  sidebar row moved every row below it 41 px between two capture passes).
- Hold the page's clocks for the 2 equal shots, not only CSS animations: swap `requestAnimationFrame`, `setTimeout`
  and their cancel calls for queueing versions, pause videos at frame 0, and give the held callbacks back after the
  shot. A looping video, a canvas rAF loop and a setTimeout sprite kept 4 ChatGPT views from ever being byte-equal.
  A helper that awaits a frame while frozen calls the saved real rAF, or the CDP call hangs.
- Undo a toggle by pressing its opposite label (Hide/Show, Collapse/Expand, Open/Close, Pin/Unpin). After a view
  reads dirty, repair it (close, go home, press flipped labels, diff with the base) or stop the run: on 24 Nov a
  "Hide sidebar" left 9 later views shot without a sidebar, over 3 shots rebuilders used.
- Never write over a shot whose frame is on its way to Figma, in any status: a later run takes its base into a
  separate file. That covers every file of the frame (PNG, DOM JSON, HTML snapshot, mask record): on 24 Nov a control
  run's bases rewrote the HTML snapshots of 38 of 55 views at 1920, and a rebuilder read a 155 px shift. Bases write
  under `live_<key>`, retakes only under `retake/` folders, and a change to a frame PNG or mask goes to the spawner
  first, with its keys. Stop a run by its pid: a `ps -o comm=` name match missed Homebrew Python, and the run
  rewrote 5 frames.
- Mask a WEBVIEW's box (it is not in the DOM snapshot), any text inside an element whose class names an avatar, and
  any fixed label with a filled part that is not a number ("Delete {siteTitle}?"). Mask an empty field whose
  placeholder names the person or a home folder: a placeholder is an attribute, not a text node, and on 24 Nov the
  Worktrees root field showed the home path (with the username) in 6 frames, 5 of them already in Figma. A parent box under 3 px hides its
  children only when it clips (overflow not visible, or an inset clip-path): Radix dialogs and the search palette sit
  in a 0-height portal root that does not clip, and a rule that skipped them left names and chat titles in 13
  frames already in Figma. A text that matches an app string can still be the person's: mask an option or menu
  item whose `data-value` is an item id (a `g-p-` project id, a UUID) whatever its words, mask all text of a page
  editor (role=textbox or contenteditable; not the chat composer, not its placeholder), and when an opaque menu
  covers the centre of personal text, mask the part that shows beside it (24 Nov: project names, page words and part
  of a file name passed the attribute scan and reached 10 frames already in Figma; a review sheet found them). Only a
  fully opaque box (background alpha 1, opacity 1) hides text: white file names showed through a toolbar at alpha 0.96.
  A string masked once in a frame is masked in every place, when its only claim to be app text is a join of app words
  (a skill name in a dialog heading, masked in the list behind it). A pressed control that picks "the first item" of a
  list sorted by last opened hits a different item at each width: pick it by its text hash instead. After a
  mask rule changes, dry-run it over every frame on the page and list the frames whose boxes moved, by box shape
  only (a new label on the same box is not a change). Keep the raw shot's sha in each mask record, and fail a frame whose mask source differs from
  the shot on disk.
- When a ruling takes a subject off the build (on 24 Nov the pet characters waited for the owner), find every frame
  that shows it from the saved DOM snapshots, not from frame names: search each `app/snap/states/*.json` for the
  asset's URL (`-spritesheet-` there). Of 1574 snapshots, 8 held one: the 5 states of the pets page and 3 states of a
  settings-menu button that opens it, under another view's key. Add such a frame as `wait` and never `ready`; for one
  already ready, the spawner runs `queue.py hold`.
- Upload: up to 60 node ids per `upload_assets` call; POST each file multipart, check the returned imageHash against
  the file's SHA-1, then one `use_figma` call reads each fill back and locks the frame. That same call can make the
  empty frames of the next batch, so 60 frames cost 1 `use_figma` call and 1 upload. Submit URLs go to
  `curl -K -` on stdin, never argv or disk. Wiki note a45528bd.

## Scoring a frame

Use the figma skill's `scripts/ssim_read.js`: export the rebuild frame and compare it with the shot's gray bytes
(packed from `proofs/shots/<key>.png` with `pack.py`), at the shot's scale. Record the frame's mean SSIM and its
lowest 400 px tile. `done` takes the mean, and only after `components_only.js` passes for that frame. A frame stuck
under the bar after 3 tries: `fail` it with the tile and the cause (figma SKILL.md "a frame is stuck under 0.998"
tips: blur, grain, see-through fills), then claim the next.

Rebuild faults that cost a day in the ChatGPT run (24 Nov 2026, "ChatGPT: Rebuild R1"):

- Export each picture part (an image-fill instance) once at scale 0.05 before you export the frame. The first frame
  export can draw a picture blank, and the score then falls by 0.01 or more.
- A local check that pastes the shot's own text into each run box cannot see text-run faults (a narrow run, a run
  under a popover, a run past its scroll clip, a duplicate run). Read a diff map in Figma (gray difference over 20,
  in 8 px cells, joined into boxes) to find them.
- Read each svg's class: Tailwind 4 sets the CSS `scale` and `rotate` properties, which the DOM's transform field
  misses. `-scale-x-100` (459 ChatGPT frames) needs a mirrored icon component. Decode an `<img>` whose src is
  `data:image/svg+xml` and draw it as an icon; change a one-grey fill to white when your icons are white with a
  fitted opacity. Wiki notes b83dc9d9 and f85863ca.
- Before a local SSIM sim picks the frames to build, score the plans of frames already built and compare each with
  its Figma read, region by region. A near-zero gap can be two errors that cancel: in the ChatGPT run (24 Nov 2026,
  R3) the sim pasted the shot under each icon (reads high) and ignored the plan's icon transform and colour (the top
  bar's mirrored arrow; reads low). Paint each icon from its SVG with the plan's transform and colour override; for a
  component with no SVG (pictures, large art), paint Figma's own `exportAsync` SVG or PNG of it; round only the
  shot's gray, as the plugin read does (rounding both sides reads about 0.00005 high). Then set the build line to the
  bar plus the largest gap plus a margin (R3: 0.998 + 0.00024 + 0.00016 = 0.9984). Wiki notes 9a39ef49, e63e8e5e.

## Spawning

1. Settle the bar (clone-ux rule 3) and list the frame keys (`views x widths`) from the census.
2. Write one goal per role with `/create-goal` (`verify_goal.py` PASS): the capture goal (steps 1-3, the shots page,
   `queue.py ready` per shot, then steps 4-5 on the rebuild frames when the queue is done) and one rebuilder goal
   whose Done line is "`queue.py status` shows 0 ready and 0 claimed, every done SSIM ≥ the bar, and
   `components_only.js` TOTAL PASS". Rebuilders share one goal file; each gets its name (`--who`) and Figma server
   in a first message.
3. `bob spawn "<group>" "<App>: Rebuild R<k>" --goal GOAL-rebuild.md --cwd <run dir> --reports-to "<spawner>"`, one
   at a time (the RAM gate waits by itself). Start 2-4; add one while `ready > 3 x N` for 30 min and RAM allows.
4. When a run already has one session doing everything, that session becomes the capture session: send it the
   layout contract and the queue path, and spawn only the rebuilders.

## The spawner's hour

`queue.py stale --minutes 90`, `queue.py status`, `bob roster --json` for each worker, and a whip tick on false
claims (a `done` whose frame fails `components_only.js` or reads under the bar is `reopen`ed with the reason).
Retire each rebuilder when `claim` returns exit 1 twice 10 min apart and nothing is claimed. The run is done when
the queue is all done, `components_only.js` passes on the rebuild page, and the capture session's `check.py`
(clone-ux step 5) exits 0 on the map built on the rebuild frames.
