#!/bin/bash
# bob-host: Bob's setup steps for this Mac. Bob.app runs them (BOB_HELPER_EXEC is its executable);
# from a terminal, open Bob instead.
#
#   bob-host.sh status                key=value lines on what is set up (no admin rights needed)
#   bob-host.sh door                  the no-admin setup: open this Mac's bob door (its own sshd on LAN port 2222,
#                                     no Remote Login, no password), keep it awake on power, start Bob at
#                                     login, which asks the owner before any Mac joins and before any bob starts
#   bob-host.sh cli                   the bob command in Terminal (~/.local/bin/bob, unless a bob already runs) and,
#                                     when Claude Code is here, the hooks that give each session bob's context and
#                                     Bob's copy of the /bob skill and command (marked .bob-app; a newer Bob replaces
#                                     only its own unchanged copy, never a link or a folder it didn't write)
#   bob-host.sh bob ARGS...           run the bob CLI (the one installed, else the copy inside Bob)
#   bob-host.sh menu                  only Bob at login (BOB_HELPER_EXEC), for a Mac that hosts nothing
#   bob-host.sh install               the older Remote Login setup: allow the controller's keys in controller.pub
#                                     (each restricted to bob-gate.sh), announce this Mac (Bonjour _bob._tcp),
#                                     keep it awake on power, Bob at login
#   bob-host.sh remove                undo door and install
#   sudo bob-host.sh enable-ssh USER  Remote Login on, keys only, USER allowed in (Bob asks for the password)
#   sudo bob-host.sh disable-ssh      undo enable-ssh; Remote Login goes off only if enable-ssh turned it on
#
# controller.pub (install only) and bob-gate.sh sit next to this script, and so does the bob CLI.
set -u
set +o noclobber

