#!/usr/bin/env python3
"""Median CPU/wall timing for a solver on p1-practice and p2-hard.
Runs each case N times via the harness run_once logic; reports median CPU.
Usage: timeit.py <solver.py> [N=9]
"""
import os
import resource
import shutil
import statistics
import subprocess
import sys
import time

KIT = os.path.expanduser(
    "/home/hatch/workspace/kit-fresh/sudoku-blitz-kit"
)


def cpu_now():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return u.ru_utime + u.ru_stime


def run_once(solver, case_id):
    if os.path.exists(f"/output/{case_id}.out"):
        os.remove(f"/output/{case_id}.out")
    t0 = time.monotonic()
    c0 = cpu_now()
    p = subprocess.run(
        ["python3", "-P", "-s", solver],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        cwd=os.path.dirname(os.path.abspath(solver)),
    )
    return time.monotonic() - t0, cpu_now() - c0, p.returncode


def main():
    solver = os.path.abspath(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 9
    for case_id in ("p1-practice", "p2-hard"):
        src = os.path.join(KIT, "examples", "input", f"{case_id}.in")
        os.makedirs("/input", exist_ok=True)
        os.makedirs("/output", exist_ok=True)
        for d in ("/input", "/output"):
            for f in os.listdir(d):
                os.remove(os.path.join(d, f))
        shutil.copyfile(src, f"/input/{case_id}.in")
        walls, cpus = [], []
        for _ in range(n):
            w, c, rc = run_once(solver, case_id)
            assert rc == 0, f"rc={rc}"
            walls.append(w * 1000)
            cpus.append(c * 1000)
        print(f"{os.path.basename(solver)} {case_id}: "
              f"cpu median={statistics.median(cpus):.1f}ms "
              f"min={min(cpus):.1f} max={max(cpus):.1f} | "
              f"wall median={statistics.median(walls):.1f}ms min={min(walls):.1f}")


if __name__ == "__main__":
    main()
