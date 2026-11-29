#!/bin/bash
# G1 test: the bob CLI inside a published Bob.dmg, installed the way setup installs it, in a scratch HOME.
#   scripts/cli_in_dmg.sh [TAG] [OUT] [APP]   (references/cli-package.md)
#   TAG default native-v2-rc46 (esxr/bob-releases); OUT default ./cli-in-dmg.txt; APP: test this Bob.app instead of the DMG
# env -i drops this Mac's PATH (~/.local/bin/bob), cmux and Claude Code variables, so only the bundled copy can run.
# Setup runs with a GUI app's PATH (as Bob.app runs bob-host.sh); each command runs in a new login zsh, as a new
# Terminal window does. Pass A: no Claude Code on PATH. Pass B: this Mac's claude binary linked into a scratch bin.
# The scratch HOME gets its own keychain (wiki scratch-home-keychain), and a dead proxy keeps calls on this Mac.
set -u
tag=${1:-native-v2-rc46}
here=$(cd "$(dirname "$0")" && pwd)
out=${2:-$PWD/cli-in-dmg.txt}
src_app=${3:-}
w=$(mktemp -d /tmp/bob-lite-g1.XXXXXX)
H=$w/home
mkdir -p "$H/.claude" "$H/Applications" "$H/Library/Keychains" "$w/mnt" "$w/dmg" "$w/cc"
claude_real=$(readlink -f "$HOME/.local/bin/claude" 2>/dev/null)
[ -x "$claude_real" ] && ln -s "$claude_real" "$w/cc/claude"
run() { local p=$1; shift; env -i HOME="$H" CFFIXED_USER_HOME="$H" USER="$USER" LOGNAME="$USER" SHELL=/bin/zsh \
  TERM=xterm-256color LANG=en_AU.UTF-8 HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 PATH="$p" "$@"; }
gui=/usr/bin:/bin:/usr/sbin:/sbin
{
  echo "# G1: bob CLI in the Bob download, scratch HOME test"
  echo "date: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  if [ -n "$src_app" ]; then
    echo "app under test: $src_app (a branch build, not a DMG)"
    ditto "$src_app" "$H/Applications/Bob.app"
  else
    echo "release: https://github.com/esxr/bob-releases/releases/tag/$tag"
    gh release download "$tag" -R esxr/bob-releases -p Bob.dmg -D "$w/dmg" --clobber
    echo "dmg sha256: $(shasum -a 256 "$w/dmg/Bob.dmg" | cut -d' ' -f1)  size: $(stat -f %z "$w/dmg/Bob.dmg") bytes"
    hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$w/mnt" "$w/dmg/Bob.dmg" >/dev/null
    ditto "$w/mnt/Bob.app" "$H/Applications/Bob.app"
    hdiutil detach "$w/mnt" -quiet
  fi
  app=$H/Applications/Bob.app
  echo "app build: $(/usr/libexec/PlistBuddy -c 'Print CFBundleVersion' "$app/Contents/Info.plist")"
  echo "path in the app: Bob.app/Contents/Resources/bob  ($(stat -f %z "$app/Contents/Resources/bob") bytes, mode $(stat -f %Sp "$app/Contents/Resources/bob"))"
  echo "bundled bob sha256: $(shasum -a 256 "$app/Contents/Resources/bob" | cut -d' ' -f1)"
  echo "scratch HOME: $H (has .claude/, so setup also seeds hooks and the skill)"
  run $gui security create-keychain -p x "$H/Library/Keychains/login.keychain-db" && \
    run $gui security set-keychain-settings "$H/Library/Keychains/login.keychain-db" && echo "scratch keychain: made"
  echo
  echo "## setup step: Bob.app/Contents/Resources/bob-host.sh cli  (PATH=$gui, as a GUI app)"
  run $gui "$app/Contents/Resources/bob-host.sh" cli 2>&1; echo "exit: $?"
  echo "link: \$HOME/.local/bin/bob -> $(readlink "$H/.local/bin/bob" | sed "s#$H#\$HOME#")"
  echo "copy: \$HOME/.local/share/bob-helper/bob sha256 $(shasum -a 256 "$H/.local/share/bob-helper/bob" 2>/dev/null | cut -d' ' -f1)"
  echo "profile: $(grep -l 'local/bin' "$H"/.zprofile "$H"/.bash_profile 2>/dev/null | sed "s#$H#\$HOME#") -> $(grep -h 'export PATH' "$H"/.zprofile 2>/dev/null)"
  echo "skills seeded: $(ls "$H/.claude/skills" 2>/dev/null | tr '\n' ' ')"
  echo "hooks: $(grep -oE "bob'? (seed|_decide hook)" "$H/.claude/settings.json" 2>/dev/null | sort -u | tr '\n' ',')"
  for pass in A B; do
    p=$gui; [ $pass = B ] && p=$w/cc:$gui
    echo
    echo "# pass $pass: $([ $pass = A ] && echo 'no Claude Code on PATH' || echo "Claude Code $(run $p claude --version 2>/dev/null) on PATH")"
    echo "which bob in a new login zsh: $(run $p /bin/zsh -l -c 'command -v bob' | sed "s#$H#\$HOME#")"
    for c in help roster doctor; do
      echo
      echo "## bob $c (pass $pass)"
      run $p /bin/zsh -l -c "cd ~ && bob $c" > "$w/$c.$pass.out" 2>&1; rc=$?
      echo "exit: $rc   lines: $(wc -l < "$w/$c.$pass.out" | tr -d ' ')"
      n=40; [ $c = help ] && n=12
      sed -n "1,${n}p" "$w/$c.$pass.out" | sed "s#/private$H#\$HOME#g; s#$H#\$HOME#g"
    done
  done
} > "$out" 2>&1
echo "$out"; echo "scratch: $w"
