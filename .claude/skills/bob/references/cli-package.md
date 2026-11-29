# The bob CLI inside Bob.app: where it goes, and how to test the copy a person gets

Written 11 Nov 2026 by the session "Bob: Lite CLI" (GOAL-bob-lite.md, proofs in `proofs/bob-lite/`). Read this before
a claim that "the bob command ships in the download", before a change to `helper/build.sh` or `helper/bob-host.sh cli`,
and before any Bob Lite work (the bob CLI with no app).

## Where the CLI goes

1. `helper/build.sh` copies `bin/bob` into `Bob.app/Contents/Resources/bob` (mode 0755). The same folder holds
   `bob-host.sh`, `bob-gate.sh` and `claude/` (the /bob skill and command, create-goal, reframe, whip, ste, llm-wiki).
2. Setup runs `Bob.app/Contents/Resources/bob-host.sh cli`. Its `find_bob` copies the bundled bob to
   `~/.local/share/bob-helper/bob` (a path with no spaces, which the door's gate needs; a newer Bob replaces a changed copy),
   and `cmd_cli` links `~/.local/bin/bob` to that copy unless a bob already runs (the repo's link, Homebrew).
3. When `cli_ready` fails, setup adds `export PATH="$HOME/.local/bin:$PATH"` to the login shell's profile (`~/.zprofile`
   for zsh, `~/.bash_profile` for bash, from `dscl . -read /Users/$USER UserShell`).
4. With `~/.claude` present, setup also runs `bob seed --install` (hooks: `bob seed`, `bob _decide hook`, `bob _inbox wait`)
   and copies the skills, marked as Bob's.

rc46 (11 Nov 2026): the bundled bob is 768,844 bytes; the DMG is 55.8 MB, Bob.app 119.6 MB on disk.

## Test the copy a person gets

Run `scripts/cli_in_dmg.sh [TAG] [OUT]` (default tag `native-v2-rc46` on esxr/bob-releases), or with a third argument
APP to test a local Bob.app. It downloads the DMG, mounts it with `-nobrowse` (no Finder window), copies Bob.app to a scratch
HOME, runs setup, then runs `bob help`, `bob roster` and `bob doctor` twice: with no Claude Code on PATH (pass A) and with
this Mac's claude binary linked into a scratch folder (pass B). Each run's exit code and first lines go to OUT.

Rules the script follows, each from a fault seen on 11 Nov 2026:

- Run everything under `env -i` with HOME, USER, LANG, TERM and an explicit PATH. Without it the real `~/.local/bin/bob`
  (a repo link) and the cmux and Claude Code variables reach the test, and the result is the repo's bob, not the bundled one.
- Run setup with a GUI app's PATH (`/usr/bin:/bin:/usr/sbin:/sbin`), as Bob.app runs it. With the scratch
  `~/.local/bin` on PATH, `cli_ready` passes at once and the profile line is never written, so the test hides a fault.
- Run each command in a new login zsh (`zsh -l -c 'bob ...'`), as a new Terminal window does: that is the only proof that
  the profile line works.
- Give the scratch HOME its own keychain (`security create-keychain`) and a closed proxy (`HTTPS_PROXY=http://127.0.0.1:9`)
  before claude runs (wiki `scratch-home-keychain`).
- `tmux` is not on a stock Mac (Homebrew only). A test or a Lite feature that needs it says so and uses its full path.

Expected exit codes: `bob help` 0, `bob roster` 0 (one header line in an empty HOME; with no cmux reachable bob runs in
bg mode), `bob doctor` 0 with Claude Code and 4 without it (a FAIL row; `bob help doctor` names both codes).

## Test a change to bin/bob inside the app

To test a branch's `bin/bob` in the app without a full build, copy a released Bob.app, replace `Contents/Resources/bob` with
`install -m 755` (the line `helper/build.sh` uses), then re-sign it ad hoc: `codesign --force --deep -s - Bob.app`, as
`build.sh` signs with no Developer ID. A changed file inside a notarized app breaks its seal: macOS kills `bob-host.sh`
with exit 137, and `codesign -v` says "a sealed resource is missing or invalid". For the same reason, a person must
never edit the bob inside Bob.app; they update Bob.

## Bob Lite (the CLI with no app)

The owner picked option A on 11 Nov 2026 (`proofs/bob-lite/plan.md`): one bob, two downloads. The Lite parts are bob
verbs, so a person with Bob.app has them too:

| Verb | What it shows | Keys |
|---|---|---|
| `bob bar` | sessions busy and idle, the Claude accounts with their use (never an email) | `a`, then the account number, switches; Esc cancels; `q` quits |
| `bob graph` | who reports to whom, with status and goal; read-only | `q` |
| `bob picker` | the waiting decision pickers; it answers them only when no Bob.app keeps the heartbeat | `1`-`9` pick, Enter sends a multi-select, `o` types Other… text, `c` chat about it, arrows or `n`/`p` next picker, `q` quits |
| `bob lite` | all three in one Python process (no tmux: a stock Mac has none) | the keys above |

Each takes `--once` (print one frame and exit; no heartbeat) and `--width`/`--height`. A live run uses the alternate
screen and cbreak mode, and gives the terminal back as it was on `q` or Ctrl-C. Its data comes from this same bob
(`roster --json` every 2 s, `accounts --json` every 60 s, in a thread), so the keys never wait on a slow call.

The Lite download:

- `helper/build.sh` makes `bob-lite.tar.gz` (one folder, `bob-lite/`: `bob`, `bob-host.sh`, `claude/`) from the built
  Bob.app's own Resources, so Lite and Full carry the same bob. It first writes `BOB_STAMP = {'build': SHA, 'built': DATE}`
  into the bundled bob (the values of Info.plist's `CFBundleVersion` and `BobBuiltAt`), so `bob version` names the build
  in a copy with no Info.plist beside it (rc46's `~/.local/share/bob-helper/bob` said "bob dev").
- `getbob.sh/lite` is `site/public/lite.txt`. It needs the Command Line Tools (python3), takes the file from the newest
  esxr/bob-releases release, stops unless its sha256 equals the asset `digest` the GitHub API lists, puts it in
  `~/.local/share/bob-lite`, and runs `bob-host.sh cli` (the same setup step as Bob.app's). Run again, it updates.
  It also writes `release.json` (the release's tag and the tarball's sha256) beside bob, and `bob doctor` there
  compares it with the newest public release (one GET, 5 s at most; `BOB_RELEASES_API` points it elsewhere): "warn
  newer release TAG" with the install line, or "release TAG is the newest". `bob-host.sh cli` points
  `~/.local/bin/bob` at its own copy, `~/.local/share/bob-helper/bob` (on Linux, the wrapper runs that copy), so a
  built bob (BOB_STAMP set) with no release.json beside it reads bob-lite's when the two files have the same bytes.
  Until then (21 Nov 2026) an install from the live line had no release row at all. Bob.app's own bob and a checkout
  have no row (esxr/bob#143, `tests/lite_release.py`, `tests/lite_release_copy.py`).
- A release must upload `bob-lite.tar.gz` as an asset, else the line stops at the download ("could not download bob-lite.tar.gz from the newest Bob release").
- Test it with `scripts/lite_install.sh TARBALL LITE_TXT [OUT]`: the real lite.txt with only its two URLs changed to
  file:// ones, in a scratch HOME under `env -i`; then the verbs, a second run, a wrong digest and no digest.

Facts it rests on:

- A picker reaches whichever process keeps `~/.local/state/bob/decide/app.json` fresh (under 10 s, `{"pid": "<str>"}`).
  A terminal process that keeps it, lists `decide_open()` and writes the `.answer` file as `door_decide` does gets real
  pickers: the hook returned `allow` with the answer 2.9 s after the key press. `bob picker` writes the answer with
  `os.link`, so when two could answer, the first answer stands. Never keep that heartbeat in the real folder while
  Bob.app runs; test with `BOB_DECIDE_DIR` in a scratch HOME.
- Prove a terminal UI with no window: `tests/run.sh` drives `bob picker` in a pty (`pty.fork`, with a thread that reads
  the output so the child never blocks), and `--once` prints a frame to compare. The prototype used a private, detached
  tmux server (`tmux -L NAME new-session -d`, `send-keys`, `capture-pane -p`).
- Test an account switch only on `tests/cswap_fixture.sh` (two fake accounts, a scratch keychain). A switch on the real
  HOME signs every session on the Mac into another account.
