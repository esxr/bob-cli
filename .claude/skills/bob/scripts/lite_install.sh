#!/bin/bash
# Step 3 test: getbob.sh/lite (site/public/lite.txt) installs bob-lite.tar.gz in a scratch HOME.
#   scripts/lite_install.sh TARBALL LITE_TXT [OUT]   (OUT default ./lite-install.txt)
# The real lite.txt runs with only its two URLs changed to file:// ones: the tarball, and a copy of the GitHub
# release API answer that lists the tarball's sha256 digest. env -i and a dead proxy keep this Mac's bob, cmux and
# Claude Code out (the same method as cli-in-dmg.sh). Passes: install, Lite verbs with and without Claude Code,
# run again (update), a wrong digest, no digest. The last two must stop before they change anything.
set -u
tar_in=${1:?tarball}; lite_in=${2:?lite.txt}
here=$(cd "$(dirname "$0")" && pwd)
out=${3:-$PWD/lite-install.txt}
w=$(mktemp -d /tmp/bob-lite-s3.XXXXXX)
H=$w/home
mkdir -p "$H/.claude" "$H/Library/Keychains" "$w/cc" "$w/rel"
cp "$tar_in" "$w/rel/bob-lite.tar.gz"
claude_real=$(readlink -f "$HOME/.local/bin/claude" 2>/dev/null)
[ -x "$claude_real" ] && ln -s "$claude_real" "$w/cc/claude"
run() { local p=$1; shift; env -i HOME="$H" CFFIXED_USER_HOME="$H" USER="$USER" LOGNAME="$USER" SHELL=/bin/zsh \
  TERM=xterm-256color LANG=en_AU.UTF-8 HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 PATH="$p" "$@"; }
gui=/usr/bin:/bin:/usr/sbin:/sbin
sha=$(shasum -a 256 "$w/rel/bob-lite.tar.gz" | cut -d' ' -f1)
api() { printf '{"assets":[{"name":"bob-lite.tar.gz","digest":"%s"}]}\n' "$1" > "$w/rel/api.json"; }
sed -e "s#^rel=.*#rel=file://$w/rel/bob-lite.tar.gz#" -e "s#^api=.*#api=file://$w/rel/api.json#" "$lite_in" > "$w/lite.sh"
show() { sed "s#/private$H#\$HOME#g; s#$H#\$HOME#g; s#$w#\$W#g"; }
{
  echo "# Step 3: getbob.sh/lite installs Bob Lite, scratch HOME test"
  echo "date: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "tarball: $tar_in  ($(stat -f %z "$tar_in") bytes, sha256 $sha)"
  echo "lite.txt: $lite_in  (sha256 $(shasum -a 256 "$lite_in" | cut -d' ' -f1))"
  echo "changed lines in the copy that runs (only the two URLs):"
  diff "$lite_in" "$w/lite.sh" | grep '^[<>]' | show
  echo "tarball list:"; tar -tzf "$tar_in" | sed 's/^/  /' | head -40
  run $gui security create-keychain -p x "$H/Library/Keychains/login.keychain-db" && \
    run $gui security set-keychain-settings "$H/Library/Keychains/login.keychain-db" && echo "scratch keychain: made"

  echo; echo "## 1. install: sh lite.sh  (digest sha256:$sha listed)"
  api "sha256:$sha"
  run $gui /bin/sh "$w/lite.sh" 2>&1 | show; echo "exit: ${PIPESTATUS[0]}"
  echo "installed: \$HOME/.local/share/bob-lite: $(ls "$H/.local/share/bob-lite" 2>/dev/null | tr '\n' ' ')"
  echo "link: \$HOME/.local/bin/bob -> $(readlink "$H/.local/bin/bob" | show)"
  echo "profile: $(grep -h 'export PATH' "$H"/.zprofile 2>/dev/null)"
  echo "skills seeded: $(ls "$H/.claude/skills" 2>/dev/null | tr '\n' ' ')"
  echo "hooks: $(grep -oE "bob'? (seed|_decide hook)" "$H/.claude/settings.json" 2>/dev/null | sort -u | tr '\n' ',')"

  for pass in A B; do
    p=$gui; [ $pass = B ] && p=$w/cc:$gui
    echo; echo "# pass $pass: $([ $pass = A ] && echo 'no Claude Code on PATH' || echo "Claude Code $(run $p claude --version 2>/dev/null) on PATH")"
    echo "which bob in a new login zsh: $(run $p /bin/zsh -l -c 'command -v bob' | show)"
    for c in version 'graph --once --width 80' 'bar --once --width 80' 'picker --once --width 80' \
             'lite --once --width 100 --height 24' doctor; do
      [ $pass = A ] || [ "$c" = version ] || [ "$c" = doctor ] || continue
      echo; echo "## bob $c (pass $pass)"
      run $p /bin/zsh -l -c "cd ~ && bob $c" > "$w/o.txt" 2>&1; rc=$?
      echo "exit: $rc   lines: $(wc -l < "$w/o.txt" | tr -d ' ')"
      sed -n '1,30p' "$w/o.txt" | show
    done
  done

  echo; echo "## 2. run again (update): sh lite.sh"
  before=$(shasum -a 256 "$H/.local/share/bob-lite/bob" | cut -d' ' -f1)
  run $gui /bin/sh "$w/lite.sh" 2>&1 | show; echo "exit: ${PIPESTATUS[0]}"
  echo "bob sha256 before $before, after $(shasum -a 256 "$H/.local/share/bob-lite/bob" | cut -d' ' -f1)"

  echo; echo "## 2b. a newer release: the same tarball with the build stamp changed to 'newer0001', then sh lite.sh"
  mkdir -p "$w/new" && tar -xzf "$w/rel/bob-lite.tar.gz" -C "$w/new"
  sed -i '' "s/^BOB_STAMP = {'build': '[^']*'/BOB_STAMP = {'build': 'newer0001'/" "$w/new/bob-lite/bob"
  COPYFILE_DISABLE=1 tar -czf "$w/rel/bob-lite.tar.gz" -C "$w/new" bob-lite
  api "sha256:$(shasum -a 256 "$w/rel/bob-lite.tar.gz" | cut -d' ' -f1)"
  run $gui /bin/sh "$w/lite.sh" 2>&1 | show; echo "exit: ${PIPESTATUS[0]}"
  echo "bob version in a new login zsh: $(run $gui /bin/zsh -l -c 'bob version')"

  for bad in wrong none; do
    echo; echo "## 3. digest $bad: sh lite.sh must stop and change nothing"
    if [ $bad = wrong ]; then api "sha256:$(printf '0%.0s' $(seq 64))"; else echo '{"assets":[]}' > "$w/rel/api.json"; fi
    touch "$H/.local/share/bob-lite/marker"
    run $gui /bin/sh "$w/lite.sh" 2>&1 | show; echo "exit: ${PIPESTATUS[0]}"
    [ -e "$H/.local/share/bob-lite/marker" ] && echo "install folder unchanged: yes (marker still there)" || echo "install folder unchanged: NO"
    rm -f "$H/.local/share/bob-lite/marker"
  done
} > "$out" 2>&1
echo "$out"; echo "scratch: $w"
