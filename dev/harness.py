#!/usr/bin/env python3
"""Sudoku Blitz test harness — runs main.py exactly as the grader does.

For each kit example case (ex1-brief, ex2-mixed, p1-practice, p2-hard):
  - copies examples/input/<id>.in to /input/<id>.in (grader layout)
  - runs `python3 -P -s <solver>` with stdin CLOSED, cwd = solver dir
  - measures wall time (monotonic) and process CPU (RUSAGE_CHILDREN delta)
  - runs twice, requires byte-identical /output/<id>.out
  - compares to examples/reference/<id>.out byte-for-byte
  - validates format line-by-line: T lines, 81 digits each, no spaces/dots,
    clues preserved, rows/cols/boxes 1-9 once, order preserved
  - checks the 0.9 s wall cap (600 ms for ex1/ex2 per manifest)

Usage:
  harness.py <solver.py> [--cases ex1-brief,ex2-mixed,p1-practice,p2-hard]
                         [--repeat N]  # repeat each case N times for timing
                         [--no-clean]  # leave /input /output in place
"""
import os
import resource
import shutil
import subprocess
import sys
import time

KIT = os.path.expanduser(
    "/home/hatch/workspace/kit-fresh/sudoku-blitz-kit"
)
CASES = {
    "ex1-brief": 600,
    "ex2-mixed": 600,
    "p1-practice": 900,
    "p2-hard": 900,
}


def cpu_now():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return u.ru_utime + u.ru_stime


def validate(inp_bytes, out_bytes):
    """Return list of problems; [] means the output is fully valid."""
    problems = []
    lines = inp_bytes.split(b"\n")
    t = int(lines[0])
    puzzles = lines[1:1 + t]
    out_lines = out_bytes.split(b"\n")
    # trailing LF produces a final empty element; drop trailing empties
    while out_lines and out_lines[-1] == b"":
        out_lines.pop()
    if len(out_lines) != t:
        problems.append(f"line count {len(out_lines)} != T {t}")
        return problems
    for k, (puz, sol) in enumerate(zip(puzzles, out_lines)):
        if len(sol) != 81:
            problems.append(f"line {k}: length {len(sol)} != 81")
            continue
        if b" " in sol or b"." in sol:
            problems.append(f"line {k}: spaces/dots left in solution")
            continue
        if not all(48 < c < 58 for c in sol):
            problems.append(f"line {k}: non-digit chars")
            continue
        for i, ch in enumerate(puz):
            if ch != 46 and ch != sol[i]:
                problems.append(f"line {k}: clue at cell {i} not kept")
                break
        for u in range(9):
            row = sol[u * 9:u * 9 + 9]
            if sorted(row) != [49, 50, 51, 52, 53, 54, 55, 56, 57]:
                problems.append(f"line {k}: row {u} invalid")
                break
            col = sol[u::9]
            if sorted(col) != [49, 50, 51, 52, 53, 54, 55, 56, 57]:
                problems.append(f"line {k}: col {u} invalid")
                break
        for b in range(9):
            br, bc = (b // 3) * 3, (b % 3) * 3
            box = bytes(sol[(br + r) * 9 + bc + c] for r in range(3) for c in range(3))
            if sorted(box) != [49, 50, 51, 52, 53, 54, 55, 56, 57]:
                problems.append(f"line {k}: box {b} invalid")
                break
    return problems


def run_once(solver, case_id):
    in_path = f"/input/{case_id}.in"
    out_path = f"/output/{case_id}.out"
    if os.path.exists(out_path):
        os.remove(out_path)
    t0 = time.monotonic()
    c0 = cpu_now()
    p = subprocess.run(
        ["python3", "-P", "-s", solver],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        cwd=os.path.dirname(os.path.abspath(solver)),
    )
    wall = time.monotonic() - t0
    cpu = cpu_now() - c0
    out = open(out_path, "rb").read() if os.path.exists(out_path) else None
    return wall, cpu, p.returncode, p.stderr.decode(errors="replace"), out


def main():
    solver = os.path.abspath(sys.argv[1])
    cases = list(CASES)
    repeat = 1
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--cases":
            cases = sys.argv[i + 1].split(",")
            i += 2
        elif sys.argv[i] == "--repeat":
            repeat = int(sys.argv[i + 1])
            i += 2
        else:
            i += 1
    overall_ok = True
    for case_id in cases:
        cap_ms = CASES[case_id]
        src = os.path.join(KIT, "examples", "input", f"{case_id}.in")
        ref = open(os.path.join(KIT, "examples", "reference", f"{case_id}.out"), "rb").read()
        inp = open(src, "rb").read()
        os.makedirs("/input", exist_ok=True)
        os.makedirs("/output", exist_ok=True)
        for d in ("/input", "/output"):
            for f in os.listdir(d):
                os.remove(os.path.join(d, f))
        shutil.copyfile(src, f"/input/{case_id}.in")
        walls, cpus = [], []
        outs = []
        rc = 0
        err = ""
        for _ in range(repeat):
            wall, cpu, rc, err, out = run_once(solver, case_id)
            walls.append(wall)
            cpus.append(cpu)
            outs.append(out)
        det = all(o == outs[0] for o in outs)
        match = outs[0] == ref if outs[0] is not None else False
        probs = validate(inp, outs[0]) if outs[0] is not None else ["no output file"]
        ok = (rc == 0 and det and match and not probs
              and max(walls) * 1000 <= cap_ms)
        overall_ok &= ok
        print(f"{case_id}: T={int(inp.split(chr(10).encode())[0])} "
              f"wall={min(walls)*1000:.1f}..{max(walls)*1000:.1f}ms "
              f"cpu={min(cpus)*1000:.1f}..{max(cpus)*1000:.1f}ms "
              f"cap={cap_ms}ms rc={rc} deterministic={det} "
              f"ref_match={match} valid={not probs} -> {'PASS' if ok else 'FAIL'}")
        if err.strip():
            print(f"  stderr: {err.strip()[:500]}")
        for p in probs[:5]:
            print(f"  problem: {p}")
        if not match and outs[0] is not None:
            rl = ref.split(b"\n")
            ol = outs[0].split(b"\n")
            for k, (a, b) in enumerate(zip(rl, ol)):
                if a != b:
                    print(f"  first diff line {k}: ref={a[:40]} got={b[:40]}")
                    break
    print("OVERALL:", "PASS" if overall_ok else "FAIL")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
