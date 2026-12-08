#!/usr/bin/env python3
"""Interleaved A/B: alternate main.py and reference.py on p1, report ratio
of median CPU. Also builds synthetic batches:
  - synth-repeat.in: 25 distinct p1 puzzles x6 shuffled (mimics f09, 150 lines)
  - synth-complete.in: 88 p1 solutions as complete grids + 10 one-dot grids
Runs main.py on them twice (determinism) and times.
"""
import os
import random
import resource
import shutil
import statistics
import subprocess
import sys
import time

KIT = os.path.expanduser(
    "/home/hatch/workspace/kit-fresh/sudoku-blitz-kit"
)
DEV = os.path.dirname(os.path.abspath(__file__))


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
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, cwd=os.path.dirname(os.path.abspath(solver)),
    )
    return time.monotonic() - t0, cpu_now() - c0, p.returncode


def setup(case_id, content):
    os.makedirs("/input", exist_ok=True)
    os.makedirs("/output", exist_ok=True)
    for d in ("/input", "/output"):
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    open(f"/input/{case_id}.in", "wb").write(content)


def main():
    main_py = os.path.join(DEV, "main.py")
    ref_py = os.path.join(DEV, "reference.py")
    p1 = open(f"{KIT}/examples/input/p1-practice.in", "rb").read()
    setup("p1-practice", p1)
    a, b = [], []
    for _ in range(7):
        _, c, rc = run_once(main_py, "p1-practice")
        assert rc == 0
        a.append(c * 1000)
        _, c, rc = run_once(ref_py, "p1-practice")
        assert rc == 0
        b.append(c * 1000)
    ma, mb = statistics.median(a), statistics.median(b)
    print(f"interleaved p1: main median={ma:.1f}ms ref median={mb:.1f}ms ratio={mb/ma:.2f}x")

    # synthetic f09-style: 25 distinct puzzles x6, shuffled
    lines = p1.split(b"\n")
    puzzles = lines[1:89]
    rng = random.Random(42)
    sel = rng.sample(puzzles, 25)
    batch = [p for p in sel for _ in range(6)]
    rng.shuffle(batch)
    content = b"150\n" + b"\n".join(batch) + b"\n"
    setup("synth-repeat", content)
    outs = []
    times = []
    for _ in range(3):
        w, c, rc = run_once(main_py, "synth-repeat")
        assert rc == 0
        outs.append(open("/output/synth-repeat.out", "rb").read())
        times.append(c * 1000)
    # verify repeats agree: lines for the same puzzle must be identical
    ol = outs[0].split(b"\n")
    ok = all(ol[i] == ol[j] for i in range(0, 150, 6) for j in range(i, i + 6) if False)
    # proper check: group by puzzle
    by_puz = {}
    good = True
    for puz, sol in zip(batch, ol):
        if puz in by_puz and by_puz[puz] != sol:
            good = False
        by_puz[puz] = sol
    print(f"synth-repeat (150 lines, 25x6): cpu median={statistics.median(times):.1f}ms "
          f"deterministic={outs[0]==outs[1]==outs[2]} repeats_consistent={good} "
          f"distinct_solutions={len(set(ol))}")

    # synthetic complete grids: 88 solutions + 10 one-dot
    sols = open(f"{KIT}/examples/reference/p1-practice.out", "rb").read().split(b"\n")[:88]
    one_dot = []
    for s in sols[:10]:
        b = bytearray(s)
        b[40] = 46
        one_dot.append(bytes(b))
    all_lines = sols + one_dot
    content = f"{len(all_lines)}\n".encode() + b"\n".join(all_lines) + b"\n"
    setup("synth-complete", content)
    outs = []
    times = []
    for _ in range(3):
        w, c, rc = run_once(main_py, "synth-complete")
        assert rc == 0
        outs.append(open("/output/synth-complete.out", "rb").read())
        times.append(c * 1000)
    exp = b"\n".join(sols + sols[:10]) + b"\n"
    print(f"synth-complete (88 complete + 10 one-dot): cpu median={statistics.median(times):.1f}ms "
          f"deterministic={outs[0]==outs[1]==outs[2]} matches_expected={outs[0]==exp}")


if __name__ == "__main__":
    main()
