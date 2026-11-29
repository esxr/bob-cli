# bob on Linux (headless)

bob runs on a Linux server with no GUI and no cmux, for an agent such as a Slack bot that runs `claude -p`
(Bob: Slack, 18 Nov 2026). What works there: the decide hook (`BOB_DECIDE=slack`, docs/slack.md), `bob slack`,
`bob skills install`, `bob progress`, `bob doctor`, the wiki commands. What needs a Mac: sessions as cmux tabs, Bob.app,
the beacon, other Macs, the browser.

## Install

`curl -fsSL https://getbob.sh/lite | sh` (site/public/lite.txt) takes bob-lite.tar.gz from the newest public release,
checks its sha256, and runs `bob-host.sh cli`. On Linux it needs Python 3.9+ (`sudo apt-get install -y python3`), and:

- `~/.local/bin/bob` is a 3-line sh wrapper (`exec python3 <bob> "$@"`), not a link. The Linux kernel keeps only 255
  bytes of a `#!` line, and bin/bob's first line is longer, so a link exits 125 with "no terminating quote in -S
  string". bob-host.sh writes the wrapper on Linux and replaces only its own wrapper or a link.
- The seed step runs `python3 <bob> seed --install`. The hooks it writes call `<python> -Sc <loader> <bob file>`,
  never the wrapper (`seed_hook` uses `which bob` only when its first line holds ` -Sc `). On Linux the loader keeps
  compiled code in `~/.cache/bob` (`BOB_CACHE`; the build line too), and there is no cmux forwarder hook and no wait
  stub: those need cmux, `/usr/bin/lockf` and macOS C (esxr/bob#145; `tests/linux_hooks.py`).
- Ubuntu 24.04's python3 is 3.12; `hook_python` and the doctor row accept 3.9+ on Linux (the Mac wants 3.13).
- `bob doctor` reads "beacon not checked" on Linux and passes; RAM comes from /proc/meminfo; `computer()` falls back
  to the host name when `scutil` is missing.
- `bob --version` is the same as `bob version`.
- Nothing updates bob on Linux by itself: run the install line again. `bob doctor` warns "newer release TAG (this
  bob is TAG)" when the newest public release is another one (the install saves `release.json` in
  `~/.local/share/bob-lite`, and the wrapper's bob-helper copy reads it while its bytes are the same; esxr/bob#143).
  Installs made before that have no release row until the line runs again.
- macOS-only commands stop with exit 2 and "bob X runs on macOS only (...)": `beacon`, `door`, `mac`, `hosts`, `nearby`
  (Bonjour, launchd, the door's sshd, the lock screen). `bob help` and `spawn --host` name the machine with `computer()`,
  never `scutil` itself, and the help page reads the beacon with `launchctl` only on macOS ("Beacon: none" on Linux;
  esxr/bob#136: on Ubuntu 24.04 those six commands died with FileNotFoundError). `tests/linux_tools.py` runs them with
  no scutil, dns-sd or lsappinfo on PATH, then again as Linux (`sys.platform` set to linux, PATH with python3, sh, ps,
  git and uname only), which catches a macOS tool behind a platform check on a Mac too.
- `upkeep()` (the beacon and door checks before each command) returns at once off macOS: from a checkout it ran
  `launchctl` and died. Tests that run bob on Linux should leave `BOB_NO_BEACON` unset, so they catch such calls.
- Claude Code's installer puts `claude` in `~/.local/bin`; the lite script looks there too before it says Claude
  Code is missing. Install Claude Code first: with no `~/.claude`, the install adds no hooks or skills.
- `CLAUDE_CONFIG_DIR` (Claude Code's own variable) moves the install: `curl -fsSL https://getbob.sh/lite |
  CLAUDE_CONFIG_DIR=/opt/agent/claude sh` puts the hooks, skills and `/bob` command there, not in `~/.claude`
  (`bob-host.sh` `cdir`, bin/bob `CLAUDE_DIR`: SETTINGS, the skills folder, doctor's skill rows; esxr/bob#144,
  `tests/claude_config_dir.py`). Session and transcript paths still read `~/.claude`.
- The release tarball is made with `tar --no-xattrs --no-mac-metadata`, so GNU tar prints no "unknown extended
  header keyword" lines.

The site root (`getbob.sh`) is static HTML on Firebase Hosting, which cannot answer curl differently from a browser, so
the install line on Linux is the `/lite` one. It was checked as is on 19 Nov 2026 (rc59; `proofs/slack/linux/public-rc59.log`):
the same ubuntu:24.04 image as below, with no file:// URLs, ran `curl -fsSL https://getbob.sh/lite | sh`, and
`bob doctor` exited 0 after Claude Code's installer. A change to `site/public/lite.txt` reaches getbob.sh only with
a site deploy (`site/deploy/build.py`, then `dist.mjs` to a preview channel, then `--release`).

## Check a checkout in Docker on this Mac

`scripts/linux_docker.sh CHECKOUT OUT_DIR [STEPS]` builds the Lite bundle from the checkout, swaps the lite script's
two URLs for file:// ones, and runs it in ubuntu:24.04 (user grace, no cmux, no DISPLAY): once with no `~/.claude`,
once with it, each with `bob --version` and `bob doctor`; STEPS adds shell lines to the second run, with the checkout at
`/src` (read-only). Example, the Slack and skills tests on Ubuntu's python:

```sh
bash ~/Library/Caches/bob-release-rc53.noindex/par/start.sh linux-check bash .claude/skills/bob/scripts/linux_docker.sh \
  . ~/Library/Caches/my-run.noindex 'python3 /src/tests/slack_fake.py /src/bin/bob; python3 /src/tests/skills_install.py /src/bin/bob'
```

Rules on this Mac (Bob: Issues, 18 Nov 2026): Docker runs only through `par/start.sh` (it waits out timed chains);
`open -g -a Docker` only, with the front app logged before and after (quit Docker and report if it comes to the
front); quit Docker at the end; under 15 min; logs under `~/Library/Caches/<name>.noindex`. macOS has no `timeout`
command, so don't wrap steps in one. The script gives each docker call a 10 s alarm and restarts Docker when the daemon doesn't answer: on 18 Nov a Docker app left running with its VM down (backend log: "no route to host" to 192.168.65.7) made `docker info` hang for minutes.

## Claude Code in the container

`curl -fsSL https://claude.ai/install.sh | bash` installs `claude` in `~/.local/bin`. `claude -p` with no sign-in
ends with "Not logged in", but its stream-json init event (`--output-format stream-json --verbose`) lists the skills
in `~/.claude/skills` first, so a skills check needs no account. Plain `claude -p` has no AskUserQuestion tool: add `--permission-prompt-tool stdio`.

`bob seed` (the SessionStart hook) prints `seed_server()`'s text off macOS: a server line, the picker rules (Slack
buttons under `BOB_DECIDE=slack`, Context, STE, the time limit) and progress, about 140 words. It runs no feed or cmux
step. The Mac's text (cmux tabs, `Action:` and `Visual:` lines, `/bob init`) was about 600 words of wrong steps in each
`claude -p` session there (esxr/bob#148; `tests/linux_seed.py`).