# esxr/bob#32 (bob-78, 15 Nov 2026): this setup ran for every command and was 25 ms of a 131 ms status (dirname,
# id -u, and dscl for the home folder). Now no program but one id -un: here from $0 alone, uid from bash's EUID, and
# the home folder read only where launchd_ok needs it.
case $0 in
  /*) here=${0%/*} ;;
  */*) here=$PWD/${0%/*} ;;
  *) here=$PWD ;;
esac
here=${here:-/}
key_file=${BOB_HOST_KEY_FILE:-$here/controller.pub}
label=${BOB_HOST_LABEL:-dev.bob.host}
agents=${BOB_HOST_AGENTS:-$HOME/Library/LaunchAgents}
sshd_conf=/etc/ssh/sshd_config.d/010-bob-host.conf  # sorts before 100-macos.conf, and sshd keeps the first value
root_state="/Library/Application Support/Bob Helper"
support="$HOME/Library/Application Support/Bob Helper"
welcome="$support/welcome"  # written over SSH (bob-gate.sh bob-hello) by the controller's `bob beacon`
gate="$support/bob-gate.sh"
uid=$EUID
me=$(id -un)
# Claude Code's folder: CLAUDE_CONFIG_DIR when set, as Claude Code reads it (a Slack agent's worker runs Claude with
# CLAUDE_CONFIG_DIR=/opt/<agent>/claude; esxr/bob#144), else ~/.claude. cli puts the hooks and skills there.
cdir=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
door_dir=$HOME/.local/state/bob/door
door_port=${BOB_DOOR_PORT:-2222}
share=$HOME/.local/share/bob-helper/bob  # the bob that came with Bob; its path has no spaces, which the door's gate needs
dmg="gh release download -R esxr/bob -p 'Bob.dmg' -D ~/Downloads (or https://github.com/esxr/bob/releases/latest)"

die() { echo "bob-host: $*" >&2; exit 1; }
onoff() { if "$@"; then echo on; else echo off; fi; }
# Under another HOME (a test) the real launchctl would load that HOME's agents into this account's launchd, as an old
# Bob started by tests/run.sh did on 21 Oct 2026 21:39. BOB_REAL_LAUNCHCTL is for the tests.
launchd_ok() {
  [ "$(command -v launchctl)" != "${BOB_REAL_LAUNCHCTL:-/bin/launchctl}" ] && return 0
  local real_home
  real_home=$(dscl . -read "/Users/$me" NFSHomeDirectory 2>/dev/null | sed -n 's/^NFSHomeDirectory: //p')
  [ -z "$real_home" ] || [ "$HOME" -ef "$real_home" ] || die "HOME is $HOME, not $real_home: no launchctl bootstrap or bootout under it"
}
key_bodies() { awk 'NF >= 2 {print $2}' "$key_file"; }  # one line per controller key (GitHub may list several)
port_open() { /usr/bin/nc -z -G 2 127.0.0.1 22 >/dev/null 2>&1; }
agent_loaded() { launchctl print "gui/$uid/$label.$1" >/dev/null 2>&1; }
xml() { sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }

key_present() {  # every controller key is in authorized_keys
  local b
  [ -s "$key_file" ] && [ -f "$HOME/.ssh/authorized_keys" ] || return 1
  for b in $(key_bodies); do grep -qF "$b" "$HOME/.ssh/authorized_keys" || return 1; done
}

gated() {  # every controller key may run only bob-gate.sh
  local b
  key_present && [ -x "$gate" ] || return 1
  for b in $(key_bodies); do
    grep -F "$b" "$HOME/.ssh/authorized_keys" | grep -qv '^restrict,command=' && return 1
  done
  return 0
}

# no SSH access list on this Mac, or $1 is on it. One dsmemberutil (3 ms) for dscl and dseditgroup (11 ms; esxr/bob#32).
# It counts nested groups, as dseditgroup does: Remote Login's "Administrators" adds the admin group as a NestedGroups
# entry and names nobody in GroupMembership (this Mac, 15 Nov 2026). It exits 0 whether or not $1 is a member, and 7
# with "Group not found" (no list) or "User not found".
ssh_allowed() {
  case $(dsmemberutil checkmembership -U "$1" -G com.apple.access_ssh 2>&1) in
    'user is a member of the group') return 0 ;;
    *'Group not found'*) return 0 ;;
    *) return 1 ;;
  esac
}

write_agent() {  # write_agent NAME PROGRAM [ARGS...]: a LaunchAgent that starts at login and is kept running
  local name=$1 plist a keep=${KEEP_ALIVE:-<true/>}
  shift
  plist="$agents/$label.$name.plist"
  {
    printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>' \
      '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">' \
      '<plist version="1.0"><dict>' \
      "<key>Label</key><string>$label.$name</string>" \
      '<key>ProgramArguments</key><array>'
    for a in "$@"; do printf '<string>%s</string>\n' "$(printf '%s' "$a" | xml)"; done
    printf '%s\n' "</array><key>RunAtLoad</key><true/><key>KeepAlive</key>$keep" \
      '<key>StandardOutPath</key><string>/dev/null</string>' \
      '<key>StandardErrorPath</key><string>/dev/null</string></dict></plist>'
  } > "$plist"
  plutil -lint -s "$plist" || die "bad plist $plist"
  launchd_ok
  launchctl bootout "gui/$uid/$label.$name" 2>/dev/null
  launchctl bootstrap "gui/$uid" "$plist" || die "could not start $label.$name"
}

menu_program() {  # the program the login agent starts
  [ -f "$agents/$label.menu.plist" ] && /usr/libexec/PlistBuddy -c 'Print :ProgramArguments:0' "$agents/$label.menu.plist" 2>/dev/null
}

menu_agent() {  # Bob at login (--menu: no window); quitting it keeps it quit until then
  [ -n "${BOB_HELPER_EXEC:-}" ] || return 0
  [ -x "$BOB_HELPER_EXEC" ] || die "no Bob at $BOB_HELPER_EXEC"
  # Rewriting a loaded agent boots it out, which ends the Bob it started: rewrite only for a moved app.
  agent_loaded menu && [ "$(menu_program)" = "$BOB_HELPER_EXEC" ] && return 0
  mkdir -p "$agents"
  KEEP_ALIVE='<dict><key>SuccessfulExit</key><false/></dict>' write_agent menu "$BOB_HELPER_EXEC" --menu
}

find_bob() {  # the bob CLI: installed (install.sh, the repo), else the copy inside Bob, installed now
  local b
  # A newer Bob replaces the copy an older one installed, so the door's gate runs the bob it came with.
  if [ -f "$here/bob" ] && [ -f "$share" ] && ! cmp -s "$here/bob" "$share"; then install -m 755 "$here/bob" "$share"; fi
  for b in "${BOB_BIN:-}" "$HOME/.local/bin/bob" "$(PATH=$PATH:/opt/homebrew/bin:/usr/local/bin command -v bob 2>/dev/null)" \
           "$HOME/Desktop/bob/bin/bob" "$share"; do
    # A Linux wrapper that cli wrote names the bob it runs: use that bob, so cli never writes a wrapper that runs
    # itself. A wrapper that names a wrapper (a server an older cli broke) is skipped, and the update heals it (esxr/bob#157).
    if [ -n "$b" ] && grep -qs '^# bob-host: linux wrapper' "$b"; then
      b=$(sed -n "s/^exec python3 '\(.*\)' .*/\1/p" "$b")
      ! grep -qs '^# bob-host: linux wrapper' "$b" || b=
    fi
    [ -n "$b" ] && [ -x "$b" ] && { echo "$b"; return 0; }
  done
  [ -f "$here/bob" ] || return 1
  [ "$(uname -s)" != Darwin ] || xcode-select -p >/dev/null 2>&1 || die "bob needs Apple's Command Line Tools: run xcode-select --install, then try again"
  mkdir -p "${share%/*}" && install -m 755 "$here/bob" "$share" || return 1
  echo "$share"
}

