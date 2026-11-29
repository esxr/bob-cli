#!/bin/bash
# Publish a release (references/hosts.md, "Releasing a build the updater takes", steps 3 to 5; esxr/bob#122). rc54 to rc57
# each copied the last release's publish script by hand (publish54.sh to publish57.sh, 5 copies and 2 dry runs), and each
# carried the last release's guards: on 18 Nov 2026 publish57.sh still ran rc56's suite check (no KNOWN, one lock-skip
# wording), so it would have refused rc57 after the owner's go. This script runs every guard from the skill's own scripts,
# reports each one, and makes no gh call unless all of them are met:
#  1. SHA is on main (BOB_RELEASE_MAIN, default origin/main, fetched first unless BOB_RELEASE_NOFETCH).
#  2. OUT holds Bob.zip, Bob.dmg, Bob.aar and bob-lite.tar.gz, and OUT/Bob.app's CFBundleVersion is the start of SHA.
#  3. suite_verify.sh SUITE_LOG [KNOWN] exits 0 with SUITE_SHA=SHA (ALLOW_SKIP_FILE, UNLOCKED_LOG, SUITE_APP pass through).
#  4. mem2h.sh --verdict MEM_LOG exits 0 (both bars MET over 2 h or more).
#  5. SPEED_FILE (saved `release_speed.sh verdict` output, #124) counts 3 or more rows a side and "failing measures: 0".
#  6. GO_FILE is the owner's answer record: a <session id>/<tool use id>.done file in bob's decide folder (BOB_DECIDE_DIR,
#     default ~/.local/state/bob/decide) whose answer is "Publish NAME" (then "(sha)", the start of SHA, and "(Recommended)" may follow),
#     answered by a person (by "window" or "phone:..."; never "decide-for-me" or "dnd"), with the decide log's own
#     "answered" row for that session, id and by. A file written by hand has no such row; a peer's word is no go.
#  7. NOTES hold no @@ placeholder and no "(from the 2 h check)".
#  8. release_verify.sh OUT SHORT exits 0 (SHORT: the app's CFBundleVersion).
# Then: gh release create on BOB_RELEASE_REPO (default esxr/bob; --prerelease --target SHA), its four digests and target
# read back, gh release create on BOB_RELEASE_MIRROR (default esxr/bob-releases; --latest), and release_readback.sh.
# A release already there is read back, not made again. The tag is native-v2-NAME (BOB_RELEASE_TAG sets another).
# --dry runs the guards only. Usage: release_publish.sh [--dry] NAME SHA OUT NOTES SUITE_LOG
# Env: GO_FILE, MEM_LOG, SPEED_FILE (needed); KNOWN, ALLOW_SKIP_FILE, UNLOCKED_LOG, SUITE_APP (optional).
# Exit: 0 published and read back (--dry: every guard met); 2 usage or a guard not met (no gh call); 1 a gh step or a
#       read-back failed.
set -u
DRY=; [ "${1:-}" = --dry ] && { DRY=1; shift; }
[ $# = 5 ] || { echo "usage: release_publish.sh [--dry] NAME SHA OUT NOTES SUITE_LOG (env GO_FILE, MEM_LOG, SPEED_FILE)" >&2; exit 2; }
NAME=$1 OUT=${3%/} NOTES=$4 SUITE=$5; TAG=${BOB_RELEASE_TAG:-native-v2-$NAME}
HERE=$(cd "$(dirname "$0")" && pwd); REPO=${BOB_REPO:-$(git -C "$HERE" rev-parse --show-toplevel 2>/dev/null)}
GH_REPO=${BOB_RELEASE_REPO:-esxr/bob} MIRROR=${BOB_RELEASE_MIRROR:-esxr/bob-releases}
DEC=${BOB_DECIDE_DIR:-$HOME/.local/state/bob/decide}; MAIN=${BOB_RELEASE_MAIN:-origin/main}
case $MAIN in origin/*) [ -n "${BOB_RELEASE_NOFETCH:-}" ] || git -C "$REPO" fetch -q origin "${MAIN#origin/}" 2>/dev/null;; esac
SHA=$(git -C "$REPO" rev-parse --verify -q "$2^{commit}") || SHA=$2
bad=0; r() { if [ "$1" = 0 ]; then echo "met     $2"; else bad=$((bad + 1)); echo "NOT met $2"; fi; }
echo "== release_publish $([ -n "$DRY" ] && echo dry) $(date '+%F %T'): $NAME, tag $TAG, sha $SHA, out $OUT"
# 1
[ ${#SHA} = 40 ] && git -C "$REPO" merge-base --is-ancestor "$SHA" "$MAIN" 2>/dev/null; r $? "1 sha on $MAIN"
# 2
miss=; for f in Bob.zip Bob.dmg Bob.aar bob-lite.tar.gz; do [ -s "$OUT/$f" ] || miss="$miss $f"; done
SHORT=$(/usr/libexec/PlistBuddy -c 'Print CFBundleVersion' "$OUT/Bob.app/Contents/Info.plist" 2>/dev/null)
[ -z "$miss" ] && [ ${#SHORT} -ge 7 ] && [ "${SHA#"$SHORT"}" != "$SHA" ]; r $? "2 four files in $OUT${miss:+ (missing:$miss)}; app version ${SHORT:-none} starts $SHA"
# 3
sv=$(SUITE_SHA=$SHA bash "$HERE/suite_verify.sh" "$SUITE" ${KNOWN:+"$KNOWN"} 2>&1); e=$?
r $e "3 suite_verify.sh exit $e${KNOWN:+ (KNOWN $KNOWN)}${UNLOCKED_LOG:+ (UNLOCKED_LOG $UNLOCKED_LOG)}$(printf '%s\n' "$sv" | grep '^FAIL' | head -2 | sed 's/^/; /' | tr -d '\n')"
# 4
mv_=$(bash "$HERE/mem2h.sh" --verdict "${MEM_LOG:-/nonexistent}" 2>&1); e=$?; r $e "4 mem2h.sh --verdict ${MEM_LOG:-(MEM_LOG unset)} exit $e"
# 5
sp=1; if [ -f "${SPEED_FILE:-}" ]; then
  grep -qE 'base ([3-9]|[1-9][0-9]+) counted of [0-9]+, new ([3-9]|[1-9][0-9]+) counted of [0-9]+' "$SPEED_FILE" && grep -qx 'failing measures: 0' "$SPEED_FILE" && sp=0; fi
r $sp "5 speed ${SPEED_FILE:-(SPEED_FILE unset)}: 3+ counted rows a side, failing measures 0"
# 6
go=$(/usr/bin/python3 - "${GO_FILE:-}" "$DEC" "$NAME" "$SHA" <<'PY'
import json, os, re, sys
p, dec, name, sha = sys.argv[1:]
def no(why): print(why); sys.exit(1)
if not p or not os.path.isfile(p): no('no GO_FILE' if not p else f'no file {p}')
rp, rd = os.path.realpath(p), os.path.realpath(dec)
sid, base = os.path.basename(os.path.dirname(rp)), os.path.basename(rp)
if os.path.dirname(os.path.dirname(rp)) != rd or not base.endswith('.done'): no(f'{p} is not a <session>/<id>.done record in {dec}')
tid = base[:-5]
try: d = json.load(open(rp))
except ValueError: no(f'{p} is not JSON')
labels = [v for v in (d.get('answers') or {}).values() if isinstance(v, str)]
pat = re.compile(r'Publish ' + re.escape(name) + r'(?: \(([0-9a-f]{7,40})\))?(?: \(Recommended\))?')
hit = [m for m in (pat.fullmatch(l.strip()) for l in labels) if m]
if not hit: no(f'no answer "Publish {name}" in {p} (answers: {labels})')
if hit[0].group(1) and not sha.startswith(hit[0].group(1)): no(f'the answer names {hit[0].group(1)}, not the start of {sha}')
by = str(d.get('by') or '')
if by != 'window' and not by.startswith('phone:'): no(f'answered by "{by}", not a person (window or phone)')
if d.get('id') != tid: no(f'record id {d.get("id")} is not its file name {tid}')
rows = 0
try:
    for l in open(os.path.join(rd, 'log.jsonl'), encoding='utf-8', errors='replace'):
        if tid not in l: continue
        try: x = json.loads(l)
        except ValueError: continue
        rows += x.get('outcome') == 'answered' and x.get('session_id') == sid and x.get('id') == tid and x.get('by') == by
except OSError: pass
if not rows: no(f'no "answered" row for {sid}/{tid} by {by} in the decide log: not a picker answer')
print(f'"{hit[0].group(0)}" by {by} at {d.get("at")}, picker {tid} of session {sid}')
PY
); e=$?; r $e "6 owner go: $go"
# 7
ph=$(grep -oE '@@[A-Z0-9]*@@|\(from the 2 h check\)' "$NOTES" 2>/dev/null | sort -u | tr '\n' ' '); [ -s "$NOTES" ] && [ -z "$ph" ]; r $? "7 notes $NOTES filled${ph:+ (left: $ph)}"
# 8
rv=$(bash "$HERE/release_verify.sh" "$OUT" "${SHORT:-none}" 2>&1); e=$?; r $e "8 release_verify.sh $OUT ${SHORT:-none} exit $e$(printf '%s\n' "$rv" | grep '^FAIL' | head -2 | sed 's/^/; /' | tr -d '\n')"
if [ $bad != 0 ]; then echo "== release_publish end: $bad NOT met, nothing goes out"; exit 2; fi
[ -z "$DRY" ] || { echo "== release_publish end: dry, every guard met"; exit 0; }
cd "$OUT" || exit 2
dg() { echo "sha256:$(shasum -a 256 "$1" | cut -d' ' -f1)"; }
want="$SHA $(dg Bob.zip) $(dg Bob.dmg) $(dg Bob.aar) $(dg bob-lite.tar.gz)"
back() { gh api "repos/$1/releases/tags/$TAG" 2>/dev/null | /usr/bin/python3 -c '
import json, sys
try: d = json.load(sys.stdin)
except ValueError: d = {}
a = {x.get("name"): x.get("digest") for x in d.get("assets") or []}
print(d.get("target_commitish") or "none", *[a.get(n) or "none" for n in sys.argv[1:]])' Bob.zip Bob.dmg Bob.aar bob-lite.tar.gz; }
if ! gh release view "$TAG" -R "$GH_REPO" > /dev/null 2>&1; then
  gh release create "$TAG" -R "$GH_REPO" --prerelease --target "$SHA" --title "Bob $TAG" --notes-file "$NOTES" Bob.zip Bob.dmg Bob.aar bob-lite.tar.gz \
    || { echo "== release_publish end: FAIL, $GH_REPO create (a draft may hold part: hosts.md step 3)"; exit 1; }
fi
got=$(back "$GH_REPO"); [ "$got" = "$want" ] || { echo "== release_publish end: FAIL, $GH_REPO read-back: got $got, want $want"; exit 1; }
echo "$GH_REPO $TAG read back: target and four digests match"
if ! gh release view "$TAG" -R "$MIRROR" > /dev/null 2>&1; then
  gh release create "$TAG" -R "$MIRROR" --latest --title "Bob $TAG" --notes-file "$NOTES" Bob.dmg Bob.zip Bob.aar bob-lite.tar.gz \
    || { echo "== release_publish end: FAIL, $MIRROR create"; exit 1; }
fi
rb=$(bash "$HERE/release_readback.sh" "$OUT" "$TAG" "$SHA" 2>&1); e=$?
[ $e = 0 ] || { echo "== release_publish end: FAIL, release_readback.sh exit $e$(printf '%s\n' "$rb" | grep '^FAIL' | head -3 | sed 's/^/; /' | tr -d '\n')"; exit 1; }
echo "== release_publish end: ok, $TAG on $GH_REPO and $MIRROR (release_readback.sh $(printf '%s\n' "$rb" | grep -c '^ok') ok, 0 FAIL)"
