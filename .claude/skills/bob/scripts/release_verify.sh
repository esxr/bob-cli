#!/bin/bash
# Check the four copies of a release build before `gh release create` (references/hosts.md, "Releasing a build the
# updater takes", steps 2 and 5): OUT/Bob.app, the app in OUT/Bob.dmg, the app from `ditto -x -k OUT/Bob.zip` and the
# app from `aa extract -i OUT/Bob.aar` each pass `xcrun stapler validate`, `codesign --verify --deep --strict` and
# `spctl -a -vv` (source=Notarized Developer ID) and carry CFBundleVersion SHORT (helper/build.sh stamps `git rev-parse
# --short HEAD`). Bob.aar is the copy the updater takes first (esxr/bob#22), and its codesign refusal has no Bob.zip
# fallback, so a missing or wrong Bob.aar is a FAIL (esxr/bob#105). bob-lite.tar.gz's bob carries BOB_STAMP build SHORT
# (#107). The DMG passes stapler and spctl itself and holds no Resources/plugins and no controller.pub (step 5's check
# before the public mirror). The DMG is mounted with -nobrowse, so no Finder window opens and nothing takes focus.
# Prints one ok/FAIL line per check, then the four sha256 values (zip, aar, dmg, lite) for step 4's read-back, and exits
# 1 on any FAIL. Six releases from 27 to 28 Oct 2026 each wrote this check again before it lived here.
# Usage: release_verify.sh OUT_DIR SHORT_SHA     (OUT_DIR: build.sh's --out folder)
set -u
[ $# -eq 2 ] || { echo "usage: release_verify.sh OUT_DIR SHORT_SHA" >&2; exit 2; }
OUT=$1 SHORT=$2 F=0 T=$(mktemp -d)
check() { if [ "$2" = 0 ]; then echo "ok    $1"; else echo "FAIL  $1"; F=1; fi; }
app() {  # $1 label, $2 path to Bob.app
  xcrun stapler validate "$2" > /dev/null 2>&1; check "$1: stapler validate" $?
  codesign --verify --deep --strict "$2" > /dev/null 2>&1; check "$1: codesign --verify --deep --strict" $?
  spctl -a -vv "$2" 2>&1 | grep -q 'source=Notarized Developer ID'; check "$1: spctl source=Notarized Developer ID" $?
  v=$(defaults read "$2/Contents/Info.plist" CFBundleVersion 2>/dev/null)
  [ "$v" = "$SHORT" ]; check "$1: CFBundleVersion $v" $?
}
app "Bob.app" "$OUT/Bob.app"
ditto -x -k "$OUT/Bob.zip" "$T/zip"; [ "$(ls "$T/zip")" = Bob.app ]; check "Bob.zip holds exactly one Bob.app" $?
app "Bob.zip's app" "$T/zip/Bob.app"
mkdir -p "$T/aar"; [ -f "$OUT/Bob.aar" ] && /usr/bin/aa extract -d "$T/aar" -i "$OUT/Bob.aar" > /dev/null 2>&1
[ "$(ls "$T/aar")" = Bob.app ]; check "Bob.aar holds exactly one Bob.app (the updater takes it first)" $?
app "Bob.aar's app" "$T/aar/Bob.app"
xcrun stapler validate "$OUT/Bob.dmg" > /dev/null 2>&1; check "Bob.dmg: stapler validate" $?
spctl -a -vv -t open --context context:primary-signature "$OUT/Bob.dmg" 2>&1 | grep -q 'source=Notarized Developer ID'
check "Bob.dmg: spctl source=Notarized Developer ID" $?
hdiutil attach -nobrowse -readonly -mountpoint "$T/dmg" "$OUT/Bob.dmg" > /dev/null; check "Bob.dmg mounts (no Finder window)" $?
app "Bob.dmg's app" "$T/dmg/Bob.app"
[ ! -e "$T/dmg/Bob.app/Contents/Resources/plugins" ]; check "Bob.dmg's app has no Resources/plugins" $?
[ -z "$(find "$T/dmg" -name controller.pub 2>/dev/null)" ]; check "Bob.dmg holds no controller.pub" $?
hdiutil detach -quiet "$T/dmg"
# esxr/bob#107: getbob.sh/lite installs bob-lite.tar.gz from the newest release and checks it only against GitHub's own
# digest, so the lite bob must be this build's: its BOB_STAMP build (helper/build.sh writes it) is SHORT
mkdir -p "$T/lite"; [ -f "$OUT/bob-lite.tar.gz" ] && tar -xzf "$OUT/bob-lite.tar.gz" -C "$T/lite" > /dev/null 2>&1
[ -x "$T/lite/bob-lite/bob" ] && [ -f "$T/lite/bob-lite/bob-host.sh" ] && [ -f "$T/lite/bob-lite/claude/skills/bob/SKILL.md" ]
check "bob-lite.tar.gz holds bob, bob-host.sh and the /bob skill" $?
lb=$(sed -nE "s/^BOB_STAMP = \{'build': '([^']*)'.*/\1/p" "$T/lite/bob-lite/bob" 2>/dev/null | head -1)  # any value, so a wrong one shows
[ "$lb" = "$SHORT" ]; check "bob-lite.tar.gz's bob: build ${lb:-none}" $?
echo "Bob.zip sha256 $(shasum -a 256 "$OUT/Bob.zip" | cut -d' ' -f1)"
echo "Bob.aar sha256 $(shasum -a 256 "$OUT/Bob.aar" 2>/dev/null | cut -d' ' -f1)"
echo "Bob.dmg sha256 $(shasum -a 256 "$OUT/Bob.dmg" | cut -d' ' -f1)"
echo "bob-lite.tar.gz sha256 $(shasum -a 256 "$OUT/bob-lite.tar.gz" 2>/dev/null | cut -d' ' -f1)"
command rm -rf "$T"
exit $F
