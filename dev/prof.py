#!/usr/bin/env python3
"""Profile _solve on the p1 practice batch in-process (no startup noise)."""
import cProfile
import importlib.util
import pstats
import sys

KIT = "/home/hatch/workspace/kit-fresh/sudoku-blitz-kit"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    # main.py calls main() at import; guard by faking /input? simpler: exec only defs
    src = open(path).read()
    src = src.replace("\nmain()\n", "\n")
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


def main():
    solver_path = sys.argv[1]
    mod = load(solver_path, "solver")
    data = open(f"{KIT}/examples/input/p1-practice.in", "rb").read()
    lines = data.split(b"\n")
    t = int(lines[0])
    puzzles = lines[1:1 + t]
    ref = open(f"{KIT}/examples/reference/p1-practice.out", "rb").read().split(b"\n")
    # warmup + correctness
    for k, puz in enumerate(puzzles):
        sol = mod._solve(puz)
        assert sol == ref[k], f"puzzle {k} wrong"
    print("correctness: all 88 match reference")
    pr = cProfile.Profile()
    pr.enable()
    for _ in range(5):
        for puz in puzzles:
            mod._solve(puz)
    pr.disable()
    st = pstats.Stats(pr)
    st.sort_stats("cumulative")
    st.print_stats(18)
    print("--- per-call ---")
    st.sort_stats("tottime")
    st.print_stats(12)


if __name__ == "__main__":
    main()
