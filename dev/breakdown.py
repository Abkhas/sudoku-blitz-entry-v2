#!/usr/bin/env python3
"""Per-puzzle timing breakdown for the p1 practice batch (in-process)."""
import sys
import time

KIT = "/home/hatch/workspace/kit-fresh/sudoku-blitz-kit"


def load(path):
    src = open(path).read().replace("\nmain()\n", "\n")
    mod = {}
    exec(compile(src, path, "exec"), mod)
    return mod


def main():
    mod = load(sys.argv[1])
    data = open(f"{KIT}/examples/input/p1-practice.in", "rb").read()
    lines = data.split(b"\n")
    t = int(lines[0])
    puzzles = lines[1:1 + t]
    ref = open(f"{KIT}/examples/reference/p1-practice.out", "rb").read().split(b"\n")
    rows = []
    for k, puz in enumerate(puzzles):
        nclues = 81 - puz.count(b".")
        t0 = time.process_time()
        for _ in range(5):
            sol = mod["_solve"](puz)
        dt = (time.process_time() - t0) / 5 * 1000
        assert sol == ref[k], f"puzzle {k} wrong"
        rows.append((dt, k, nclues))
    rows.sort(reverse=True)
    total = sum(r[0] for r in rows)
    print(f"total per-pass: {total:.1f}ms over {t} puzzles")
    print("top 15 slowest (ms, idx, clues):")
    for dt, k, nc in rows[:15]:
        print(f"  {dt:7.2f}  #{k:2d}  clues={nc}")
    print(f"top 10 share: {sum(r[0] for r in rows[:10])/total*100:.0f}%")
    print(f"top 20 share: {sum(r[0] for r in rows[:20])/total*100:.0f}%")
    print(f"median puzzle: {sorted(r[0] for r in rows)[t//2]:.2f}ms")


if __name__ == "__main__":
    main()
