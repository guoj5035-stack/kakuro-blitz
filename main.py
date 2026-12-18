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
# Clue token -> (down sum, across sum), 0 when absent.  Tokens repeat
# heavily across a batch, so caching skips partition + int parsing.
CLUES = {}


def solve_puzzle(block):
    # One C-level split for the whole block.  Tokens are separated by
    # exactly one space or newline, so a running offset of len+1 per
    # token tracks each dot's absolute position for output patching.
    toks = block.split()
    first_nl = block.find(b"\n")
    if b"  " in block or b"\t" in block or b"\r" in block:
        # Irregular spacing breaks the len+1 offset tracking; recover
        # exact token positions and the first row's token count.
        import re
        positions = [m.start() for m in re.finditer(rb"\S+", block)]
        ncols = len(block[:first_nl].split()) if first_nl >= 0 else len(toks)
    else:
        positions = None
        ncols = block.count(b" ", 0, first_nl) + 1 if first_nl >= 0 else len(toks)
    grid = []  # flat, row-major; cell id or -1
    gappend = grid.append
    across_clues = []
    down_clues = []
    dot_pos = []  # (absolute char position in block, cell id)
    dappend = dot_pos.append
    n = 0
    pos = 0
    r = 0
    c = 0
    clues_get = CLUES.get
    for ti, tok in enumerate(toks):
        if positions is not None:
            pos = positions[ti]
        if tok == b".":
            gappend(n)
            dappend((pos, n))
            n += 1
        else:
            gappend(-1)
            pair = clues_get(tok)
            if pair is None:
                down_s, _, across_s = tok.partition(b"\\")
                try:
                    pair = (int(down_s) if down_s else 0,
                            int(across_s) if across_s else 0)
                except ValueError:
                    return block
                if pair[0] < 0 or pair[1] < 0:
                    return block
                CLUES[tok] = pair
            if pair[0]:
                down_clues.append((r, c, pair[0]))
            if pair[1]:
                across_clues.append((r, c, pair[1]))
        pos += len(tok) + 1
        c += 1
        if c == ncols:
            c = 0
            r += 1
    nrows = r

    run_cells = []
    run_combos = []
    cell_across = [-1] * n
    cell_down = [-1] * n
    dom0 = [FULL] * n

    for r, c, s in across_clues:
        cells = []
        i = r * ncols + c + 1
        end = (r + 1) * ncols
        while i < end and grid[i] >= 0:
            cells.append(grid[i])
            i += 1
        idx = len(run_cells)
        if len(cells) == 1:
            if not 1 <= s <= 9:
                return block
            combos = (1 << s,)
            union = 1 << s
        elif not cells or len(cells) > 9 or s > 45:
            return block
        else:
            key = len(cells) * 46 + s
            combos = COMBOS[key]
            if not combos:
                return block
            union = UNION[key]
        run_cells.append(tuple(cells))
        run_combos.append(combos)
        for cell in cells:
            cell_across[cell] = idx
            dom0[cell] &= union
    total = nrows * ncols
    for r, c, s in down_clues:
        cells = []
        i = (r + 1) * ncols + c
        while i < total and grid[i] >= 0:
            cells.append(grid[i])
            i += ncols
        idx = len(run_cells)
        if len(cells) == 1:
            if not 1 <= s <= 9:
                return block
            combos = (1 << s,)
            union = 1 << s
        elif not cells or len(cells) > 9 or s > 45:
            return block
        else:
            key = len(cells) * 46 + s
            combos = COMBOS[key]
            if not combos:
                return block
            union = UNION[key]
        run_cells.append(tuple(cells))
        run_combos.append(combos)
        for cell in cells:
            cell_down[cell] = idx
            dom0[cell] &= union

    nruns = len(run_cells)
    n_across = len(across_clues)
    # Flatten each run into one tuple unpacked once per visit.  A run
    # with a single combination stores the mask itself instead of a
    # 1-tuple: every domain is already a subset of that mask, so the
    # combination is always feasible and allowed == inter == mask.
    run_data = [
        (cells, combos[0] if len(combos) == 1 else combos)
        for cells, combos in zip(run_cells, run_combos)
    ]

    def propagate(dom, stack, strong):
        # Weak mode (first attempt) skips two costly refinements: the
        # per-cell hit test on combinations and requeueing a run for
        # its own narrowing.  Both only weaken pruning, never soundness
        # (allowed stays a superset, forced digits stay forced), and
        # search validates a fully assigned grid run by run.  If the
        # weak attempt exhausts its node budget, restarts run strong,
        # restoring the full fixpoint for pathological puzzles.
        inq = bytearray(nruns)
        for r in stack:
            inq[r] = 1
        push = stack.append
        pop_stack = stack.pop
        runs = run_data
        while stack:
            r = pop_stack()
            inq[r] = 0
            cells, combos = runs[r]
            assigned = 0
            union_all = 0
            multi = False
            for cell in cells:
                d = dom[cell]
                if not d:
                    return False
                union_all |= d
                if d & (d - 1):
                    multi = True
                elif assigned & d:
                    return False
                else:
                    assigned |= d
            if not multi:
                # Fully assigned: valid only if the digits form one of
                # the run's combinations; nothing left to narrow.
                if type(combos) is int:
                    if assigned != combos:
                        return False
                elif assigned not in combos:
                    return False
                continue
            if type(combos) is int:
                allowed = combos
                inter = combos
            elif strong:
                allowed = 0
                inter = FULL
                feasible = False
                not_union = ~union_all
                for m in combos:
                    if m & not_union or assigned & ~m:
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
            else:
                allowed = 0
                inter = FULL
                feasible = False
                not_union = ~union_all
                for m in combos:
                    if m & not_union or assigned & ~m:
                        continue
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
            # A changed cell requeues its crossing run.  In strong mode
            # the first change also requeues this run once, since
            # narrowing (especially a forced digit) can rule out
            # further combinations of it; weak mode skips that revisit,
            # which measurements showed is usually wasted work.
            # Across runs were built first, so orientation picks the map.
            others = cell_down if r < n_across else cell_across
            not_assigned = ~assigned
            changed = False
            for cell in cells:
                d = dom[cell]
                nd = d & allowed
                if d & (d - 1):
                    nd &= not_assigned
                if not nd:
                    return False
                if nd != d:
                    dom[cell] = nd
                    if strong and not changed:
                        changed = True
                        if not inq[r]:
                            inq[r] = 1
                            push(r)
                    other = others[cell]
                    if other >= 0 and not inq[other]:
                        inq[other] = 1
                        push(other)
            if forced is not None:
                for cell, bit in forced.items():
                    d = dom[cell]
                    nd = d & bit
                    if not nd:
                        return False
                    if nd != d:
                        dom[cell] = nd
                        if strong and not changed:
                            changed = True
                            if not inq[r]:
                                inq[r] = 1
                                push(r)
                        other = others[cell]
                        if other >= 0 and not inq[other]:
                            inq[other] = 1
                            push(other)
        return True

    # nodes, node limit, restart attempt.  Attempt 0 is the weak,
    # cheap propagation with a small budget; attempt 1 repeats with
    # strong propagation in the original digit order; later attempts
    # reshuffle the digit order with a doubling budget.  Large puzzles
    # skip the weak attempt: there its extra search nodes cost more
    # than the cheaper propagation saves.
    state = [0, 120, 0] if n <= 200 else [0, 400, 1]

    def search(dom, stack):
        state[0] += 1
        if state[0] > state[1]:
            raise TimeoutError
        if not propagate(dom, stack, state[2] > 0):
            return None
        best = -1
        best_n = 10
        best_d = 0
        pop = POP
        for i, d in enumerate(dom):
            cnt = pop[d]
            if 1 < cnt < best_n:
                best = i
                best_n = cnt
                best_d = d
                if cnt == 2:
                    break
        if best < 0:
            # Weak propagation is deliberately not run to a full
            # fixpoint, so a fully assigned grid is validated run by
            # run before acceptance; this keeps weak mode sound even
            # where its pruning missed a contradiction.
            for cells, combos in run_data:
                mask = 0
                for cell in cells:
                    mask |= dom[cell]
                if type(combos) is int:
                    if mask != combos:
                        return None
                elif mask not in combos:
                    return None
            return dom
        seed = tuple(x for x in (cell_across[best], cell_down[best]) if x >= 0)
        attempt = state[2]
        if attempt < 2:
            m = best_d
            while m:
                bit = m & -m
                m ^= bit
                nd = dom.copy()
                nd[best] = bit
                got = search(nd, list(seed))
                if got is not None:
                    return got
            return None
        bits = []
        m = best_d
        while m:
            bit = m & -m
            m ^= bit
            bits.append(bit)
        # Deterministic reshuffle on later restarts, to escape a bad
        # digit ordering without giving up reproducibility.
        attempt -= 1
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

    if any(a < 0 and d < 0 for a, d in zip(cell_across, cell_down)):
        return block
    if not all(dom0):
        return block
    dom = None
    while dom is None:
        state[0] = 0
        try:
            dom = search(dom0.copy(), list(range(nruns)))
            if dom is None:
                return block  # exhaustive search: unsolvable
        except TimeoutError:
            state[2] += 1
            if state[2] > 25:
                raise
            state[1] = 400 if state[2] == 1 else state[1] * 2
    ba = bytearray(block)
    for pos, cell in dot_pos:
        ba[pos] = 48 + (dom[cell].bit_length() - 1)
    return bytes(ba)


def solve_batch(data):
    text = data.strip(b"\n")
    if not text:
        return b""
    parts = [solve_puzzle(block) for block in text.split(b"\n\n")]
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
