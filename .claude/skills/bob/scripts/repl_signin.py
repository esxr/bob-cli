#!/usr/bin/env python3
# Drive a sign-in on ONE existing tab of the 9223 Eta Chrome over raw CDP, with no window focus. Each step runs
# browser-harness's cdp-guard.mjs (no Playwright connectOverCDP: on 19 Oct 2026 one took the front on 9223), which
# stubs window.open and dialogs, closes any page the tab opens, and counts launchservicesd SETFRONT lines for Chrome.
# Usage: python3 -I repl_signin.py STEPS --tab PREFIX --domains "idmsa.apple.com,*.apple.com"
#        [--item "EXACT NAME" [--totp]] [--code-env VAR] [--dry] [--port 9223]
# STEPS holds one cdp-guard command per line (url, text [n], nav <url>, clicktext <css> <text>, eval <js>, shot <png>,
# setenv <css> <secret>) or `wait <s>`; a line that starts with # is a comment. Secret names: login_user, login_pw, login_totp (--item,
# --totp: Bitwarden, needs BW_MASTER_PASSWORD in the env) and code (--code-env: a one-time code the person gave, read
# from env VAR). --dry fills login_user and login_pw with dummy values instead of Bitwarden, for a test form.
# A secret reaches cdp-guard only in its env, never argv, and only for a setenv step whose tab host matches
# --domains right before the fill; the host is read again after it. Values are scrubbed from the output.
# Tab ids: curl -s 127.0.0.1:9223/json/list. The script never opens a tab or starts a Chrome: when the port is down,
# launch it only by browser-harness's port-down rule (open -g -n -a) and use the tab it opens. Exit 3 = cdp-guard saw a focus take or a new page (stop and report it), 2 = refused,
# 4 = the tab was outside --domains just after a fill (treat that secret as exposed).
# --cmux SESSION drives a cmux browser pane instead, through `cmux browser repl --session SESSION --eval -` (no --tab,
# no port): STEPS is then the repl's JavaScript, which picks its pane (`tabs.use('<id>')`), reads the account the page
# shows, and fills with `locator(css).fill(secret("login_pw"))`. The values reach the repl only on its stdin, as
# secrets.set(name, value, {domains}) limited to --domains, so it types them only into frames on those domains and
# prints <secret:name>. They stay in the named repl session until `cmux browser repl reset` or 30 min idle: test
# --dry under another SESSION. The front app is printed before and after, as on the default path.
# In that JS, tabs.list() is async (await it). Clear the secrets at once with --eval 'secrets.clear()': an eval of
# `reset` is a ReferenceError (Alpha: Ops, 28 Oct 2026, Adobe code fill). `locator` is no global either: take a
# handle, `const C = await tabs.use('<id>'); await C.locator(css).fill(secret("login_pw"));`. On 30 Oct 2026 the
# repl's C.locator('#passwordNext button').click() failed "non-finite" after a good fill (Google sign-in); click
# with the plain verb, `cmux browser <surface> click '<css>'`. A top-level `return` is a SyntaxError (Alpha: Ops).
import argparse, fnmatch, json, os, re, secrets, shlex, subprocess, sys, time
from urllib.parse import urlparse

GUARD = os.path.expanduser('~/.claude/skills/browser-harness/scripts/cdp-guard.mjs')
CMDS = {'url', 'text', 'nav', 'clicktext', 'eval', 'shot', 'setenv', 'wait'}
NAMES = {'login_user', 'login_pw', 'login_totp', 'code'}
ap = argparse.ArgumentParser()
ap.add_argument('steps')
ap.add_argument('--tab')
ap.add_argument('--domains', default='')
ap.add_argument('--item')
ap.add_argument('--totp', action='store_true')
ap.add_argument('--code-env')
ap.add_argument('--dry', action='store_true')
ap.add_argument('--port', default=os.environ.get('CDP_PORT', '9223'))
ap.add_argument('--cmux', metavar='SESSION')
a = ap.parse_args()
if not a.tab and not a.cmux:
    ap.error('the following arguments are required: --tab (or --cmux SESSION)')
doms = [d.strip().lower() for d in a.domains.split(',') if d.strip()]
steps, js, used = [], '', set()
if a.cmux:
    js = open(a.steps).read()
    used = set(re.findall(r'''secret\(\s*["'](\w+)["']''', js))
    if used - NAMES:
        print(f'{a.steps}: not a secret name: {sorted(used - NAMES)} (names: {"|".join(sorted(NAMES))})'); sys.exit(2)
    if used and not doms:
        print('a secret("...") fill needs --domains'); sys.exit(2)
for n, ln in enumerate([] if a.cmux else open(a.steps).read().splitlines(), 1):
    w = [] if ln.lstrip().startswith('#') else shlex.split(ln)  # not comments=True: it eats a `#id` selector
    if w and w[0] == 'eval':
        w = ['eval', ln.split('eval', 1)[1].strip()]  # the JS as written, quotes and all
    if not w:
        continue
    if w[0] not in CMDS or (w[0] == 'setenv' and (len(w) != 3 or w[2] not in NAMES)):
        print(f'{a.steps}:{n}: not a step: {w[0]} (steps: {", ".join(sorted(CMDS))}; setenv <css> <{"|".join(sorted(NAMES))}>)')
        sys.exit(2)
    steps.append(w)
if any(w[0] == 'setenv' for w in steps) and not doms:
    print('a setenv step needs --domains'); sys.exit(2)
