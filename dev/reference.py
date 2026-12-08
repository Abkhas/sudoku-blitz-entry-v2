#!/usr/bin/env python3
"""Reference solver, as the RULES describe the published reference:
singles (naked: cell with one candidate; hidden: digit with one place in a
unit), then a guess on the cell with the fewest candidates, over 9-bit
candidate masks. Implemented in the straightforward way: rescan-based
propagation, full state copy on each guess, no memoization, no worklist,
no byte-level I/O tricks. Same file I/O contract as main.py.
Used ONLY as the local timing baseline for the 2x bar.
"""
import os

PEERS = []
UNITS = []
for i in range(81):
    r, c = divmod(i, 9)
    peers = set()
    for k in range(9):
        peers.add(r * 9 + k)
        peers.add(k * 9 + c)
    br, bc = (r // 3) * 3, (c // 3) * 3
    for dr in range(3):
        for dc in range(3):
            peers.add((br + dr) * 9 + bc + dc)
    peers.discard(i)
    PEERS.append(sorted(peers))
for r in range(9):
    UNITS.append([r * 9 + c for c in range(9)])
for c in range(9):
    UNITS.append([r * 9 + c for r in range(9)])
for br in range(3):
    for bc in range(3):
        UNITS.append([(br * 3 + dr) * 9 + bc * 3 + dc for dr in range(3) for dc in range(3)])

FULL = 0x1FF


def popcnt(x):
    return bin(x).count("1")


def solve(puz):
    grid = [0] * 81
    cand = [FULL] * 81
    for i, ch in enumerate(puz):
        if ch != ".":
            d = ord(ch) - 49
            grid[i] = d + 1
            cand[i] = 0
            for p in PEERS[i]:
                cand[p] &= ~(1 << d)
    if _search(grid, cand):
        return "".join(str(d) for d in grid)
    return None


def _propagate(grid, cand):
    changed = True
    while changed:
        changed = False
        # naked singles
        for i in range(81):
            if grid[i] == 0:
                c = cand[i]
                if c == 0:
                    return False
                if c & (c - 1) == 0:
                    d = c.bit_length() - 1
                    grid[i] = d + 1
                    cand[i] = 0
                    for p in PEERS[i]:
                        cand[p] &= ~(1 << d)
                    changed = True
        # hidden singles
        for unit in UNITS:
            for d in range(9):
                bit = 1 << d
                places = [i for i in unit if grid[i] == 0 and cand[i] & bit]
                if len(places) == 0:
                    # digit missing from unit entirely -> contradiction unless placed
                    if not any(grid[i] == d + 1 for i in unit):
                        return False
                elif len(places) == 1:
                    i = places[0]
                    grid[i] = d + 1
                    cand[i] = 0
                    for p in PEERS[i]:
                        cand[p] &= ~bit
                    changed = True
    for i in range(81):
        if grid[i] == 0 and cand[i] == 0:
            return False
    return True


def _search(grid, cand):
    if not _propagate(grid, cand):
        return False
    best, bestn = -1, 10
    for i in range(81):
        if grid[i] == 0:
            n = popcnt(cand[i])
            if n < bestn:
                bestn, best = n, i
                if n == 2:
                    break
    if best == -1:
        return True
    m = cand[best]
    for d in range(9):
        if m & (1 << d):
            g2 = grid[:]
            c2 = cand[:]
            g2[best] = d + 1
            c2[best] = 0
            for p in PEERS[best]:
                c2[p] &= ~(1 << d)
            if _search(g2, c2):
                grid[:] = g2
                return True
    return False


def main():
    name = os.listdir("/input")[0]
    data = open("/input/" + name, "rb").read().decode()
    lines = data.split("\n")
    t = int(lines[0])
    out = []
    for k in range(t):
        out.append(solve(lines[1 + k]))
    open("/output/" + name.replace(".in", ".out"), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