profile() {  # the login shell's profile, where ~/.local/bin goes onto PATH
  if [ "$(uname -s)" != Darwin ]; then  # Linux (Bob: Slack G1): the shell from passwd; bash reads ~/.bashrc in each new shell
    case $(getent passwd "$me" 2>/dev/null | cut -d: -f7) in
      *zsh) echo "$HOME/.zshrc" ;;
      *) echo "$HOME/.bashrc" ;;
    esac
    return
  fi
  case $(dscl . -read "/Users/$me" UserShell 2>/dev/null) in
    *bash) echo "$HOME/.bash_profile" ;;
    *) echo "$HOME/.zprofile" ;;
  esac
}

cli_ready() {  # `bob` runs in a new Terminal window
  PATH=$PATH:/opt/homebrew/bin:/usr/local/bin command -v bob >/dev/null 2>&1 && return 0
  [ -x "$HOME/.local/bin/bob" ] || return 1
  case ":$PATH:" in *":$HOME/.local/bin:"*) return 0 ;; esac
  grep -qs '\.local/bin' "$(profile)" "$HOME/.zshrc" "$HOME/.zshenv" "$HOME/.bashrc" "$HOME/.profile"
}

hooks_on() {  # bob seed's hooks, the decision window's PreToolUse one among them (a Mac set up before it gets it)
  # Off too while an `_inbox wait` hook keeps the 24 h timeout from before 11 Nov 2026 (idle sessions went deaf after a
  # day), so Bob's quiet repair runs cli, whose `bob seed --install` gives it 23 days.
  grep -qsE "bob'? seed" "$cdir/settings.json" && grep -qsE "bob'? _decide hook" "$cdir/settings.json" &&
    ! grep -sF -B4 -A4 '_inbox wait' "$cdir/settings.json" | grep -qE '"timeout": *86400([^0-9]|$)'
}

# The /bob skill and command inside Bob (helper/build.sh, unless --no-skill) and where cli puts them. Bob marks its
# copy with a .bob-app file (the skill's inside its folder, the command's next to it) that holds the copy's sha256,
# so a newer Bob replaces only a copy it wrote that nobody changed since.
skill_src=$here/claude/skills/bob
command_src=$here/claude/commands/bob.md
skill_dst=$cdir/skills/bob
command_dst=$cdir/commands/bob.md
command_mark=$cdir/commands/.bob.md.bob-app

