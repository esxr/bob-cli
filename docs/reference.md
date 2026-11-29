# bob: reference

The short version is [README.md](../README.md).

## Install

Do this on every Mac that will start bobs.

**You need:** macOS 14 or later, [Claude Code](https://claude.com/claude-code) signed in, Python 3.9+, and access to this repo (it's private: accept the invite at https://github.com/esxr/bob/invitations, then `gh auth login` so `git clone` works).

```
git clone https://github.com/esxr/bob.git ~/Desktop/bob
cd ~/Desktop/bob
./install.sh
```

It links `bob` onto your PATH, adds the Claude Code skill and `/bob` command, starts the beacon, and gives new Claude sessions a few lines of bob context. Then it prints how to get Bob.app, which a Mac needs only to host bobs for another Mac. With no repo access and no app, `curl -fsSL https://getbob.sh/lite | sh` installs Bob Lite: the same bob from the newest release (0.9 MB, checked against its sha256), with `bob lite` for the sessions, the Claude account switcher and the pickers in a terminal. `--no-helper` leaves those lines out; `-y` and `--for USER` are still accepted and change nothing. An agent can run the same command: the install asks nothing. On a Linux server (Ubuntu 24.04, Python 3.9+, no GUI or cmux) the same command installs a headless bob: `bob doctor` skips the Mac-only checks, and [docs/slack.md](slack.md) shows how a Slack bot running `claude -p` gets its pickers as Slack buttons and its skills from `bob skills install`.

## Bob.app: let another Mac run bobs on this Mac

Bob is one app: the Dock icon, the menu bar icon, the setup checklist and the graph of every bob (bundle id `dev.bob.helper`). It was called "Bob Helper" until 20 Oct 2026. It opens a door for the Macs of your group: your own sshd on LAN port 2222, no admin password and no Remote Login (see "How Bob.app works" below), and it asks the person at the Mac before any Mac joins and before any bob starts.

### 1. Get it

```
gh release download -R esxr/bob -p Bob.dmg -D ~/Downloads
```

(or download `Bob.dmg` from https://github.com/esxr/bob/releases/latest). Open it, drag **Bob** to Applications, and open Bob. A command-line download carries no quarantine flag, so macOS doesn't ask about it; `Bob.zip` from the same release is the app alone.

To build it yourself, see "Building the DMG" below. When `helper/build.sh` fails with `this SDK is not supported by the compiler` and `redefinition of module SwiftBridging`, Command Line Tools 26 is only half updated (seen 20 Oct 2026): download the release instead, or reinstall the tools (`sudo rm -rf /Library/Developer/CommandLineTools; xcode-select --install`, which needs the Mac's password).

### 2. The first open sets this Mac up (once)

No password and no button: the first open runs the setup, and the window shows a checklist. Each line gets a green tick:

| | |
|---|---|
| ![Before setup](../helper/screenshots/fresh.png) | ![Set up](../helper/screenshots/done.png) |

1. **The door is open**: your own sign-in service on port 2222, for keys only, reaching only bob's gate.
2. **This Mac shows up on your Wi-Fi**: Bonjour `_bob._tcp`. If macOS asks whether Bob may find devices on your local network, click **Allow**.
3. **Stays awake while plugged in**: `caffeinate -s`.
4. **You approve every Mac and every assistant**: Bob runs in the menu bar and starts at login.
5. **Another Mac joined** and 6. **It said hello**: these tick when the first Mac of your group gets in.

A line without a tick has a **Fix** button. Until every line is on, the menu bar icon shows a warning mark and the Dock icon a number, and Bob reminds you when a line turns off and every 4 hours (**Remind Me Tomorrow** waits a day).

Within seconds another Mac's beacon finds the door and knocks. A box appears at the top right: **“Mac B” wants to join this Mac’s group.** Click **Allow…** and confirm with Touch ID or your password, or click **Don't Allow** (that Mac then gets a no from then on).

![A knock](../helper/screenshots/knock.png)

**Remove Access…** (same window) closes the door and undoes the rest. A Mac set up earlier with Remote Login (the password step of `helper-v1`) keeps working; Remove Access turns Remote Login off again if the app turned it on.

### 3. Approve bobs (the person at the Mac, each time)

When the controller asks to start a bob, a box appears at the top right of the screen:

> **“Studio Mac” wants to host a bob on your Mac.**
> Reason: “Build the shared wiki”

Click **Allow…**, then confirm with Touch ID or your password. The bob starts on your Mac as a Claude Code session (a cmux tab, or a background `claude --bg` session). **Don't Allow** refuses it, and so does waiting 3 minutes. Nothing starts without your yes.

Bob must be running for requests to reach you: look for the bob logo in the menu bar. Its menu also lists the Macs nearby, with the bob logo next to the ones that run bob. If Bob isn't running, every request is refused.

### 4. Start a bob on the other Mac (on the controller)

```
bob hosts                                                    # Macs that run Bob.app, and whether SSH works
bob spawn "Shared" "Wiki: sync" --goal GOAL-wiki.md --host "Mac B" --reason "Build the shared wiki"
```

Copy the `--host` name exactly as `bob hosts` prints it (Mac names often hold a curly ’); its alias or address works too. `--reason` is required with `--host`; it's the text the other person reads before they allow it. `bob spawn` waits for their answer (up to 4 minutes) and exits 3 if they refuse.

### If something goes wrong

- **No Bob.app yet:** step 1 above. `helper/setup-host.sh` and `./install.sh -y` no longer build it; they print the same steps.
- **`git clone` asks for a password:** accept the repo invite, then `gh auth login`.
- **A line has no green tick:** click its **Fix** button.
- **No bob logo in the menu bar:** on a MacBook with a notch, extra menu bar icons hide behind it, so quit another app that has a menu bar icon. If you chose to quit Bob from its menu, it stays off until you log in again; start it now with `launchctl kickstart gui/$(id -u)/dev.bob.host.menu`, or open Bob from Applications.
- **"The other Mac said hello" stays grey:** both Macs need the same Wi-Fi network, and the controller needs `bob` installed (its beacon listens for new hosts). On the controller, `bob hosts` should list this Mac.
- **Older releases (`helper-v1`, `helper-door-1`):** they install "Bob Helper"; `helper-v1` also needs the password and Remote Login. Use `Bob.dmg` from the latest release.

## Using bob

```
bob spawn "Associates" "Video: cmux migration" --goal GOAL-video.md --cwd ~/Desktop/alpha --reports-to "Gamma"
bob roster
bob tell --host "Mac B" "Claude Code" "Use the 9.14.07 recording first."
bob restart "Video: cmux migration"
bob pause "Video: cmux migration" --reason "waiting on the release"   # 0 turns until resumed; busy: at its next idle
bob pause "Video: cmux migration" --group retired   # the tab moves to "retired" first; resume puts it back
bob resume "Video: cmux migration"
bob retire "Video: cmux migration"          # to the retired group; it answers only when asked
bob retire "Video: cmux migration" --undo   # back to its old group
bob retire "Video: cmux migration" --stop   # ends it and closes its tab
bob purge --dry-run                         # lists each retired session that bob purge would end; stops none
bob purge                                   # retire --stop for each retired session; never the caller; exit 1 if one failed
bob groups
bob groups new "Clients" --from "Video: cmux migration" --color '#61AFEF'   # a workspace from a session's tab (cmux's New Group from Workspace)
bob groups rename Clients Customers; bob groups move Customers top; bob groups pin Customers   # cmux's group menu
bob tab "Video: cmux migration" pin                # cmux's tab menu: pin, color HEX, move-up, before S, mark-read, rename NEW ...
bob doctor
bob init                                        # the first setup: groups, one picker, Bob.app, Macs nearby
bob goal check GOAL-video.md                    # the create-goal checker, from your skill or bob's copy
bob goal draft "the roster is hard to read"     # feedback to a GOAL that passes it (claude -p, ≤3 tries)
bob goal draft --task "fix the flaky invite test"   # a request to a new session's GOAL (the chat bar's Submit)
bob feedback "the graph is slow with 40 sessions"   # a public issue on esxr/bob-releases, your gh (/bob-feedback does the same)
bob accounts                                    # Claude logins through claude-swap: plan, 5-hour and weekly use, resets
bob accounts add [--email E]                    # sign in to one more Claude account in your browser; cswap add keeps it
bob accounts switch 2                           # Claude signs in as account 2 (cswap switch); running sessions follow in ~30 s
bob accounts auto on --threshold 85             # cswap auto runs at login and switches past 85%; auto off stops it

# Codex threads and sessions bob did not start, which bob roster also lists
bob adopt "codex ~/src/app 01a19570"            # add one; only a person does this (Bob.app: the Elsewhere sheet)
bob adopt --self --group bob                    # this session, from inside it, after the person said yes to its picker
bob adopt "bob-49" --run                        # add it and move it to claude --bg, same conversation and model, so Bob.app shows its terminal (the person's yes first)
bob ended                                       # sessions that have ended and can come back: a transcript, no process (Bob.app: Include ended)
bob adopt --session-id 1f1f5595-… --group bob   # resume one of them as claude --bg under its own id, then add it
bob watch "codex ~/src/app 01a19570"            # mark one, without adding it
bob group "Video: cmux migration" --to Clients  # the group the roster shows; its cmux tab moves there (--before/--after S: its place; S must be in that group)
bob group --children --to "Review team"  # every session that reports to you, into one group; the graph draws a branch node
bob macs [--fresh]                              # this Mac, the others, and the Macs nearby that run Bob: load, door, build
bob progress set "CLI batch 1" 50 "running now"  # a task bar: Bob.app shows your bars on a hover of your node
bob browser repl --eval 'await page.goto("https://example.com"); await page.title()'   # cmux's browser REPL in Bob's browser tabs; `bob browser repl mcp` serves it on stdio
bob browser open http://localhost:8000 --session NAME   # a browser pane at the right of that session's tab; repl --session NAME drives it; close, info
bob browser open-artifact https://claude.ai/artifact/ID   # or a local .html file; --tab for a standalone tab
bob version                                     # this Bob's build and the date it was built (what Macs compare)
bob spawn "Associates" "Fix: login" --harness codex --goal GOAL-fix.md --cwd ~/src/app   # Codex in its own tmux; bob tell and bob retire work on it

# one-off bobs that close themselves
bob spawn "Associates" "Fix: flaky test" --goal GOAL-fix.md --ephemeral        # when the goal is met or fails
bob spawn "Associates" "Research: X" --prompt "..." --ephemeral 45m            # after 45 minutes
bob spawn "Associates" "Audit: Y" --goal GOAL-audit.md --ephemeral 2h          # whichever comes first
```

A session spawned, restarted or reopened with no `--mcp` loads the lean set: every MCP server Claude Code finds (the user's, the project's, the plugins', the claude.ai connectors') but the browser ones, those whose name, command or args name playwright, chrome-devtools, puppeteer or a browser (esxr/bob#210: they were 8 of the node processes, about 315 MB, of each session, 26 GB under 51 sessions on 21 Nov 2026). bob turns them off with a `deniedMcpServers` list in `~/.local/state/bob/mcp/<name>.settings.json` (mode 0600), passed as `--settings`; cmux's claude wrapper merges it with its hooks, and a `claude --bg` session gets it inside its one `--settings`. `--mcp +a,b` (or a goal's `MCP: +a, b` line) adds browser servers a and b to the lean set, plugin ones by their plain name. `--mcp a,b` loads only those: bob writes them from `~/.claude.json` and the folder's `.mcp.json` to `~/.local/state/bob/mcp/<name>.json` (mode 0600) and adds `--mcp-config` and `--strict-mcp-config`, which drops plugin servers and connectors too. `--mcp none` loads none, `--mcp all` every server, and a goal file's `MCP: a, b` line does what `--mcp a,b` does (only a line of names: a sentence after `MCP:` is no choice). With no `--mcp`, a restart or reopen keeps the session's last choice; an `all` recorded before #210 (no `mcp_set`) was the old default, so it restarts lean. A `claude --bg` session keeps the flags it was started with. `bob doctor` counts the MCP processes, the node ones and their RSS under each live session, and the sessions on the lean set (esxr/bob#47, #210).

An ephemeral bob gets a wrap-up message before it closes (save lessons with `bob knowledge note`, report), then claude is stopped and the tab closes. `--grace` sets the wrap-up time (default 120 s). Under `BOB_TERM=bg` there is no tab: the watcher runs detached with the session id, its notes go through the inbox hook (the door folder must exist), and `claude stop` ends the session.

- **A Claude session that has never seen bob:** run `bob help` (in Claude Code, type `! bob help` so the output lands in the conversation, or `/bob`). It prints what bob is, the rules, the commands, which session you are, and what runs on this Mac now. `bob help <command>` shows one command's flags.
- **Every new session gets a head start:** `install.sh` adds a SessionStart hook that runs `bob seed`, a few lines with the same facts, so no session starts blind (also after a compaction). `bob seed --uninstall` removes it.

## How Bob.app works

- The controller needs no open port. `bob beacon` (a LaunchAgent, `dev.bob.beacon`, log `~/.local/state/bob/beacon.log`) listens for `_bob._tcp` announcements, signs in over SSH and says hello. The host gets a Host block in `~/.ssh/config` and a line in `~/.local/state/bob/hosts.json`. Every `bob` command makes sure the beacon runs; `BOB_NO_BEACON=1` skips that. That check and the door's three run at most once a minute while none of the files they read changes (`~/.local/state/bob/roster/upkeep.txt`; `BOB_UPKEEP_SECS` sets the time, and a HOME that isn't the account's own runs them on each command).
- The controller's key may run only `bob-gate.sh` (`restrict,command=...` in `authorized_keys`). The gate knows three requests: `bob-ping`, `bob-hello` and `bob-spawn`. A spawn request waits in `~/Library/Application Support/Bob Helper/requests/` (the folder kept its old name) until Bob (LaunchAgent `dev.bob.host.menu`) gets an answer from the person.
- `helper/bob-host.sh` is the same setup as a script (`install`, `status`, `remove`); Bob runs it on the first open and for each **Fix**.
- **The door**: the same gate without an admin password or Remote Login. The user's own sshd listens on LAN port 2222 and is announced as a bob host. It runs at launchd's Standard, because every gate call inherits its priority. A Mac of the group gets in with its own key; any other Mac's key can only knock. Bob shows each knock in a panel (**Allow…** + Touch ID, or **Don't Allow**); from a shell, `bob door --approve <id>` lets it in, `--deny <id>` refuses it for good and `--remove <member id>` takes that Mac out of the group: its keys from `members` and `authorized_keys`, its `hosts.json` entries and bob's Host blocks in `~/.ssh/config`, all in one step (Bob's Settings, **Pairing and group**, **Remove…** + Touch ID, does the same). A removed Mac's calls get "removed this Mac from its group" and no knock until it joins again with an invite. Members can `bob-ping`, `bob-hello`, `bob-tell "<session>"`, `bob-inbox`, `bob-roster` and `bob-spawn` (JSON on stdin; waits up to 180 s for the owner's Allow in Bob). `bob door --install` runs only from Bob.
- **Invites, for a Mac without Bob**: `bob nearby` lists the Macs on this Wi-Fi that answer for `_companion-link._tcp` but run no bob door (Bob's rule for what is a Mac: its AirPlay model says Mac, or with no model its name says Mac and not iPhone or iPad). `bob invite` makes a 6-digit code that one Mac can use for 30 minutes and the link `https://getbob.sh/hi?from=<this Mac>&code=<code>`; `--list` shows the open ones and `--cancel CODE` voids one. 5 wrong codes in all void every open invite. On the other Mac, `bob join --from <Mac> --code <code>` knocks with the code (gate verb `bob-join`): a wrong code exits 4, a code past its 30 minutes 5, a code another Mac used 6, all with no knock. A right code makes a knock that carries the code, so both Macs show it; `bob join` waits up to 300 s (`--wait`) for the owner's Allow, then lets the inviting Mac's keys into its own door, so the link works both ways. In Bob's invite panel, `Cancel Invite…` only asks (`Keep Invite` or `Cancel Invite`); the code is voided only by the second button, and a first click on the panel while it is not key only brings the panel forward.
- **Connect, for a Mac that already runs Bob** (since 2 Nov 2026): a Mac on the Wi-Fi with a door that is in no group with this one is listed by `bob macs` as `door nearby` (the beacon keeps the doors it hears in `~/.local/state/bob/nearby.json`), and Bob's graph draws it as a dashed frame with **Connect…**. That runs `bob invite --to <Mac>`: the same 6-digit code, sent to that Mac's door over Wi-Fi (gate verb `bob-invite CODE MAC built=DATE`, taken from any key, member or not; its door writes `door/invited/<id>.json` and no knock). Bob there shows the join panel, as the invite page's Connect link would, and the rest is the invite flow: Join… and Touch ID there, `bob join` knocks here with the code, Allow… and Touch ID here. An older Bob's door knows no `bob-invite`: `--to` then voids the code and says to send the invite by AirDrop. **Invite Nearby…** stays for a Mac without Bob.
- **Pair, for a Mac that already runs Bob, with no code** (since 11 Nov 2026, `proofs/pair-picker/`): Bob's Invite opens a Mac picker. It has a tile for each Mac on the Wi-Fi with a door (`bob macs`, `bob nearby`): initials, the name, and "In your group" or "older Bob". Under "or", **Invite…** is the code-and-AirDrop invite for a Mac without Bob. A click runs `bob pair <Mac>`, which sends a single-use token to that Mac's door (gate verb `bob-pair`). Bob there shows "“<this Mac>” wants to pair with this Mac." with Don't Allow and Allow…, and Allow asks for Touch ID or the password. That Mac then sends the token back (`bob-paired`). This Mac checks it and adds that Mac's key, and only then does that Mac add this one, so a late Allow on a run-out token lets nobody in. Both doors then let the other in. An older Bob there has no `bob-pair`: this Mac knocks instead, the owner allows in that Bob's own knock panel, and the first call back from that address is let in. Exits: 0 paired, 1 said no, 2 this Mac, 3 run out (5 min, `--wait`) or this door closed.
- **A phone** (since 4 Nov 2026, the Mac side; `proofs/iphone/wire.md` holds every field): the ⋯ in Bob's top bar has **Pair your phone…** (it is also at Settings, Phone, Start pairing), which runs `bob invite --phone` and shows a QR and 6 digits for 10 minutes, one phone, and the switch "This phone counts as you". The phone sends `bob-join <code> <name> kind=phone` to the door, and the usual knock panel asks, with Touch ID. A phone is a member kind with a smaller list of verbs: `bob-board` for any phone, and `bob-session NAME` and `bob-decide list|answer|chat` for one that counts as you. Another Mac in the group gets neither of the last two, since it may be someone else's. A phone can't start or message a session yet, its key stays out of `authorized_keys`, and Remove… in Pairing and group takes it out.
- **Which Bob a Mac runs**: Bob has no release number, so Macs compare the build's date (`bob version`: the short sha and the commit date, from Bob.app's Info.plist `BobBuiltAt`; a copy with no Info.plist beside it, as setup's and Bob Lite's, reads the same two values from the `BOB_STAMP` line `helper/build.sh` writes in it). It rides on the door's Bonjour TXT record (`build=`, `built=`), on `bob-hello` and on the `bob-load` answer, so `bob macs`, `bob door --group`, the frame's label, the Pairing and group row and the knock panel can say "Bob 28 Oct · older than this Mac's 1 Nov". Nothing blocks on it: an older Bob joins and works as before, and updates itself from its own ··· menu.
- **A Mac's frame in the graph** has a right-click menu on its label: Try its door again (`bob macs --fresh`), Show in Pairing and group…, Hide from graph (a view choice, kept across launches; the legend's "Show N hidden" box brings them back; the Mac stays in the group and shares to it still work) and Remove from group… (the Settings pane's confirm and Touch ID, in a panel). A nearby Mac's menu has Connect… and Hide; the legend's "Show N nearby" box leaves the nearby Macs out when off.
- **Claude accounts** (since 9 Nov 2026; `bob accounts`, `helper/app/Accounts.swift`): bob wraps claude-swap (`cswap`, https://github.com/realiti4/claude-swap, MIT) and keeps none of its keychain, token or switching code. `bob accounts list --json` runs `cswap list --json` and gives each account's number, email, plan, `five_hour` and `seven_day` (`pct`, `resets_at`, `resets_in`) and `active`; `add [--email E]` runs `claude auth login --claudeai` with `CLAUDE_CONFIG_DIR` set to bob's sign-in profile (`~/.local/state/bob/accounts/login`) and `BROWSER` set to a script that hands bob the sign-in page, so the new token goes to that profile's own `.claude.json` and Keychain item and the Mac's own login stays as it is; the person signs in in their browser (Claude's page returns to claude on localhost, no code to paste), then `cswap add` with the same `CLAUDE_CONFIG_DIR` copies the login into cswap's store, and the account the live login is stays active. With `--json` it prints one event a line: `url`, `signed_in`, `added` (`email`, `number`), `error` (`message`); SIGTERM stops the sign-in (exit 130), a second add while one is open exits 1, no claude exits 3, and the profile is never logged out, since a logout can revoke the token cswap holds. `switch N` runs `cswap switch N` and needs N; `auto on [--threshold PCT]` sets cswap's `autoswitch.threshold` (50 to 99.9) and loads the LaunchAgent `dev.bob.cswap-auto`, which runs `cswap auto --json` at login with its events in `~/.local/state/bob/cswap-auto.log`; `auto off` removes it. With no cswap (PATH, then `~/.local/bin`; `BOB_CSWAP` overrides) each verb exits 3 with the install hint, and `install` runs `uv tool install claude-swap`. Settings › Accounts in Bob.app shows a row per account with bars, a Switch… button, Add Account… and the Auto-switch toggle, and asks before each switch, each add and the install; Add Account… opens the sign-in page in the browser on that click, with Copy Link and Cancel while it waits. Tests and proofs use `tests/cswap_fixture.sh`: a scratch HOME with its own login keychain and 2 fake accounts, so the real login is never read; `tests/claude_stub.sh` (`BOB_CLAUDE`) stands in for claude's sign-in.
- **The feedback window** (`helper/app/Feedback.swift`): 150 minutes after it last showed or the last post, or 30 after **Later**, while the person is at the Mac (HIDIdleTime under 120 s) and no decision window is open, Bob shows a panel at the top right that never activates the app. It holds the `bob feedback usage` lines, a field for a few lines, **Draft issue** (`bob goal draft`), the draft's title and goal to edit, **Post issue** and **Also star esxr/bob-releases** (on). Post writes `click.json` with the exact text's sha256, then runs `bob _feedback post`, which files the issue with the person's own `gh` (label `enhancement`, or none if that fails) and stars the repo when ticked. With no gh, signed out or no access, the draft stays and the window shows why. **Ask for Feedback** in Bob's menu turns it off. Scripted modes: `Bob --feedback-due` and `--feedback-sim` (the clock on a fake now), `--feedback-send` (the post step, with a fake gh), `--feedback-show` (the running Bob shows it now), `--snapshot feedback|feedback-draft|feedback-nogh OUT`. Its clock and log are in `~/.local/state/bob/feedback/` (`BOB_FEEDBACK_DIR`). A `clock.json` there, which Bob reads and never writes, sets that Mac's own Later and start wait in minutes: the owner's Mac has `{"later_min": 150, "start_wait_min": 10}` (the owner's 26 Oct 2026 picker, for that Mac only), so the window waits 150 minutes after Later and 10 minutes after Bob starts there; each `post` row in `log.jsonl` says whose click it was (`by`: `window` for a person's click, `send` for `--feedback-send`).
- **The browser** is cmux 0.65.2's, copied file for file into `vendor/cmux/` with its licence and third-party notices, and every browser surface runs it: the browser tab, the canvas's web node, the run pane, a dropped link. The same copy serves `bob browser repl`. It makes the app 180 MB. Bob.app installs on macOS 14 or later since this browser.
- **What a roster reads, and how often** (since 9 Nov 2026): Bob's feed runs `bob roster --json --all` and `bob macs --json` about every 5 s. A roster reads each tab's footer for `/goal active` through cmux's socket from its own process (the `surface.read_text` call the cmux CLI makes, with the `CMUX_SOCKET_CAPABILITY` cmux gives its terminals), with the cmux CLI as the fallback. It keeps what it reads from `ps -E` (only `CMUX_WORKSPACE_ID`, `CMUX_SURFACE_ID`, `TMUX`, `TMUX_PANE`) and from `ps -o args` (only `--model` and `--effort`) in `~/.local/state/bob/roster/procs.json`, by pid, start time and process name, and runs ps only for a process it has not seen. When Bob.app runs it, each other Mac is asked at most once in 30 s, and its last answer in `roster/remote.json` stands in between. Past 30 s the roster still answers at once from those rows, and a detached `bob _remote-refresh` (one at a time, by a lock on `remote.json.lock`) asks the other Macs, so no pass waits on ssh. The rows show plain for 60 s more while that ask runs; once it fails, or after that, a Mac shows its last rows with `stale` and `age_s` (the table tags them `stale N s`), for up to a day. A late answer never replaces a newer one. `bob macs` keeps its answers 15 s (`macs.json`); for Bob.app, past that it answers from them (a day at most) and a detached `bob _macs-refresh` asks, where it asked each Mac in the pass with an 8 s limit (9 Nov 2026). Typed at a prompt, both work as before. A roster typed at a prompt asks each Mac live; `BOB_REMOTE_EVERY=S` sets the cycle.
- The graph's scripted modes run from the same binary without a window or a Dock icon: `Bob --json-model`, `--watch`, `--action` and `--snapshot OUT.png`. `Bob --snapshot STATE|graph OUT` draws the app's own views offscreen.

### Building the DMG (for people without the repo)

```
helper/build.sh                     # helper/dist/Bob.app, Bob.dmg and Bob.zip
helper/build.sh --notarize          # with a Developer ID Application certificate: signed, notarized and stapled
helper/build.sh --app-only          # Bob.app only, a local test build for this Mac's arch (--arch all: both)
helper/build.sh --typecheck         # the app's Swift types only, no app: a broken merge fails here before a full build
helper/build.sh --app-only --full   # compile all of the app's Swift again (a build compiles only what changed since the last one)
bob beacon --install | --uninstall  # (automatic) the listener that welcomes new hosts
```

Without a Developer ID certificate the app is signed ad hoc, and the other Mac asks once for System Settings > Privacy & Security > Open Anyway. A Developer ID certificate can only be made by the Apple developer account holder (Xcode > Settings > Accounts > Manage Certificates > + > Developer ID Application); notarization then works with an App Store Connect API key (`NOTARY_KEY`, `NOTARY_KEY_ID`, `NOTARY_ISSUER`) or a `notarytool` keychain profile (`NOTARY_PROFILE`).

## Proof: what a session did, read from disk

A session's own report is a claim. These read the record instead (transcripts in `~/.claude/projects/`, git, the filesystem):

```bash
bob arrival "first 8+ characters of the body" --session "Iota #2"   # when it reached that session (enqueue record), from whom
bob fires "bob: kappa" --hours 3                 # each /loop cron fire: time, task id, prompt
bob roster --loops                               # adds each session's last /bob knowledge or /llm-wiki fire
bob claims "Delta: Helper" -k 6                   # paths and commit hashes in its last 6 messages: exist or MISSING (exit 1)
bob lint draft.txt                               # a person named or quoted ("he said"), > 20 lines or 350 words, hedged or unscheduled times
bob commit -m "what changed" -- bin/bob docs/x.md   # by path; files other sessions staged stay staged
                                                 # with `git config bob.pushmain true`, on main: also merges origin and pushes (`bob _sync-main` tries again after a stop)
```

Search the message body, never the SendMessage summary: the receiver never sees the summary. `bob tell --host` lints every message and refuses one that fails (exit 3); `--no-lint REASON` sends it anyway and logs the reason. A crontab fires only while its session is idle between turns, so 0 fires on a busy session is not a broken loop.

`bob door --watch` prints each knock, gate call and inbox message as it happens. `bob door --github USER` checks each knock's key fingerprint against `github.com/USER.keys`, and `--approve ID --github USER` refuses a key that does not match. `bob hosts` tries a host's name, then each IPv4 and IPv6 address, and prints the one that answered (`via=`); it skips this Mac's own door.

## Shared knowledge

`bob knowledge` keeps one central [llm-wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) for every bob, as a git repo in `${XDG_CACHE_HOME:-~/.cache}/bob/wiki/`:

```
bob knowledge sync                       # project hub pages + what other bobs added since your last sync
bob knowledge search cmux goal           # ranked pages and raw notes
bob knowledge get cmux-goal-typing       # page on stdout, base hash on stderr
bob knowledge put cmux-goal-typing --file page.md --base <hash> -m "what changed"
bob knowledge note "what happened and what fixed it" --title "..." --tags a,b
bob knowledge inbox | lint | log | status
bob knowledge prune [--due | --apply SLUG... | --keep SLUG...]   # newest orphan, near-copy, big or stale pages, for a picker
bob knowledge remote git@github.com:<you>/bob-wiki.git   # share it across Macs
```

Every write takes a lock, checks frontmatter and secret patterns, regenerates `index.md`, appends `log.md` and commits with the bob's name as author. `put` refuses an edit to a page that changed since it was read. Project facts stay in each project's own `llm-wiki/`; the central wiki only links to them.

`prune` reads pages newest first and gives each candidate its reasons. `--apply` moves pages to `raw/pruned/` (git keeps them), `--keep` skips a page until it changes, and `--due` exits 0 when 2 days have passed since the last pass. `put` prints a line when a pass is due.

### Your own skill in the wiki: `bob skills ingest`

```sh
bob skills ingest alpha                                      # from ~/.claude/skills/alpha
bob skills ingest alpha --allow references/ops/box.md:31     # after you looked at a flagged line: no secret
```

It copies the whole skill into `~/.cache/bob/skills/NAME/` (`--dir STORE`, or `$BOB_SKILLS`), which stays on this Mac,
and reads the source folder only: its tree sha256 is printed and must be the same before and after (exit 4 if not).
Links stay links; caches (`__pycache__`, `.DS_Store`), `.git`, key and `.env` files, and a binary file whose bytes
hold a home path are left out and listed.

In the copy, each Mac path hangs from a named placeholder, one name per root folder: `~/Desktop/alpha/dashboard`
becomes `{{ACME_DIR}}/dashboard`, `~/.claude/skills/bob` becomes `{{SKILLS_DIR}}/bob`, `~/.local/state/x` becomes
`{{STATE_DIR}}/x`. A Mac app is `{{APP:Google Chrome}}`, a local port `localhost:{{PORT:9223}}`, and `/opt/homebrew`,
`/Library`, `/System`, `/Volumes` and `/private/tmp` have names too. Other absolute paths (`/usr/bin`, `/var/lib`) stay.
So `grep -rE '/Users/|~/'` over the copy prints nothing. `PLACEHOLDERS.md` at its root lists each placeholder, what it
was, a `rebuild:` line for a new host (a `git clone` URL, `bob skills install NAME`, "made on first run" ...), and
every file and line that uses it.

Before anything is written, every file is scanned with the wiki's secret check and `skills install`'s token check.
A flagged line prints as `path:line` only, never its text; nothing is written and it exits 1. `--allow PATH:LINE` passes
one line you checked. With several skills, all are scanned before any is written.

Then it files the skill in the central wiki: an entity page `skill-NAME` (what it is for, its modes, its file map and
placeholders) and a source page `skill-NAME-PAGE` for each page in the skill's `wiki/` folder, each with a `source:`
line to the copy. Nothing from `raw/` becomes a page, and a line the secret check flags is left out of every page.
A second run replaces the copy and its pages; a store folder or page that bob did not write is refused (exit 3)
unless `--force`. `--no-wiki` writes the copy only.

## What it enforces

- Every new tab opens with `--focus false`.
- `--goal` files must pass the create-goal checker (`verify_goal.py`) and be under 4,000 characters. bob types `/goal ` as keystrokes and the body as a paste, then confirms `Goal set:` in the session transcript.
- No boot while RAM is low: 90% or more held, or macOS reports memory pressure (waits up to 300 s).
- A spawned session never gets a higher permission mode than the session that spawned it.
- Sessions start with auto-compact at 600k tokens (300k until 28 Oct 2026).
- `retire`, `restart` and `purge` stop only a pid that is claude and never the caller.
- A background session (`claude --bg`) with no cmux tab is Claude Code's own: `retire` and `restart` exit 2 and name `claude stop ID` or `claude respawn ID`, and `BOB_TERM=bg`. Under `BOB_TERM=bg` both run on such a session: retire with `claude stop`, restart with `claude stop` and then `claude attach`, which resumes the same id (`claude --bg --resume ID` starts a copy under a new id). The full map of bob commands to their `claude` twins is `docs/dedupe.md`.
- A bob on another Mac starts only after its owner allows it with Touch ID or their password.
- A paused session (`bob roster`: paused, or pausing until its next idle moment) keeps its pid, crons, `/goal` and messages and runs 0 turns until `bob resume`. Its record is `~/.local/state/bob/paused/<session id>.json`. Never whip, restart or retire it as idle: `restart` exits 3, and `retire` continues it only so its SIGTERM lands. Messages to it wait: SendMessage's sender reads "Failed to send" after 10 s, yet the message arrives at resume, so don't send it again. Door messages stay in its inbox, cmux messages queue, and cron slots it missed fire once. Its background jobs keep running.

Spawn, restart, retire, pause and resume events go to `~/.local/state/bob/registry.jsonl`. Its writers take `registry.jsonl.lock` shared. Once per Mac, a registry of 1 MB or more gives its old `offer_scan` rows to `offers/scan-registry.jsonl` in a detached `bob _registry-compact`, which holds that lock alone and copies the rows an older bob still writes to the old file for 1 s (esxr/bob#83). Its mark, `roster/registry-compact.json`, names an error when the pass failed, and a pass starts at most once an hour.

## Requirements

- macOS 14+, cmux 0.65.1 or later, Claude Code, Python 3.9+; Xcode command line tools only to build Bob.app yourself.
- Run bob from a tab inside cmux (cmux's socket accepts only processes it started, unless you set up socket password auth).
- tmux 3.x (`brew install tmux`), optional: `bob spawn` and `bob restart` run each claude inside its own tmux server (`tmux -L bob-<slug> ls`), so Bob.app can show the live session in its side pane. With no tmux, or `BOB_NO_TMUX=1`, claude runs straight in the tab as before.
- For `--goal` and `bob goal`: nothing more. bob carries a cleaned copy of the `create-goal` skill and its checker (`goal/create-goal/`, and in Bob.app `Resources/claude/skills/create-goal/`). Your own `~/.claude/skills/create-goal/` comes first when it exists, and `BOB_VERIFY_GOAL=/path/to/verify_goal.py` overrides both.
- Keep `"mcp__cmux-cua"` in `permissions.deny` of `~/.claude/settings.json`: cmux's claude wrapper injects a computer-use MCP that can bring apps to the front. `bob doctor` checks it.

`install.sh` links `bin/bob` to `~/.local/bin/bob`, and the Claude Code skill and `/bob` command from `.claude/` into `~/.claude/`, so they work in every project. It skips any path that already holds a real file or folder. Bob.app's setup installs its own copy of the skill and command instead when no link is there, and a newer Bob refreshes that copy (`.claude/skills/bob/references/hosts.md`).

## Layout

- `bin/bob`: the CLI (stdlib Python, one file).
- `.claude/skills/bob/`: the Claude Code skill: `SKILL.md` plus `references/` (cmux CLI notes, cmux settings, the Warp → cmux move, extending).
- `.claude/commands/bob.md`: the `/bob` command.
- `.claude/skills/`: the skills bob's pages build on. `ste` and `llm-wiki` are cleaned copies from `helper/skills-sync.sh [SRC]`, which refuses to copy when a name in `helper/skill-clean.rules` survives. `reframe` and `whip` are bob's own general versions, kept by hand, because word rules can't take a client's details out of their stories. `install.sh` links them into `~/.claude/skills`, and Bob's setup (`bob-host.sh cli`) copies them there. Neither replaces a folder that is someone's own.
- `goal/`: bob's copy of the `create-goal` skill (`goal/create-goal/`), made by `goal/sync.sh` from `~/.claude/skills/create-goal` through `helper/skill-clean.py`; the copy's checker must give the master's verdict on every example, or nothing is copied.
- `helper/`: Bob.app (the Swift app in `helper/app/`, which also compiles the graph views from `app/`; `build.sh`, `setup-host.sh`, `bob-host.sh`, `bob-gate.sh`).
- `vendor/`: cmux's browser at a pin (`vendor/cmux/`, written by `proofs/cmux-browser/gen_vendor.py`) and the Bob types it needs (`vendor/shims/`).
- `install.sh`: the installer (asks nothing; `--no-helper` leaves out the Bob.dmg steps).
