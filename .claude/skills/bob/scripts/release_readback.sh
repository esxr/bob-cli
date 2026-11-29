#!/bin/bash
# Read both releases back after `gh release create` (references/hosts.md, "Releasing a build the updater takes", steps 4
# and 5; esxr/bob#110). On esxr/bob: a published pre-release whose target_commitish is SHA (40 hex) and whose Bob.dmg,
# Bob.zip, Bob.aar and bob-lite.tar.gz digests are the sha256 of OUT's files. On the public esxr/bob-releases: the same
# four digests, published and not a pre-release, and releases/latest redirects to TAG: getbob.sh's Bob.dmg and
# getbob.sh/lite's bob-lite.tar.gz (site/public/lite.txt) both come from that latest release, and lite.txt refuses a file
# whose sha256 is not the listed digest. Prints one ok/FAIL line per check and exits 1 on any FAIL. rc53 to rc56 each wrote
# this read-back again by hand, and none read bob-lite.tar.gz back.
# getbob.sh (esxr/bob#115): its /Bob.dmg and /hi/Bob.dmg must 302 to the public repo's releases/latest/download/Bob.dmg
# (site/deploy/build.py's DMG_URL), and that URL must 302 to TAG's Bob.dmg: HEAD requests only, no download. Before #115
# nothing read them, and each release read "getbob.sh/Bob.dmg -> rcNN" by hand. BOB_SITE names another site.
# Usage: release_readback.sh OUT_DIR TAG SHA     (OUT_DIR: build.sh's --out folder; SHA: the full --target sha)
set -u
[ $# -eq 3 ] || { echo "usage: release_readback.sh OUT_DIR TAG SHA" >&2; exit 2; }
OUT=$1 TAG=$2 SHA=$3 F=0 T=$(mktemp -d)
trap 'command rm -rf "$T"' EXIT
REPO=esxr/bob PUB=esxr/bob-releases ASSETS="Bob.dmg Bob.zip Bob.aar bob-lite.tar.gz"
check() { if [ "$2" = 0 ]; then echo "ok    $1"; else echo "FAIL  $1"; F=1; fi; }
for f in $ASSETS; do [ -s "$OUT/$f" ] && echo "$f sha256:$(shasum -a 256 "$OUT/$f" | cut -d' ' -f1)"; done > "$T/want"
fields() {  # fields FILE: "draft prerelease target" on line 1, then "name digest" for each asset
  python3 -c 'import json, sys
r = json.load(open(sys.argv[1]))
print(str(r.get("draft")).lower(), str(r.get("prerelease")).lower(), r.get("target_commitish") or "-")
for a in r.get("assets") or []: print(a.get("name"), a.get("digest") or "-")' "$1" 2>/dev/null
}
side() {  # side REPO PRERELEASE: the release of TAG on REPO, with prerelease true or false
  local j="$T/${1//\//_}.json" draft pre target f want got r m
  gh api "repos/$1/releases/tags/$TAG" > "$j" 2>/dev/null; check "$1: release $TAG found" $?
  read -r draft pre target < <(fields "$j" | head -1)
  [ "$draft" = false ]; check "$1: published, not a draft" $?
  [ "$pre" = "$2" ]; r=$?; m=${pre:-none}; [ $r = 0 ] || m="$m ($2 wanted)"; check "$1: prerelease $m" $r
  for f in $ASSETS; do
    want=$(awk -v f="$f" '$1 == f {print $2}' "$T/want")
    got=$(fields "$j" | awk -v f="$f" 'NR > 1 && $1 == f {print $2}')
    [ -n "$want" ] && [ "$got" = "$want" ]; r=$?
    m=${got:-missing}; [ $r = 0 ] || m="$m (${want:-OUT has no $f}${want:+ wanted})"
    check "$1: $f digest $m" $r
  done
  [ "$1" = "$REPO" ] || return 0
  [[ $SHA =~ ^[0-9a-f]{40}$ ]] && [ "$target" = "$SHA" ]; r=$?
  m=${target:-none}; [ $r = 0 ] || m="$m ($SHA wanted, 40 hex)"; check "$1: target_commitish $m" $r
}
side "$REPO" true
side "$PUB" false
u=$(curl -s -o /dev/null -w '%{redirect_url}' "https://github.com/$PUB/releases/latest")
case $u in */tag/"$TAG") r=0;; *) r=1;; esac; m=${u:-nothing}; [ $r = 0 ] || m="$m ($TAG wanted)"
check "$PUB: releases/latest redirects to $m" $r
SITE=${BOB_SITE:-https://getbob.sh} DMG=https://github.com/$PUB/releases/latest/download/Bob.dmg
for p in /Bob.dmg /hi/Bob.dmg; do
  u=$(curl -s -o /dev/null -w '%{redirect_url}' "$SITE$p"); [ "$u" = "$DMG" ]; r=$?
  m=${u:-nothing}; [ $r = 0 ] || m="$m ($DMG wanted)"; check "${SITE#https://}$p redirects to $m" $r
done
u=$(curl -s -o /dev/null -w '%{redirect_url}' "$DMG")
case $u in */releases/download/"$TAG"/Bob.dmg) r=0;; *) r=1;; esac; m=${u:-nothing}; [ $r = 0 ] || m="$m ($TAG's Bob.dmg wanted)"
check "$PUB: latest/download/Bob.dmg redirects to $m" $r
exit $F