digest() {  # sha256 of a file, or of a folder's files and their paths (its .bob-app left out)
  if [ -d "$1" ]; then
    (cd "$1" && find . -type f ! -name .bob-app ! -path '*/__pycache__/*' | LC_ALL=C sort | while IFS= read -r f; do shasum -a 256 "$f"; done) \
      | shasum -a 256 | cut -d' ' -f1
  else
    shasum -a 256 < "$1" | cut -d' ' -f1
  fi
}

copy_state() {  # SRC DST MARK: bob (Bob's copy, current), stale (Bob's, older), missing, link, own, changed
  local mark=$3 sha
  if [ -L "$2" ]; then echo link; return; fi
  [ -e "$2" ] || { echo missing; return; }
  [ -f "$mark" ] || { echo own; return; }
  sha=$(digest "$2")
  [ "$sha" = "$(sed -n 's/^sha256=//p' "$mark")" ] || { echo changed; return; }
  [ "$sha" = "$(digest "$1")" ] && echo bob || echo stale
}

# The skills bob builds on sit beside it in Bob, and each is installed and marked the same way.
base_skills="create-goal reframe whip ste llm-wiki"
base_state() { copy_state "$here/claude/skills/$1" "$cdir/skills/$1" "$cdir/skills/$1/.bob-app"; }

skill_state() { copy_state "$skill_src" "$skill_dst" "$skill_dst/.bob-app"; }
command_state() { copy_state "$command_src" "$command_dst" "$command_mark"; }

skill_on() {  # off only when Claude Code is here, this Bob carries the skill, and Bob's copy is missing or older
  [ -d "$cdir" ] && [ -d "$skill_src" ] || return 0
  case "$(skill_state) $(command_state)" in *missing*|*stale*) return 1 ;; esac
  local s
  for s in $base_skills; do
    [ -d "$here/claude/skills/$s" ] || continue
    case "$(base_state "$s")" in missing|stale) return 1 ;; esac
  done
}

init_state() {  # /bob init: on once init.json holds its answers, started once Bob's init step made its session, else off
  local d=$HOME/.local/state/bob
  if [ -f "$d/init.json" ]; then echo on; elif [ -f "$d/init-start.json" ]; then echo started; else echo off; fi
}

put_copy() {  # SRC DST MARK: copy SRC next to DST (a dot name Claude Code skips), swap it in, then mark it
  local new="${2%/*}/.${2##*/}.bob-new.$$" old="${2%/*}/.${2##*/}.bob-old.$$" build sha
  rm -rf "$new" "$old"
  mkdir -p "${2%/*}" && cp -Rp "$1" "$new" || return 1
  if [ -e "$2" ]; then mv "$2" "$old" || return 1; fi
  mv "$new" "$2" || { [ -e "$old" ] && mv "$old" "$2"; return 1; }
  rm -rf "$old"
  build=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleVersion' "$here/../Info.plist" 2>/dev/null || echo dev)
  sha=$(digest "$2")
  printf '# Bob.app wrote this copy and replaces it when Bob updates, unless it changed. Delete this file to keep it.\nbuild=%s\nat=%s\nsha256=%s\n' \
    "$build" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$sha" > "$3"
}

