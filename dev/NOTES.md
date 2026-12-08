# Sudoku Blitz entry v2 — dev notes

## The lever (found by instrumenting v1)

Whole p1 batch, v1: search calls 4,707, guess tries 4,619, backtracks
4,109, placements 23,695, peer iterations 542,792. 89% of guesses fail
and backtrack — the search is dominated by failed subtrees. The lever is
fewer wrong guesses (stronger propagation), not per-step speed.

## Hidden singles — v1 rejected them, v2's bitwise version wins

v1's rejection was for a scan-based implementation (list comprehensions
per unit per digit): gated pass p1 same, p2 slower; root-only pass p1
same, p2 slower. The bitwise sweep (`seen & ~twice`, no list comps) is
cheap enough to run at every decision point:

- hs=0 (v1 family): 222.7 ms in-process, calls 4707, tries 4619, backs 4109
- hs=1 (bitwise sweep): 61.8 ms in-process, calls 459, tries 371, backs 248
  — 3.6x faster, calls 10x fewer, backtracks 16x fewer. All 88 solutions
  match the reference.

Value ordering (freq / LCV) tested and dropped: both slower (217–221 ms)
and more calls (5,274–5,468) than bit order.

Sweep-all variant (place every hidden single found in one pass) tested
and dropped: 4.3% slower on p1 than one-at-a-time + re-drain.

## Final candidate (cand3 = cand1 + `if not uns: return True` before sweep)

Skips the final sweep when the worklist already solved the puzzle:
p1 +2.7%, p2 +1.1% over cand1, provably safe (uns empty ⟺ solved).

## Measured (VM, interleaved subprocess, median CPU)

- py3.12: p1 96.9 ms vs v1 183.5 ms → 47.2% faster; p2 78.8 vs 117.1 → 32.7%
- py3.12 vs RULES reference: p1 4.84x, p2 4.89x (ref 446.4 / 479.6 ms)
- py3.13 (grader): p1 81.1 vs 159.3 → 49.1%; p2 65.5 vs 102.7 → 36.3%
- In-process p1: 65.5 ms vs v1 136.4 ms (2.08x); top puzzle #71 4.31 ms
  (v1's #21 was 11.10 ms); top-10 share 31% (v1: 41%); median puzzle 0.55 ms
- Harness: 4/4 PASS, deterministic, ref_match, wall ≪ caps (p1 92 ms / 900 ms)
- Synth-repeat (150 lines, 25x6): 57.9 ms, deterministic, repeats consistent
- Synth-complete (88 complete + 10 one-dot): 41.8 ms, matches expected

## Kit / repo

- Kit level 166 (fresh tarball sha256 75b9bdae… verified live 9 Dec 2026).
- Entry `main.py` written in-session after `makefun init` (anchor a790fd45).
- Repo `Abkhas/sudoku-blitz-entry-v2`, ≤1 MiB.
