import os
import sys

sys.setrecursionlimit(10000)

# Combination tables: for run length k and clue sum s, every subset of
# digits 1..9 of size k summing to s, as a bitmask with bit d for digit d.
# Indexed by k * 46 + s.  Built once at start-up from the 512 subsets.
COMBOS = [[] for _ in range(460)]
UNION = [0] * 460
for _m in range(512):
    _mask = _m << 1
    _k = _m.bit_count()
    if _k < 2:
        continue
    _s = 0
    _d = 1
    _x = _m
    while _x:
        if _x & 1:
            _s += _d
        _d += 1
        _x >>= 1
    _i = _k * 46 + _s
    COMBOS[_i].append(_mask)
    UNION[_i] |= _mask
COMBOS = [tuple(c) for c in COMBOS]
FULL = 0x3FE
POP = [i.bit_count() for i in range(1024)]


def solve_puzzle(lines):
    rows = [line.split(b" ") for line in lines]
    nrows = len(rows)
    ncols = len(rows[0])
    grid = []
    across_clues = []
    down_clues = []
    dot_pos = []  # per line: list of (char position, cell id)
    n = 0
    for r in range(nrows):
        grow = []
        dots = []
        pos = 0
        for c, tok in enumerate(rows[r]):
            if tok == b".":
                grow.append(n)
                dots.append((pos, n))
                n += 1
            else:
                grow.append(-1)
                down_s, _, across_s = tok.partition(b"\\")
                if down_s:
                    down_clues.append((r, c, int(down_s)))
                if across_s:
                    across_clues.append((r, c, int(across_s)))
            pos += len(tok) + 1
        grid.append(grow)
        dot_pos.append(dots)

    run_cells = []
    run_combos = []
    cell_across = [-1] * n
    cell_down = [-1] * n
    dom0 = [FULL] * n

    for r, c, s in across_clues:
        cells = []
        cc = c + 1
        grow = grid[r]
        while cc < ncols and grow[cc] >= 0:
            cells.append(grow[cc])
            cc += 1
        idx = len(run_cells)
        key = len(cells) * 46 + s
        run_cells.append(tuple(cells))
        run_combos.append(COMBOS[key])
        union = UNION[key]
        for cell in cells:
            cell_across[cell] = idx
            dom0[cell] &= union
    for r, c, s in down_clues:
        cells = []
        rr = r + 1
        while rr < nrows and grid[rr][c] >= 0:
            cells.append(grid[rr][c])
            rr += 1
        idx = len(run_cells)
        key = len(cells) * 46 + s
        run_cells.append(tuple(cells))
        run_combos.append(COMBOS[key])
        union = UNION[key]
        for cell in cells:
            cell_down[cell] = idx
            dom0[cell] &= union

    nruns = len(run_cells)

    def propagate(dom, stack):
        inq = bytearray(nruns)
        for r in stack:
            inq[r] = 1
        while stack:
            r = stack.pop()
            inq[r] = 0
            cells = run_cells[r]
            assigned = 0
            union_all = 0
            for cell in cells:
                d = dom[cell]
                if not d:
                    return False
                union_all |= d
                if not d & (d - 1):
                    if assigned & d:
                        return False
                    assigned |= d
            allowed = 0
            inter = FULL
            feasible = False
            for m in run_combos[r]:
                if m & assigned != assigned or m & ~union_all:
                    continue
                for cell in cells:
                    if not dom[cell] & m:
                        break
                else:
                    allowed |= m
                    inter &= m
                    feasible = True
                    if allowed == union_all and inter == assigned:
                        break
            if not feasible:
                return False
            # Digits every feasible combination needs, when only one cell
            # of the run can still take them, are forced into that cell.
            forced = None
            must = inter & ~assigned
            while must:
                bit = must & -must
                must ^= bit
                only = -1
                for cell in cells:
                    if dom[cell] & bit:
                        if only >= 0:
                            only = -2
                            break
                        only = cell
                if only == -1:
                    return False
                if only >= 0:
                    if forced is None:
                        forced = {}
                    if only in forced:
                        return False
                    forced[only] = bit
            push = stack.append
            for cell in cells:
                d = dom[cell]
                nd = d & allowed
                if d & (d - 1):
                    nd &= ~assigned
                if forced is not None:
                    bit = forced.get(cell)
                    if bit is not None:
                        nd &= bit
                if not nd:
                    return False
                if nd != d:
                    dom[cell] = nd
                    other = cell_across[cell]
                    if other >= 0 and not inq[other]:
                        inq[other] = 1
                        push(other)
                    other = cell_down[cell]
                    if other >= 0 and not inq[other]:
                        inq[other] = 1
                        push(other)
        return True

    state = {"nodes": 0, "limit": 400, "attempt": 0}

    def search(dom, stack):
        state["nodes"] += 1
        if state["nodes"] > state["limit"]:
            raise TimeoutError
        if not propagate(dom, stack):
            return None
        best = -1
        best_n = 10
        best_d = 0
        for i, d in enumerate(dom):
            cnt = POP[d]
            if 1 < cnt < best_n:
                best = i
                best_n = cnt
                best_d = d
                if cnt == 2:
                    break
        if best < 0:
            return dom
        seed = [cell_across[best], cell_down[best]]
        bits = []
        m = best_d
        while m:
            bit = m & -m
            m ^= bit
            bits.append(bit)
        attempt = state["attempt"]
        if attempt:
            # Deterministic reshuffle on restart, to escape a bad
            # digit ordering without giving up reproducibility.
            shift = (attempt + best) % len(bits)
            bits = bits[shift:] + bits[:shift]
            if attempt & 1:
                bits.reverse()
        for bit in bits:
            nd = dom.copy()
            nd[best] = bit
            got = search(nd, list(seed))
            if got is not None:
                return got
        return None

    dom = None
    while dom is None:
        state["nodes"] = 0
        try:
            dom = search(dom0.copy(), list(range(nruns)))
        except TimeoutError:
            state["attempt"] += 1
            if state["attempt"] > 24:
                raise
            state["limit"] *= 2
    out_lines = []
    for r in range(nrows):
        ba = bytearray(lines[r])
        for pos, cell in dot_pos[r]:
            ba[pos] = 48 + (dom[cell].bit_length() - 1)
        out_lines.append(bytes(ba))
    return b"\n".join(out_lines)


def solve_batch(data):
    text = data.strip(b"\n")
    if not text:
        return b""
    parts = [solve_puzzle(block.split(b"\n")) for block in text.split(b"\n\n")]
    return b"\n\n".join(parts) + b"\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    name = None
    for cand in names:
        if cand.endswith(".in"):
            name = cand
            break
    if name is None:
        sys.stdout.buffer.write(solve_batch(sys.stdin.buffer.read()))
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    result = solve_batch(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
