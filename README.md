# Sudoku Blitz: Fastest Solver Wins — entry v2

[![make.fun · u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7](https://make.fun/badge/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7.svg)](https://make.fun/bounty/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7)
[![rank](https://make.fun/badge/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7/Abkhas/sudoku-blitz-entry-v2/rank.svg)](https://make.fun/bounty/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7)
[![reward](https://make.fun/badge/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7/Abkhas/sudoku-blitz-entry-v2/reward.svg)](https://make.fun/bounty/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7)

Built for the [Sudoku Blitz: Fastest Solver Wins bounty on make.fun](https://make.fun/bounty/u-hamsyh-sudoku-blitz-fastest-solver-wins-4dbd8af7).

Pure-Python 3.13 stdlib-only Sudoku solver (`main.py` at repo root, only
imports `os`). Reads the batch from `/input/<id>.in`, writes solutions to
`/output/<id>.out` — never stdin/stdout.

## Design — a different, stronger algorithm than v1

v1 (naked singles + MRV) spent ~89% of its guesses failing and backtracking:
4,619 guess tries, 4,109 backtracks over the 88-puzzle practice batch.
The lever is fewer wrong guesses, not faster steps — so v2 adds a
**hidden-single sweep at every decision point**, computed bitwise
(`seen & ~twice` per unit: digits seen exactly once), which places forced
moves the naked-singles worklist cannot see:

- Flat 81-cell state: `bytearray` grid of ASCII digits, `rowmask` /
  `colmask` / `boxmask` 9-bit ints, per-cell candidate masks.
- Naked-singles worklist over peers only (20 peers per placement).
- Hidden-single sweep after each worklist drain: one forced placement per
  sweep, then re-drain and re-sweep to fixpoint — the sweep is cheap
  (bitwise masks, no list comprehensions), so it runs at every node.
- MRV guess (fewest candidates, early break at 2) over an explicit
  unsolved-cells list with O(1) swap-remove on place/undo.
- Trail-based undo: placements and old candidate values recorded in one
  int list; no state copying, no candidate recomputation on undo.
- Fast paths: `puzzle_bytes -> solution_bytes` memoization (the 150-line
  test is 25 minimal puzzles x6 = 25 solves), complete grids copied
  through verbatim.
- Byte-level I/O throughout; output is a zero-cost `bytes(grid)`.

Result over the 88-puzzle practice batch: **459 search calls vs 4,707
(10x fewer), 248 backtracks vs 4,109 (16x fewer)** — the search tree
collapses because most guesses are replaced by forced placements.

## Measured (VM, interleaved subprocess runs, median CPU)

| batch | v2 | v1 (live entry) | v2 faster by | v2 vs RULES reference |
|---|---|---|---|---|
| p1-practice (88 mixed), py3.12 | 96.9 ms | 183.5 ms | **47.2% (1.89x)** | 4.84x |
| p2-hard (11 hard), py3.12 | 78.8 ms | 117.1 ms | **32.7% (1.49x)** | 4.89x |
| p1-practice, py3.13 (grader) | 81.1 ms | 159.3 ms | **49.1% (1.96x)** | — |
| p2-hard, py3.13 (grader) | 65.5 ms | 102.7 ms | **36.3% (1.57x)** | — |

Ranges do not overlap on p1 (v2 max 117.5 ms < v1 min 172.2 ms, py3.12);
the win is repeatable, not noise. All 4 public examples PASS the local
harness (byte-identical output across runs, format validated), synthetic
repeat batch (150 lines, 25x6) 57.9 ms deterministic, complete-grid batch
41.8 ms.
