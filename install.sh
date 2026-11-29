#!/bin/sh
# Link bob onto PATH, make its Claude Code skills and /bob command global, start the beacon, and give
# every new Claude session a few lines of bob context (a SessionStart hook running `bob seed`). For
# another Mac's bobs to run on this one, it prints how to install Bob, the app, which sets this Mac up.
#
#   ./install.sh                 bob, then the Bob.dmg steps
#   ./install.sh --no-helper     bob only, without the Bob.dmg steps
#   (-y and --for USER are accepted for old scripts and change nothing: setup runs only inside Bob)
set -e
here=$(cd "$(dirname "$0")" && pwd)
helper=ask
for_user=
while [ $# -gt 0 ]; do
  case $1 in
    -y|--yes) helper=yes; shift ;;
    --no-helper) helper=no; shift ;;
    --for) for_user=${2:?--for needs a GitHub user name}; shift 2 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "unknown option $1" >&2; sed -n '2,8p' "$0" >&2; exit 2 ;;
  esac
done
mkdir -p "$HOME/.local/bin" "$HOME/.claude/skills" "$HOME/.claude/commands"
ln -sfn "$here/bin/bob" "$HOME/.local/bin/bob"
link() {  # SRC DEST: a real file or folder at DEST (someone's own skill) stays
  if [ -e "$2" ] && [ ! -L "$2" ]; then
    echo "skipped $2: a real file or folder is there"
    return
  fi
  ln -sfn "$1" "$2"
  echo "linked $2"
}
for p in skills/bob skills/reframe skills/whip skills/ste skills/llm-wiki commands/bob.md commands/bob-feedback.md; do
  link "$here/.claude/$p" "$HOME/.claude/$p"
done
link "$here/goal/create-goal" "$HOME/.claude/skills/create-goal"
"$here/bin/bob" beacon --install || echo "beacon not started; any bob command will try again"
"$here/bin/bob" seed --install || echo "no SessionStart hook; new sessions can run 'bob help' themselves"
command -v bob >/dev/null || echo "add ~/.local/bin to PATH to run bob"

# Another Mac's bobs run here only through Bob, the app: it asks for Local Network access and shows the knock panel.
if [ $helper != no ]; then
  echo
  echo "For bobs from another Mac to run on this Mac, install Bob (the app):"
  echo "  gh release download -R esxr/bob-releases -p 'Bob.dmg' -D ~/Downloads   (or https://github.com/esxr/bob-releases/releases/latest)"
  echo "  Open Bob.dmg, drag Bob to Applications and open Bob. It sets this Mac up by itself, with no password."
fi
echo "done: run 'bob help' (in Claude Code: ! bob help)"
