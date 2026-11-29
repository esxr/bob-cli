#!/bin/bash
# Build a release at a pushed sha (references/hosts.md, "Releasing a build the updater takes", steps 1 and 2; esxr/bob#119).
# rc53 to rc57 each copied the last release's wrapper by hand (build-rc53.sh to build-rc57d.sh in the bench cache, 9
# copies, 5 of them for rc57), each with only the sha, the worktree and the log changed. This is that wrapper:
#  1. SHA must be on main (BOB_RELEASE_MAIN, default origin/main, fetched first): push it before the build.
#  2. One worktree (BOB_RELEASE_WT, default <builds>/wt), sparse without proofs/ and conference/ (build.sh reads neither),
#     made at SHA or moved to it only when clean; its HEAD must be SHA and its tree clean before the build.
#  3. The notary key comes only from env: NOTARY_PROFILE, or NOTARY_KEY (the .p8 file) + NOTARY_KEY_ID + NOTARY_ISSUER.
#     None of them is an argument, and none is printed or logged.
#  4. The Developer ID is BOB_SIGN, else the first "Developer ID Application" identity in the keychain.
#  5. `helper/build.sh --sign ID --notarize --key none --out OUT` in the worktree at nice 5 (its output in LOG's
#     -build.log), then release_verify.sh OUT SHORT, with SHORT as build.sh stamps it (`git rev-parse --short HEAD`).
# Each step writes one line with its time to LOG (default <builds>/build-<sha9>.log; <builds> is BOB_RELEASE_BUILDS,
# default ~/Library/Caches/bob-release-build.noindex). Run it inside a bob clone, or set BOB_REPO.
# --dry stops before the build: steps 1 to 4 run (sha, worktree, env, identity) and the build line is logged, not run.
# Usage: release_build.sh [--dry] SHA OUT_DIR [LOG]
# Exit: 0 built and release_verify.sh passed (--dry: ready to build); 2 usage, no notary env or no identity; 3 build.sh failed;
#       4 release_verify.sh failed; 7 SHA not on main, or the worktree is not clean or not at SHA.
set -u
DRY=; [ "${1:-}" = --dry ] && { DRY=1; shift; }
[ $# -ge 2 ] && [ $# -le 3 ] || { echo "usage: release_build.sh [--dry] SHA OUT_DIR [LOG]" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd); V=$HERE/release_verify.sh
REPO=${BOB_REPO:-$(git rev-parse --show-toplevel 2>/dev/null)}
[ -n "$REPO" ] && git -C "$REPO" rev-parse --git-dir > /dev/null 2>&1 || { echo "run inside a bob clone or set BOB_REPO" >&2; exit 2; }
if [ -n "${NOTARY_PROFILE:-}" ]; then how="notarytool profile"
elif [ -n "${NOTARY_KEY:-}" ] && [ -n "${NOTARY_KEY_ID:-}" ] && [ -n "${NOTARY_ISSUER:-}" ]; then
  [ -f "$NOTARY_KEY" ] || { echo "NOTARY_KEY is not a file (the path is not shown)" >&2; exit 2; }
  how="App Store Connect key"
else echo "set NOTARY_PROFILE, or NOTARY_KEY, NOTARY_KEY_ID and NOTARY_ISSUER, in env (never as arguments)" >&2; exit 2; fi
MAIN=${BOB_RELEASE_MAIN:-origin/main}
case $MAIN in origin/*) [ -n "${BOB_RELEASE_NOFETCH:-}" ] || git -C "$REPO" fetch -q origin "${MAIN#origin/}";; esac
SHA=$(git -C "$REPO" rev-parse --verify -q "$1^{commit}") || { echo "no commit $1 in $REPO" >&2; exit 2; }
OUT=${2%/}; case $OUT in /*) ;; *) OUT=$PWD/$OUT;; esac
D=${BOB_RELEASE_BUILDS:-$HOME/Library/Caches/bob-release-build.noindex}; W=${BOB_RELEASE_WT:-$D/wt}
L=${3:-$D/build-${SHA:0:9}.log}; mkdir -p "$(dirname "$L")"; B=${L%.log}-build.log
log() { echo "$(date +%T) $*" | tee -a "$L"; }
log "== release_build start: sha $SHA, out $OUT, worktree $W, notary from env ($how, values not shown)"
git -C "$REPO" merge-base --is-ancestor "$SHA" "$MAIN" || { log "refused: $SHA is not on $MAIN; push it first (hosts.md step 1)"; exit 7; }
ID=${BOB_SIGN:-$(security find-identity -v -p codesigning 2>/dev/null | sed -nE 's/.*"(Developer ID Application: [^"]+)".*/\1/p' | head -1)}
[ -n "$ID" ] || { log "refused: no Developer ID Application identity in the keychain; set BOB_SIGN"; exit 2; }
if [ ! -e "$W/.git" ]; then
  git -C "$REPO" worktree add -q --no-checkout --detach "$W" "$SHA" \
    && git -C "$W" sparse-checkout set --no-cone '/*' '!/proofs/' '!/conference/' \
    && git -C "$W" checkout -q --detach "$SHA" || { log "refused: the worktree at $W could not be made"; exit 7; }
  log "worktree made at $W (sparse: no proofs/, no conference/)"
elif [ "$(git -C "$W" rev-parse HEAD 2>/dev/null)" != "$SHA" ]; then
  [ -z "$(git -C "$W" status --porcelain)" ] || { log "refused: $W has changes, so it does not move to $SHA"; exit 7; }
  git -C "$W" checkout -q --detach "$SHA" || { log "refused: $W could not move to $SHA"; exit 7; }
  log "worktree $W moved to $SHA"
fi
h=$(git -C "$W" rev-parse HEAD 2>/dev/null)
[ "$h" = "$SHA" ] || { log "refused: $W HEAD is ${h:-unknown}, not $SHA"; exit 7; }
[ -z "$(git -C "$W" status --porcelain)" ] || { log "refused: $W is not clean"; exit 7; }
SHORT=$(git -C "$W" rev-parse --short HEAD)
[ -z "$DRY" ] || { log "== release_build end: dry run, ready: in $W, nice -n 5 bash helper/build.sh --sign \"$ID\" --notarize --key none --out $OUT (then release_verify.sh $OUT $SHORT)"; exit 0; }
mkdir -p "$OUT"
log "build $SHORT at nice 5, signed as \"$ID\", notarized; build.sh output in $B"
( cd "$W" && nice -n 5 bash helper/build.sh --sign "$ID" --notarize --key none --out "$OUT" ) >> "$B" 2>&1; rc=$?
log "build exit $rc $(grep -oE 'status: [A-Za-z]+' "$B" | tail -2 | tr '\n' ' ')"
[ $rc = 0 ] || { log "== release_build end: FAIL, build.sh exit $rc"; exit 3; }
bash "$V" "$OUT" "$SHORT" >> "$L" 2>&1; v=$?
log "release_verify.sh $OUT $SHORT exit $v"
[ $v = 0 ] || { log "== release_build end: FAIL, release_verify.sh exit $v"; exit 4; }
log "== release_build end: ok, $OUT/Bob.app is $SHORT"