if not a.cmux and not subprocess.run(['/usr/sbin/lsof', '-nP', f'-iTCP:{a.port}', '-sTCP:LISTEN', '-t'], capture_output=True).stdout.strip():
    print(f'port {a.port} is down: this script starts no Chrome; launch it only by the port-down rule (open -g -n -a)'); sys.exit(2)

named = {}
if a.code_env:
    code = os.environ.get(a.code_env, '').strip()
    if not code.isalnum() or len(code) < 2:
        print(f'{a.code_env} is empty or not one code'); sys.exit(2)
    named['code'] = code
if a.dry:
    named.update({'login_user': 'dry-user@example.invalid', 'login_pw': secrets.token_urlsafe(12)})
elif a.item:
    env = dict(os.environ)
    # stdin from /dev/null: an empty session makes bw prompt and hang.
    s = subprocess.run(['bw', 'unlock', '--raw', '--passwordenv', 'BW_MASTER_PASSWORD'], capture_output=True, text=True,
                       env=env, stdin=subprocess.DEVNULL, timeout=60).stdout.strip()
    if not s:
        print('bw unlock gave no session'); sys.exit(2)
    env['BW_SESSION'] = s
    bw = lambda *c: subprocess.run(['bw', *c, '--nointeraction'], capture_output=True, text=True, env=env,
                                   stdin=subprocess.DEVNULL, timeout=60).stdout
    t = bw('list', 'items', '--search', a.item)
    t = t[t.find('['):] if '[' in t else '[]'
    items = [i for i in json.loads(t) if i['name'] == a.item]
    if len(items) != 1:
        subprocess.run(['bw', 'lock'], capture_output=True, env=env, stdin=subprocess.DEVNULL, timeout=30)
        print(f'{len(items)} items named exactly that'); sys.exit(2)
    lg = items[0].get('login') or {}
    named.update({'login_user': lg.get('username') or '', 'login_pw': lg.get('password') or ''})
    if a.totp:
        named['login_totp'] = bw('get', 'totp', items[0]['id']).strip()
    subprocess.run(['bw', 'lock'], capture_output=True, env=env, stdin=subprocess.DEVNULL, timeout=30)
if not all(named.values()):
    print('empty field:', [k for k, v in named.items() if not v]); sys.exit(2)
missing = sorted(({w[2] for w in steps if w[0] == 'setenv'} | used) - set(named))
if missing:
    print('no value for', missing, '(--item, --totp, --code-env or --dry)'); sys.exit(2)
vals = sorted(set(named.values()), key=len, reverse=True)  # longest first, so no value is left half-scrubbed


def scrub(s):
    for v in vals:
        s = s.replace(v, '<redacted>')
    return s


base = {k: v for k, v in os.environ.items() if k not in NAMES and not k.startswith('BW_')}
base['CDP_PORT'] = str(a.port)


def guard(w, extra=None, settle=None):
    env = dict(base, **(extra or {}))
    if settle is not None:
        env['SETTLE_MS'] = str(settle)
    r = subprocess.run(['node', GUARD, a.tab, *w], capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, scrub(r.stdout + r.stderr).strip()


def host_ok():
    rc, out = guard(['url'], settle=0)
    try:
        host = (urlparse(json.loads(out.splitlines()[0])['url']).hostname or '').lower()
    except (ValueError, KeyError, IndexError):
        return False, f'url gave no host (rc {rc})'
    return any(fnmatch.fnmatchcase(host, d) for d in doms), host


def front():
    return subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()


f0, rc = front(), 0
where = f'cmux repl session {a.cmux}' if a.cmux else f'port {a.port}; tab {a.tab}; {len(steps)} steps'
print(f'front before {f0}; {where}; secrets {sorted(named)}; domains {doms}')
if a.cmux:
    sets = ' '.join(f'secrets.set({json.dumps(k)}, {json.dumps(v)}, {{ domains: {json.dumps(doms)} }});' for k, v in named.items())
    pre = f'try {{ {sets} }} catch (e) {{ console.log("secret set failed", e.name); }}\n' if named else ''
    r = subprocess.run(['cmux', 'browser', 'repl', '--session', a.cmux, '--timeout', '120000', '--eval', '-'],
                       input=pre + js, capture_output=True, text=True, env=base, timeout=150)
    rc = r.returncode
    print(scrub(r.stdout + r.stderr).strip()[-6000:])
for w in steps:  # empty under --cmux
    shown = ' '.join(shlex.quote(x) for x in w)
    if w[0] == 'wait':
        time.sleep(float(w[1]) if len(w) > 1 else 1); print(f'> {shown}'); continue
    extra = None
    if w[0] == 'setenv':
        ok, host = host_ok()
        if not ok:
            print(f'> {shown}\nrefused: tab host {host} is outside --domains {doms}; nothing filled'); rc = 2; break
        extra = {w[2]: named[w[2]]}
    rc, out = guard(w, extra)
    print(f'> {shown}\n{out}')
    if w[0] == 'setenv':
        ok, host = host_ok()
        if not ok:
            print(f'after the fill the tab host is {host}, outside --domains: treat {w[2]} as exposed'); rc = 4; break
    if rc:
        break
f1 = front()
print(f'front after {f1} ({"unchanged" if f1 == f0 else "CHANGED"}); lengths {[len(v) for v in vals]}; rc {rc}')
sys.exit(rc)
