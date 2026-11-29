#!/usr/bin/env python3
"""Shared work queue for a parallel clone-ux run (references/clone-ux-parallel.md).

One JSON file holds every item (a frame `view@width`, or a component `comp:<name>`). Every
change takes an exclusive flock on `<queue>.lock`, so the capture session and N rebuild
sessions can claim and finish items at the same time without two owners.

  queue.py init  Q --items items.txt [--state wait] [--bar 0.998]   one key per line; existing keys keep their state
  queue.py add   Q KEY [KEY...] [--state ready|wait]   new keys (capture adds a frame once its shot is in Figma)
  queue.py ready Q KEY [KEY...]               wait -> ready (the reference frame is on the shots page)
  queue.py hold  Q KEY [KEY...] --note TEXT   ready -> wait (a ruling holds the frame); claimed or done: exit 3
  queue.py claim Q --who NAME [--n 1] [--prefix P]     oldest ready items -> claimed by NAME; prints keys
  queue.py done  Q KEY --who NAME --ssim 0.9987 [--node 12:34]   claimed -> done (refused under --bar)
  queue.py fail  Q KEY --who NAME --note TEXT  claimed -> ready again, note kept (another worker may take it)
  queue.py touch Q --who NAME                 refresh the time on every item NAME holds (a long claim stays out of `stale`)
  queue.py release Q --who NAME               every item NAME holds -> ready (a worker that ends early)
  queue.py stale Q --minutes 90               claims older than that -> ready (a worker that died)
  queue.py reopen Q KEY [KEY...] --note TEXT  done -> ready (a shared component changed under it)
  queue.py status Q [--json]                  counts by state and by owner, min ssim of done items

Exit codes: 0 ok, 1 nothing to claim, 2 bad input, 3 refused (wrong owner, ssim under the bar).
"""
import argparse, fcntl, json, os, sys, time

STATES = ("wait", "ready", "claimed", "done")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


class Q:
    def __init__(self, path):
        self.path = path
        self.lock = open(path + ".lock", "a+")

    def __enter__(self):
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.d = json.load(open(self.path)) if os.path.exists(self.path) else {"bar": 0.998, "items": {}}
        return self.d

    def __exit__(self, et, ev, tb):
        if et is None:
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.d, f, indent=1, sort_keys=True)
            os.replace(tmp, self.path)
        fcntl.flock(self.lock, fcntl.LOCK_UN)


def item(key, state):
    return {"state": state, "who": None, "at": now(), "ssim": None, "node": None, "notes": []}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd")
    p.add_argument("queue")
    p.add_argument("keys", nargs="*")
    p.add_argument("--items")
    p.add_argument("--state", default="ready", choices=STATES[:2])
    p.add_argument("--who")
    p.add_argument("--n", type=int, default=1)
    p.add_argument("--prefix", default="")
    p.add_argument("--ssim", type=float)
    p.add_argument("--node")
    p.add_argument("--note", default="")
    p.add_argument("--bar", type=float)
    p.add_argument("--minutes", type=float, default=90)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    c = a.cmd
    with Q(a.queue) as d:
        it = d["items"]
        if a.bar is not None and c == "init":
            d["bar"] = a.bar
        if c in ("init", "add"):
            keys = list(a.keys)
            if a.items:
                keys += [l.strip() for l in open(a.items) if l.strip() and not l.startswith("#")]
            new = [k for k in keys if k not in it]
            for k in new:
                it[k] = item(k, a.state)
            print(f"{len(new)} added, {len(it)} in all")
            return 0
        if c == "ready":
            n = 0
            for k in a.keys:
                if it.get(k, {}).get("state") == "wait":
                    it[k].update(state="ready", at=now()); n += 1
            print(f"{n} ready")
            return 0
        if c == "hold":
            # ready -> wait with a note: a ruling took the frame's subject off the build (24 Nov 2026: pet sprites)
            if not a.note:
                print("--note needed (why the item waits)", file=sys.stderr); return 2
            n, busy = 0, []
            for k in a.keys:
                v = it.get(k)
                if v and v["state"] == "ready":
                    v.update(state="wait", at=now()); v["notes"].append(f"{now()} hold: {a.note}"); n += 1
                elif v and v["state"] in ("claimed", "done"):
                    busy.append(f"{k} ({v['state']}, {v['who']})")
            print(f"{n} held")
            if busy:
                print("not held, ask the owner: " + ", ".join(busy), file=sys.stderr); return 3
            return 0
        if c == "claim":
            if not a.who:
                print("--who needed", file=sys.stderr); return 2
            free = sorted((v["at"], k) for k, v in it.items() if v["state"] == "ready" and k.startswith(a.prefix))
            got = [k for _, k in free[: a.n]]
            for k in got:
                it[k].update(state="claimed", who=a.who, at=now())
            print("\n".join(got))
            return 0 if got else 1
        if c in ("done", "fail"):
            if len(a.keys) != 1 or not a.who:
                print("one KEY and --who needed", file=sys.stderr); return 2
            k = a.keys[0]
            v = it.get(k)
            if not v or v["state"] != "claimed" or v["who"] != a.who:
                print(f"{k}: not claimed by {a.who} ({v and v['state']}, {v and v['who']})", file=sys.stderr); return 3
            if c == "done":
                bar = d.get("bar", 0.998)
                if a.ssim is None or a.ssim < bar:
                    print(f"{k}: ssim {a.ssim} under the bar {bar}; keep working or `fail` it", file=sys.stderr); return 3
                v.update(state="done", ssim=a.ssim, node=a.node, at=now())
            else:
                v.update(state="ready", who=None, at=now())
                v["notes"].append(f"{now()} {a.who}: {a.note}")
            print(f"{k} {v['state']}")
            return 0
        if c == "touch":
            ks = [k for k, v in it.items() if v["state"] == "claimed" and v["who"] == a.who]
            for k in ks:
                it[k]["at"] = now()
            print(f"{len(ks)} touched")
            return 0
        if c == "release":
            ks = [k for k, v in it.items() if v["state"] == "claimed" and v["who"] == a.who]
            for k in ks:
                it[k].update(state="ready", who=None, at=now())
            print(f"{len(ks)} released")
            return 0
        if c == "stale":
            cut = time.time() - a.minutes * 60
            ks = [k for k, v in it.items() if v["state"] == "claimed"
                  and time.mktime(time.strptime(v["at"][:19], "%Y-%m-%dT%H:%M:%S")) < cut]
            for k in ks:
                it[k]["notes"].append(f"{now()} stale claim of {it[k]['who']} released")
                it[k].update(state="ready", who=None, at=now())
            print(f"{len(ks)} stale released")
            return 0
        if c == "reopen":
            n = 0
            for k in a.keys:
                if it.get(k, {}).get("state") == "done":
                    it[k].update(state="ready", who=None, ssim=None, at=now())
                    it[k]["notes"].append(f"{now()} reopened: {a.note}"); n += 1
            print(f"{n} reopened")
            return 0
        if c == "status":
            by = {s: 0 for s in STATES}
            own = {}
            for v in it.values():
                by[v["state"]] += 1
                if v["state"] == "claimed":
                    own[v["who"]] = own.get(v["who"], 0) + 1
            ss = [v["ssim"] for v in it.values() if v["state"] == "done"]
            out = {"bar": d.get("bar"), "total": len(it), "states": by, "claimed_by": own,
                   "min_ssim_done": min(ss) if ss else None}
            print(json.dumps(out, indent=None if not a.json else 1))
            return 0
    print(f"unknown command {c}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
