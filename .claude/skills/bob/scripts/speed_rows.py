#!/usr/bin/env python3
"""Counted rows of a gate, base against new, with a pass or fail per row (12 Nov 2026, the rc48 window).

  speed_rows.py PREFIX [PREFIX ...]  reads DATA/PREFIX-base.jsonl and DATA/PREFIX-new.jsonl; release_speed.sh verdict runs it

DATA is BOB_SPEED_DATA (default ~/Library/Caches/bob-release-speed.noindex/data). esxr/bob#124: a copy of gate_rows.py
(app-speed 44dd1fb2e, a local branch never pushed, whose data/ sat beside it); only the folder it reads changed.

A row counts when it has no error, the front app is the same at both ends, and it saw 20 or fewer pointer events
(the chains' valid()). A measure fails when the new median is 10% or more above the base median and the gap is
larger than the wider spread (max - min) of the two sides. Lower is better for every measure here.
"""
import json, os, statistics as st, sys
from pathlib import Path

D = Path(os.environ.get("BOB_SPEED_DATA") or Path.home() / "Library/Caches/bob-release-speed.noindex/data")
ROWS = [("cpu_ms_per_s", "CPU ms per s"), ("wakeups_per_s", "wakeups per s"), ("footprint_mb", "footprint MB"),
        ("busy_share", "main busy share"), ("frame_p95_ms", "frame p95 ms"), ("hitch_ms_per_s", "hitch ms per s"),
        ("energy_mw", "energy mW")]


def load(pre, side):
    f = D / f"{pre}-{side}.jsonl"
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []
    ok = [r for r in rows if "error" not in r and r.get("front_before") == r.get("front_after")
          and (r.get("effect") or {}).get("pointer_events", 0) <= 20]
    return rows, ok


fails = noverdict = 0
for pre in sys.argv[1:]:
    (ball, b), (nall, n) = load(pre, "base"), load(pre, "new")
    print(f"## {pre}: base {len(b)} counted of {len(ball)}, new {len(n)} counted of {len(nall)}")
    print("loads: base " + " ".join(f"{r.get('load', 0):.0f}" for r in b) + "; new " + " ".join(f"{r.get('load', 0):.0f}" for r in n))
    if len(b) < 3 or len(n) < 3:
        print("not enough counted rows (3 each needed): no verdict\n")
        noverdict += 1
        continue
    print("| measure | base median | new median | change | base spread | new spread | result |")
    print("|---|---:|---:|---:|---:|---:|---|")
    for k, label in ROWS:
        bv, nv = [r[k] for r in b if r.get(k) is not None], [r[k] for r in n if r.get(k) is not None]
        if not bv or not nv:
            continue
        bm, nm = st.median(bv), st.median(nv)
        ch = (nm - bm) / bm * 100 if bm else 0.0
        bs, ns = max(bv) - min(bv), max(nv) - min(nv)
        bad = ch >= 10 and (nm - bm) > max(bs, ns)
        fails += bad
        res = "FAIL" if bad else ("better" if ch <= -10 and (bm - nm) > max(bs, ns) else "same")
        print(f"| {label} | {bm:.2f} | {nm:.2f} | {ch:+.1f}% | {bs:.2f} | {ns:.2f} | {res} |")
    print()
print(f"failing measures: {fails}")
# 17 Nov 2026 (Bob performance whipping sessions, on rc55 and rc56): a gate with 0 counted rows printed "failing measures:
# 0" and exited 0, so "no verdict" read as a pass. Now: exit 1 on a failing measure, 4 when a prefix has no verdict.
if noverdict:
    print(f"no verdict: {noverdict} of {len(sys.argv) - 1} gates have fewer than 3 counted rows a side")
sys.exit(1 if fails else 4 if noverdict else 0)
