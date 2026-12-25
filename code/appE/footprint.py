"""Idle memory of a whole process tree, for Appendix E, Table E-1.

    python footprint.py --runs 20 --idle-s 12 -- your_app.exe --flag   # launch, wait idle, sample, kill; repeat
    python footprint.py --pid 1234 [--extra-pid 5678]                   # sample an already running tree once

For every process in the tree it reads three numbers with psutil: working set, private bytes (commit)
and unique set size (USS). It sums each across the tree and by process group. Sum USS, not working sets:
a working-set sum counts every shared DLL page once per process (Chapter 32).

A launched run waits `--idle-s` seconds, samples at one third and at the end of that wait, and reports the
second sample. "Cold" here is process-cold, not boot-cold: the file cache is not emptied.
Use `--extra-pid` for a process that belongs to the set but not to the tree, such as a broker started
separately. Reading USS of another user's or an elevated process needs the same rights.
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time

import psutil

FIELDS = ("ws_mb", "private_mb", "uss_mb")


def kind(p: psutil.Process) -> str:
    """Process group: the image name, and for WebView2 also its --type (renderer, gpu-process, ...)."""
    try:
        name = p.name().lower()
        if name == "msedgewebview2.exe":
            t = next((a.split("=", 1)[1] for a in p.cmdline() if a.startswith("--type=")), "browser")
            return f"webview2:{t}"
        return name.removesuffix(".exe")
    except psutil.Error:
        return "gone"


def mem(p: psutil.Process) -> dict:
    row = {"pid": p.pid, "kind": kind(p)}
    try:
        mi = p.memory_info()
        row["ws_mb"] = round(mi.rss / 2**20, 1)
        row["private_mb"] = round(getattr(mi, "private", getattr(mi, "vms", 0)) / 2**20, 1)
        try:
            row["uss_mb"] = round(p.memory_full_info().uss / 2**20, 1)
        except psutil.Error:
            row["uss_mb"] = None
    except psutil.Error as e:
        row["error"] = type(e).__name__
    return row


def snapshot(root_pid: int, extra: list[int]) -> dict:
    root = psutil.Process(root_pid)
    procs = [root, *root.children(recursive=True)] + [psutil.Process(x) for x in extra]
    rows = [mem(p) for p in procs]
    total = {k: round(sum(r.get(k) or 0 for r in rows), 1) for k in FIELDS}
    groups: dict[str, dict] = {}
    for r in rows:
        g = groups.setdefault(r["kind"].split(":")[0], {"n": 0} | {k: 0.0 for k in FIELDS})
        g["n"] += 1
        for k in FIELDS:
            g[k] = round(g[k] + (r.get(k) or 0), 1)
    return {"total": total, "groups": groups, "processes": rows}


def kill_tree(pid: int) -> None:
    try:
        root = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return
    procs = root.children(recursive=True) + [root]
    for p in procs:
        try:
            p.kill()
        except psutil.Error:
            pass
    psutil.wait_procs(procs, timeout=10)


def one_run(cmd: list[str], idle_s: float, extra: list[int]) -> dict:
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(idle_s / 3)
        a = snapshot(p.pid, extra)
        time.sleep(idle_s * 2 / 3)
        b = snapshot(p.pid, extra)
    finally:
        kill_tree(p.pid)
    return {"sample_a": a["total"], "sample_b": b}


def summarise(runs: list[dict]) -> dict:
    """Medians of the per-run sums, and of each group. A total need not equal the sum of group medians."""
    def med(vals):
        vals = [v for v in vals if v is not None]
        return round(statistics.median(vals), 1) if vals else None
    out = {"runs": len(runs), "total": {k: med([r["sample_b"]["total"][k] for r in runs]) for k in FIELDS}}
    names = sorted({g for r in runs for g in r["sample_b"]["groups"]})
    out["groups"] = {g: {k: med([r["sample_b"]["groups"].get(g, {}).get(k) for r in runs]) for k in FIELDS}
                     for g in names}
    out["max_a_b_difference_uss_mb"] = round(max(abs(r["sample_b"]["total"]["uss_mb"] - r["sample_a"]["uss_mb"])
                                                 for r in runs), 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pid", type=int, help="sample this running process tree once")
    ap.add_argument("--extra-pid", type=int, action="append", default=[], help="add a process outside the tree")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--idle-s", type=float, default=12)
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="-- command to launch for each run")
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if a.pid:
        print(json.dumps(snapshot(a.pid, a.extra_pid), indent=1))
        return 0
    if not cmd:
        ap.error("give --pid or a command after --")
    runs = [one_run(cmd, a.idle_s, a.extra_pid) for _ in range(a.runs)]
    print(json.dumps({"summary": summarise(runs), "runs": runs}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
