import os

# --- module-level tables (a few KB, built once at import) ---
POPCT = [i.bit_count() for i in range(512)]
BITIDX = [0] * 512
for _d in range(9):
    BITIDX[1 << _d] = _d
ROW = [i // 9 for i in range(81)]
COL = [i % 9 for i in range(81)]
BOX = [(i // 27) * 3 + (i % 9) // 3 for i in range(81)]
PEERCODE = [81 + (p << 9) for p in range(81)]
PEERS = []
for _i in range(81):
    _r, _c = ROW[_i], COL[_i]
    _ps = [_r * 9 + _k for _k in range(9) if _k != _c]
    _ps += [_k * 9 + _c for _k in range(9) if _k != _r]
    _br, _bc = (_r // 3) * 3, (_c // 3) * 3
    for _dr in range(3):
        if _dr == _r % 3:
            continue
        for _dc in range(3):
            if _dc == _c % 3:
                continue
            _ps.append((_br + _dr) * 9 + _bc + _dc)
    PEERS.append(tuple(_ps))
UNITS = []
for _r in range(9):
    UNITS.append(tuple(_r * 9 + _c for _c in range(9)))
for _c in range(9):
    UNITS.append(tuple(_r * 9 + _c for _r in range(9)))
for _br in range(3):
    for _bc in range(3):
        UNITS.append(tuple((_br * 3 + _dr) * 9 + _bc * 3 + _dc
                           for _dr in range(3) for _dc in range(3)))


def _solve(puz):
    popct = POPCT
    bitidx = BITIDX
    row = ROW
    col = COL
    box = BOX
    peers = PEERS
    units = UNITS
    grid = bytearray(81)
    cand = [0] * 81
    rm = [0] * 9
    cm = [0] * 9
    bm = [0] * 9
    for i in range(81):
        ch = puz[i]
        if ch != 46:
            grid[i] = ch
            b = 1 << (ch - 49)
            rm[row[i]] |= b
            cm[col[i]] |= b
            bm[box[i]] |= b
    stack = []
    sappend = stack.append
    spop = stack.pop
    uns = []
    pos = [-1] * 81
    for i in range(81):
        if grid[i] == 0:
            m = (~(rm[row[i]] | cm[col[i]] | bm[box[i]])) & 0x1FF
            cand[i] = m
            if m == 0:
                return None
            pos[i] = len(uns)
            uns.append(i)
            if m & (m - 1) == 0:
                sappend(i)
    # trail records, LIFO. Placement of cell i: int i (0..80).
    # Candidate change of peer p from old cp: int 81 + p*512 + cp.
    trail = []
    tappend = trail.append
    tpop = trail.pop

    def place(i, b, grid=grid, cand=cand, rm=rm, cm=cm, bm=bm, row=row, col=col, box=box, peers=peers, pos=pos, uns=uns, trail=trail, stack=stack, bitidx=BITIDX, sappend=sappend, tappend=tappend):
        grid[i] = 49 + bitidx[b]
        cand[i] = 0
        r = row[i]
        c = col[i]
        bx = box[i]
        rm[r] |= b
        cm[c] |= b
        bm[bx] |= b
        tappend(i)
        _j = pos[i]
        _last = uns[-1]
        uns[_j] = _last
        pos[_last] = _j
        uns.pop()
        pos[i] = -1
        for p in peers[i]:
            cp = cand[p]
            cp2 = cp & ~b
            if cp2 != cp:
                tappend(PEERCODE[p] + cp)
                cand[p] = cp2
                if cp2 == 0:
                    return False
                if cp2 & (cp2 - 1) == 0:
                    sappend(p)
        return True

    def undo(mark, grid=grid, cand=cand, rm=rm, cm=cm, bm=bm, row=row, col=col, box=box, pos=pos, uns=uns, trail=trail, stack=stack):
        n = len(trail)
        while n > mark:
            e = tpop()
            n -= 1
            if e < 81:
                i = e
                b = 1 << (grid[i] - 49)
                r = row[i]
                c = col[i]
                bx = box[i]
                rm[r] &= ~b
                cm[c] &= ~b
                bm[bx] &= ~b
                grid[i] = 0
                cand[i] = (~(rm[r] | cm[c] | bm[bx])) & 0x1FF
                pos[i] = len(uns)
                uns.append(i)
            else:
                e -= 81
                cand[e >> 9] = e & 0x1FF
        del stack[:]

    def hidden_one(units=units, cand=cand, place=place):
        # Scan units for a hidden single (a digit with exactly one place
        # left in a unit). Bitwise: digits seen once = seen & ~twice.
        # Places the first one found. Returns 1 placed, 0 none, -1 dead.
        for unit in units:
            seen = 0
            twice = 0
            for cell in unit:
                m = cand[cell]
                if m:
                    twice |= seen & m
                    seen |= m
            hid = seen & ~twice
            if hid:
                hb = hid & -hid
                for cell in unit:
                    if cand[cell] & hb:
                        if not place(cell, hb):
                            return -1
                        return 1
        return 0

    def search(stack=stack, uns=uns, cand=cand, popct=popct, place=place, hidden_one=hidden_one, undo=undo, trail=trail):
        # Propagate: naked singles worklist, then hidden singles, repeat
        # until neither finds anything. Then MRV guess.
        while True:
            while stack:
                i = spop()
                m = cand[i]
                if m == 0 or m & (m - 1):
                    continue
                if not place(i, m):
                    return False
            if not uns:
                return True
            h = hidden_one()
            if h == 0:
                break
            if h == -1:
                return False
        # MRV guess: fewest candidates, early break at 2
        best = -1
        bestn = 10
        for i in uns:
            n = popct[cand[i]]
            if n < bestn:
                bestn = n
                best = i
                if n == 2:
                    break
        if best == -1:
            return True
        m = cand[best]
        mark = len(trail)
        while m:
            b = m & -m
            m ^= b
            if not place(best, b):
                undo(mark)
                continue
            if search():
                return True
            undo(mark)
        return False

    if search():
        return bytes(grid)
    return None


def main():
    indir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(indir)[0]
    data = open(indir + "/" + name, "rb").read()
    lines = data.split(b"\n")
    t = int(lines[0])
    memo = {}
    out = []
    for k in range(t):
        puz = lines[1 + k]
        sol = memo.get(puz)
        if sol is None:
            if b"." not in puz:
                sol = puz
            else:
                sol = _solve(puz)
            memo[puz] = sol
        out.append(sol)
    open(outdir + "/" + name[:-3] + ".out", "wb").write(b"\n".join(out) + b"\n")


main()
