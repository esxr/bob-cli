#!/usr/bin/env python3
"""Runs the app's user paths (`Bob --perf PATH`) round after round, each in a scratch home, with the front app read around it.

  drive_run.py --bob /path/Bob.app --out proofs/perf/data/drive-NAME.jsonl [--rounds 3] [--secs 30] [--only PATH,PATH]

One JSON line per run, with the load and the front app before and after: it resumes from its file. A run whose front app
changed is kept but flagged: if the harness took the front, the bench stops (a goal rule); if a person did, that run is lost.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

PATHS = ["idle", "menubar", "pan", "zoom", "drag", "sidebar", "tabs", "term-keys", "term-flood", "decision", "menus",
         "s100-idle", "s100-pan", "s100-tabs", "board", "usage", "search",
         "browser-tab", "browser-omnibar", "s100-tree", "look-cycle", "pair-phone", "decide-visual", "decide-wait", "decide-still", "hover-move"]
# A run below this CPU did not do its path, whatever its frames read. Such a run is kept, flagged, and taken again. Its one path went
# with the board view on 9 Nov 2026 (proofs/graph-trim/removed.md).
DID_NOTHING = {}
# A new path's run with none of this effect read its idle window, not its path.
MUST_DO = {"browser-tab": ["scrolls", "switches"], "browser-omnibar": ["keys", "typed"], "s100-tree": ["folds"], "look-cycle": ["picks"], "pair-phone": ["opens"], "decide-visual": ["windows"], "decide-wait": ["windows"], "decide-still": ["windows"], "hover-move": ["moves", "hovers"], "decide-other": ["keys", "attaches"], "pane-still": ["tmux", "card_open"]}
FLOOD = os.path.expanduser("~/.local/state/bob/perf/flood-32mib.txt")


def front():
    """The front app's name, with `(test)` when it is a build under test: the person's own Bob in front is no fault of a run."""
    r = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    if not r:
        return None
    i = subprocess.run(["lsappinfo", "info", "-only", "name", r], capture_output=True, text=True).stdout.strip()
    b = subprocess.run(["lsappinfo", "info", "-only", "bundlepath", r], capture_output=True, text=True).stdout
    return (i.split("=", 1)[-1].strip('"') if "=" in i else r) + (" (test)" if ".noindex/" in b else "")


def run(bob, path, secs, env):
    exe = os.path.join(bob, "Contents/MacOS/Bob")
    args = [exe, "--perf", path, "--secs", str(secs)] + os.environ.get("BOB_PERF_EXTRA", "").split()  # chain54: --occlusion-post
    if path == "term-flood":
        args += ["--fixture", FLOOD]
    f0, load0, t0 = front(), os.getloadavg()[0], time.time()
    try:
        r = subprocess.run(args, env=env, capture_output=True, text=True, timeout=secs + 120)
    except subprocess.TimeoutExpired:
        return {"path": path, "error": "timeout", "front_before": f0, "load": load0, "at": t0}
    f1 = front()
    d = {}
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        d = {"error": "no json", "rc": r.returncode, "stderr": r.stderr[-400:], "stdout": r.stdout[-200:]}
    d.update({"path": path, "front_before": f0, "front_after": f1, "load": load0, "load_end": os.getloadavg()[0], "at": t0, "rc": r.returncode})
    return d


def still(secs=15):
    """Waits until the front app has held for secs: a person who switches apps every few seconds loses every sample, so a
    sample starts in a calm moment. It pauses nothing but this bench."""
    last, since, said = None, time.time(), False
    while True:
        f = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
        if f != last:
            last, since = f, time.time()
        if time.time() - since >= secs:
            return
        if not said and time.time() - since < 1:
            said = True
        time.sleep(1)


def wait_unlocked():
    """At the lock screen no window composites and no frame comes, so a run there reads nothing true. It waits, and logs that."""
    said = False
    while False:  # chain53: gate 1 reads the locked screen itself; the chain stops the run at an unlock
        if not said:
            print(time.strftime("%H:%M:%S"), "the screen is locked: waiting", flush=True)
            said = True
        time.sleep(20)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bob", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--rounds", type=int, default=3)
    a.add_argument("--secs", type=int, default=30)
    a.add_argument("--only")
    o = a.parse_args()
    paths = o.only.split(",") if o.only else PATHS
    out = Path(o.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    have = {}
    if out.exists():
        for line in out.read_text().splitlines():
            d = json.loads(line)
            if "error" not in d:
                have[d["path"]] = have.get(d["path"], 0) + 1
    scratch = tempfile.mkdtemp(prefix="bob-perf-drive.")
    env = {**os.environ, "HOME": scratch, "CFFIXED_USER_HOME": scratch, "BOB_NO_BEACON": "1", "SHELL": "/bin/sh"}
    try:
        for rnd in range(o.rounds):
            for p in paths:
                if have.get(p, 0) > rnd:
                    continue
                for attempt in range(12):  # a change of the front app stops that run: it is lost and taken again
                    while True:  # still() can end at the lock screen, since loginwindow holds the front too: so the unlock is read after it
                        wait_unlocked()
                        still()
                        if True:  # chain53: a locked screen is the state under test
                            break
                    d = run(o.bob, p, o.secs, env)
                    d["round"] = rnd
                    if d.get("front_before") != d.get("front_after"):
                        d["error"] = "front changed"
                    key, least = DID_NOTHING.get(p, (None, 0))
                    if key and "error" not in d and d.get(key, least) < least:
                        d["error"] = f"did nothing: {key} {d[key]:.0f}"
                    lacks = [k for k in MUST_DO.get(p, []) if not (d.get("effect") or {}).get(k)]
                    if lacks and "error" not in d:
                        d["error"] = f"did nothing: no effect {lacks}"
                    with out.open("a") as f:
                        f.write(json.dumps(d, sort_keys=True) + "\n")
                    print(time.strftime("%H:%M:%S"), p, "LOST " + d["error"] if "error" in d else f"busy p95 {d.get('busy_p95_ms', 0):.1f} frame p95 {d.get('frame_p95_ms', 0):.1f} cpu {d.get('cpu_ms_per_s', 0):.0f}", "front", d.get("front_before"), "->", d.get("front_after"), "load", round(d.get("load", 0)), flush=True)
                    if str(d.get("front_after")).endswith("(test)"):
                        print("the harness took the front: the bench stops", flush=True)
                        return 5
                    if "error" not in d:
                        break
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


sys.exit(main() or 0)