install_skill() {  # prints what happened to the skill and the command, e.g. "skill installed, command kept (link)"
  local what out=() state
  [ -d "$skill_src" ] && [ -f "$command_src" ] || { echo "no /bob skill in this Bob"; return 0; }
  for what in skill command; do
    if [ $what = skill ]; then state=$(skill_state); else state=$(command_state); fi
    case $state in
      bob) out+=("$what current") ;;
      missing|stale)
        if [ $what = skill ]; then put_copy "$skill_src" "$skill_dst" "$skill_dst/.bob-app"
        else put_copy "$command_src" "$command_dst" "$command_mark"
        fi || die "cannot write the /bob $what in $cdir"
        out+=("$what $([ $state = missing ] && echo installed || echo updated)") ;;
      link) out+=("$what kept (a link)") ;;
      own) out+=("$what kept (not Bob's)") ;;
      changed) out+=("$what kept (changed since Bob wrote it)") ;;
    esac
  done
  echo "/bob ${out[0]}, ${out[1]}"
  local s base=() d
  for s in $base_skills; do
    [ -d "$here/claude/skills/$s" ] || continue
    d=$cdir/skills/$s
    state=$(base_state "$s")
    case $state in
      bob) base+=("$s current") ;;
      missing|stale)
        put_copy "$here/claude/skills/$s" "$d" "$d/.bob-app" || die "cannot write the $s skill in $cdir"
        base+=("$s $([ "$state" = missing ] && echo installed || echo updated)") ;;
      link) base+=("$s kept (a link)") ;;
      own) base+=("$s kept (not Bob's)") ;;
      changed) base+=("$s kept (changed since Bob wrote it)") ;;
    esac
  done
  [ ${#base[@]} = 0 ] && return
  printf -v d '%s, ' "${base[@]}"
  echo "skills bob builds on: ${d%, }"
}
beacon_on() { launchctl print "gui/$uid/dev.bob.beacon" >/dev/null 2>&1; }
python_on() { xcode-select -p >/dev/null 2>&1; }

# listening: netstat first, lsof when netstat prints nothing. Neither opens a connection: a test connection that closes
# before auth would count toward the door sshd's MaxStartups and add a penalty to its source (bob door_listening).
# Any listener on the port counts, as it did with lsof first and netstat after: netstat sees every user's sockets.
# esxr/bob#32 (bob-78, 15 Nov 2026, 15 runs at load 8.6): netstat 8.5 ms; lsof -iTCP 118.7 ms, and 57.9 ms on the door's
# own pid. lsof stays for a netstat that prints 0 bytes (seen under Homebrew's Python 3.15 on macOS 27.2, 1 Nov 2026).
# 1 Nov 2026: a first open right after an install found the old sshd still holding the port, and the 5 s wait was too short.
door_open() {
  /usr/sbin/netstat -an -p tcp 2>/dev/null | /usr/bin/awk -v p=".$door_port" '
    $6 == "LISTEN" && substr($4, length($4) - length(p) + 1) == p { f = 1 } END { exit NR == 0 ? 2 : !f }'
  local r=$?
  [ "$r" = 2 ] || return "$r"
  [ -n "$(/usr/sbin/lsof -nP -iTCP:"$door_port" -sTCP:LISTEN -t 2>/dev/null)" ]
}
door_holder() { /usr/sbin/lsof -nP -iTCP:"$door_port" -sTCP:LISTEN 2>/dev/null | /usr/bin/awk 'NR > 1 { print $1 " pid " $2 }' | sort -u | tr '\n' ',' | sed 's/,$//'; }
door_agent() { launchctl print "gui/$uid/dev.bob.door$1" >/dev/null 2>&1; }

cmd_door() {
  [ "$uid" != 0 ] || die "run door as the person who uses this Mac, not as root"
  local bob i out
  bob=$(find_bob) || die "Bob has no bob CLI inside it; get a newer Bob"
  out=$("$bob" door --install 2>&1 >/dev/null) || die "bob door --install failed: $out"
  mkdir -p "$agents"
  write_agent awake /usr/bin/caffeinate -s
  menu_agent
  for i in $(seq 1 20); do door_open && break; sleep 1; done  # a replaced sshd can take over 5 s to listen again
  local holder; holder=$(door_holder)
  door_open || die "the door did not open on port $door_port after 20 s (holder: ${holder:-none}; see $door_dir/sshd.log)"
  echo "door open"
}

cmd_cli() {
  [ "$uid" != 0 ] || die "run cli as the person who uses this Mac, not as root"
  local bob link=$HOME/.local/bin/bob rc out
  bob=$(find_bob) || die "Bob has no bob CLI inside it; get a newer Bob"
  if [ "$(uname -s)" != Darwin ]; then
    # Linux (Bob: Slack G1): bob's first line is longer than the 255 bytes a Linux kernel reads of a #! line, so the
    # command is a two-line wrapper that hands bob to python3 (a link would hit the cut line: env exits 125)
    if ! [ -x "$link" ] || [ -L "$link" ] || grep -qs '^# bob-host: linux wrapper' "$link"; then
      mkdir -p "${link%/*}" && rm -f "$link" &&
        printf '#!/bin/sh\n# bob-host: linux wrapper (a #! line keeps 255 bytes, and bob'"'"'s first line is longer)\nexec python3 %s "$@"\n' \
          "'$bob'" > "$link" && chmod 755 "$link" || die "cannot write $link"
    fi
  # A bob that already runs (the repo's link from install.sh, Homebrew) stays; a missing or broken link is made.
  elif ! [ -x "$link" ] && ! PATH=$PATH:/opt/homebrew/bin:/usr/local/bin command -v bob >/dev/null 2>&1; then
    mkdir -p "${link%/*}" && ln -sfn "$bob" "$link" || die "cannot link $link"
  fi
  if ! cli_ready; then
    rc=$(profile)
    printf '\n# Bob Helper: the bob command\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "$rc" || die "cannot write $rc"
  fi
  if [ -d "$cdir" ]; then
    if [ "$(uname -s)" = Darwin ]; then out=$("$bob" seed --install 2>&1); else out=$(python3 "$bob" seed --install 2>&1); fi ||
      die "bob seed --install failed: $out"
    install_skill || exit 1
  fi
  echo "bob command ready$([ -d "$cdir" ] && echo ', Claude Code hooks on')"
}

# key=value lines, each read in this shell (esxr/bob#32, bob-78 16:46): an `echo "k=$(onoff f)"` line forked a subshell
# for the check alone, 35 of them about 58 ms of a 128 ms status. Programs run only where a file can't answer.
kv() { local k=$1; shift; if "$@"; then echo "$k=on"; else echo "$k=off"; fi; }
first_line() {  # FILE PREFIX: REPLY = the rest of FILE's first line that starts with PREFIX (sed -n 's/^P//p' | head -1)
  local line
  REPLY=
  [ -f "$1" ] || return 1
  while IFS= read -r line || [ -n "$line" ]; do
    case $line in "$2"*) REPLY=${line#"$2"}; return 0 ;; esac
  done < "$1"
  return 1
}

cmd_status() {
  local u=$me line n names r i f d newest ss cs st at from
  kv remote_login port_open
  kv ssh_access ssh_allowed "$u"
  kv passwords_off test -f "$sshd_conf"
  kv key key_present
  kv gate gated
  kv menu agent_loaded menu
  r=
  [ -f "$agents/$label.menu.plist" ] && r=$(/usr/libexec/PlistBuddy -c 'Print :ProgramArguments:0' "$agents/$label.menu.plist" 2>/dev/null)
  echo "menu_program=$r"  # menu_program, with no subshell around it
  kv advert agent_loaded advert
  kv awake agent_loaded awake
  kv welcomed test -f "$welcome"
  first_line "$welcome" by=; echo "welcomed_by=$REPLY"
  first_line "$welcome" at=; echo "welcomed_at=$REPLY"
  first_line "$welcome" from=; echo "welcomed_from=$REPLY"
  kv door door_open
  kv door_advert door_agent .advert
  # members: its lines with a character in them (grep -c .); names: each line from its 4th space-split field on (cut
  # -d' ' -f4-: a line with no space whole, one with 1 or 2 spaces empty), joined by commas (paste -sd,)
  n=0 names= i=
  if [ -f "$door_dir/members" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
      [ -n "$line" ] && n=$((n + 1))
      case $line in
        *' '*) r=${line#* }; case $r in *' '*) r=${r#* }; case $r in *' '*) r=${r#* } ;; *) r= ;; esac ;; *) r= ;; esac ;;
        *) r=$line ;;
      esac
      if [ -z "$i" ]; then names=$r i=1; else names="$names,$r"; fi
    done < "$door_dir/members"
  fi
  echo "members=$n"
  echo "member_names=$names"
  for d in knocks denied; do  # ls | grep -c '\.json$': the entries named *.json, dot names left out
    n=0
    for f in "$door_dir/$d"/*.json; do [ -e "$f" ] || [ -L "$f" ] && n=$((n + 1)); done
    echo "$d=$n"
  done
  kv beacon beacon_on
  kv cli cli_ready
  kv claude test -d "$cdir"
  kv hooks hooks_on
  if [ -f "$HOME/.local/state/bob/init.json" ]; then st=on; elif [ -f "$HOME/.local/state/bob/init-start.json" ]; then st=started; else st=off; fi
  echo "init=$st"
  if [ -d "$cdir" ] && [ -d "$skill_src" ]; then
    ss=$(skill_state) cs=$(command_state)  # each once: skill_on read both again
    st=on
    case "$ss $cs" in
      *missing*|*stale*) st=off ;;
      *) for r in $base_skills; do
           [ -d "$here/claude/skills/$r" ] || continue
           case "$(base_state "$r")" in missing|stale) st=off; break ;; esac
         done ;;
    esac
    echo "skill=$st"
    echo "skill_copy=$ss"
    echo "command_copy=$cs"
  else
    echo "skill=none"
  fi
  kv python python_on
  # the newest hello (ls -t | head -1: on a tie, the first name), then its first "at" time and its from= line
  newest=
  for f in "$door_dir"/hellos/*.json; do
    [ -f "$f" ] || continue
    if [ -z "$newest" ] || [ "$f" -nt "$newest" ]; then newest=$f; fi
  done
  if [ -n "$newest" ]; then
    echo "hello=on"
    # sed -n 's/.*X\(Y\).*/\1/p' | head -1: the first line with a match, and in it the last match (the greedy .*)
    at= from=
    while IFS= read -r line || [ -n "$line" ]; do
      [ -z "$at" ] && [[ $line =~ ^.*\"at\":\ \"[0-9-]*T([0-9:]{5}) ]] && at=${BASH_REMATCH[1]}
      [ -z "$from" ] && [[ $line =~ ^.*\"from=([^\"]*)\" ]] && from=${BASH_REMATCH[1]}
    done < "$newest"
    echo "hello_at=$at"
    echo "hello_from=${from//\\u2019/’}"  # files from before bob wrote UTF-8
  else
    echo "hello=off"
  fi
  echo "user=$u"
  echo "host=$(scutil --get LocalHostName 2>/dev/null).local"
  echo "computer=$(scutil --get ComputerName 2>/dev/null)"
}

cmd_install() {
  [ "$uid" != 0 ] || die "run install as the person who uses this Mac, not as root"
  [ -n "${BOB_HELPER_EXEC:-}" ] || die "install runs from Bob. Install it: $dmg"
  [ -s "$key_file" ] || die "no controller key at $key_file"
  local ak=$HOME/.ssh/authorized_keys line
  mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh" || die "cannot make ~/.ssh"
  touch "$ak" && chmod 600 "$ak" || die "cannot write $ak"
  case $gate in *\'*|*\"*) die "the home folder path has a quote in it" ;; esac
  mkdir -p "$support" && install -m 755 "$here/bob-gate.sh" "$gate" || die "cannot copy bob-gate.sh"
  # Each key may run only bob-gate.sh; a line for the same key without that restriction is replaced.
  grep -vF "$(key_bodies)" "$ak" > "$ak.bob-host.tmp"
  [ -s "$ak.bob-host.tmp" ] && [ -n "$(tail -c1 "$ak.bob-host.tmp")" ] && echo >> "$ak.bob-host.tmp"
  while IFS= read -r line; do
    set -- $line
    [ $# -ge 2 ] && printf 'restrict,command="/bin/bash '"'"'%s'"'"'" %s\n' "$gate" "$line" >> "$ak.bob-host.tmp"
  done < "$key_file"
  cat "$ak.bob-host.tmp" > "$ak"  # keeps the file's owner and mode
  rm -f "$ak.bob-host.tmp"
  mkdir -p "$agents"
  # Bonjour: the controller finds this Mac and its user name with `bob hosts`.
  write_agent advert /usr/bin/dns-sd -R "$(scutil --get ComputerName 2>/dev/null || hostname -s)" \
    _bob._tcp local 22 "user=$me" v=1
  # -s holds off system sleep only while on power, so a laptop on battery still sleeps.
  write_agent awake /usr/bin/caffeinate -s
  menu_agent
  echo installed
}

cmd_remove() {
  local ak=$HOME/.ssh/authorized_keys n
  if [ -s "$key_file" ] && [ -f "$ak" ] && grep -qF "$(key_bodies)" "$ak"; then
    grep -vF "$(key_bodies)" "$ak" > "$ak.bob-host.tmp"
    cat "$ak.bob-host.tmp" > "$ak"  # keeps the file's owner and mode
    rm -f "$ak.bob-host.tmp"
  fi
  for n in advert awake menu; do
    # The app passes BOB_HELPER_KEEP_MENU when it closes the door itself: it stays in the menu bar and at login.
    [ $n = menu ] && [ -n "${BOB_HELPER_KEEP_MENU:-}" ] && continue
    launchd_ok
    launchctl bootout "gui/$uid/$label.$n" 2>/dev/null
    rm -f "$agents/$label.$n.plist"
  done
  rm -rf "$welcome" "$gate" "$support/requests"
  rmdir "$support" 2>/dev/null
  if door_agent "" || door_agent .advert; then
    bob=$(find_bob) && "$bob" door --uninstall >/dev/null
  fi
  echo removed
}

cmd_enable_ssh() {
  [ "$uid" = 0 ] || die "enable-ssh needs root"
  local u=${1:-} i err
  case $u in ''|*[!A-Za-z0-9._-]*) die "bad user name '$u'" ;; esac
  id "$u" >/dev/null 2>&1 || die "no user $u"
  mkdir -p "$root_state"
  port_open || touch "$root_state/turned-on-remote-login"
  printf '%s\n' '# Bob Helper: remote sign-in with keys only; passwords are refused.' \
    'PasswordAuthentication no' 'KbdInteractiveAuthentication no' > "$sshd_conf"
  chmod 644 "$sshd_conf"
  /usr/bin/ssh-keygen -A >/dev/null 2>&1  # a Mac that never had Remote Login on has no host keys yet
  err=$(/usr/sbin/sshd -t 2>&1) || { rm -f "$sshd_conf"; die "sshd rejected the settings ($err); nothing changed"; }
  launchctl enable system/com.openssh.sshd 2>/dev/null
  launchctl bootstrap system /System/Library/LaunchDaemons/ssh.plist 2>/dev/null
  port_open || /usr/sbin/systemsetup -f -setremotelogin on >/dev/null 2>&1
  if dscl . -read /Groups/com.apple.access_ssh >/dev/null 2>&1 && ! ssh_allowed "$u"; then
    dseditgroup -o edit -a "$u" -t user com.apple.access_ssh && echo "$u" > "$root_state/added-to-ssh-group"
  fi
  for i in 1 2 3 4 5; do port_open && break; sleep 1; done
  port_open || { echo "Remote Login is still off" >&2; exit 3; }
  echo "Remote Login on, keys only"
}

cmd_disable_ssh() {
  [ "$uid" = 0 ] || die "disable-ssh needs root"
  rm -f "$sshd_conf"
  if [ -f "$root_state/added-to-ssh-group" ]; then
    dseditgroup -o edit -d "$(cat "$root_state/added-to-ssh-group")" -t user com.apple.access_ssh 2>/dev/null
    rm -f "$root_state/added-to-ssh-group"
  fi
  if [ -f "$root_state/turned-on-remote-login" ]; then
    launchctl bootout system/com.openssh.sshd 2>/dev/null
    launchctl disable system/com.openssh.sshd 2>/dev/null
    port_open && /usr/sbin/systemsetup -f -setremotelogin off >/dev/null 2>&1
    rm -f "$root_state/turned-on-remote-login"
  fi
  rmdir "$root_state" 2>/dev/null
  echo "SSH settings put back"
}

case ${1:-} in
  status) cmd_status ;;
  install) cmd_install ;;
  door) cmd_door ;;
  cli) cmd_cli ;;
  bob) shift; b=$(find_bob) || die "no bob CLI on this Mac"; exec "$b" "$@" ;;
  remove) cmd_remove ;;
  menu) menu_agent && echo "menu bar app starts at login" ;;
  enable-ssh) shift; cmd_enable_ssh "$@" ;;
  disable-ssh) cmd_disable_ssh ;;
  *) sed -n '2,20p' "$0"; exit 2 ;;
esac
