"""Checkpoint 9. Construct subsets, check one-edit edges and count first arrivals."""

from collections import Counter
from math import factorial

from checkpoint5_summary import check
from dictionary_engine import order
from repair_plan import FULL, INSERTS, LABELS, STORE


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def layout(pair, guard, mask):
    """Assemble by original row identity, independently of any proposed order."""
    block = pair["child"]["id"][0]
    parent = pair["parent"]["material"]
    rows, original, sites = [], {}, {}
    extra = 2
    for i, row in enumerate(parent["main"]):
        for insert in INSERTS[block].get(i, []):
            if mask & extra:
                sites[extra] = len(rows)
                rows.append(insert)
            extra <<= 1
        if i == 5 and mask & STORE:
            sites[STORE] = len(rows)
            if block == 56:
                rows.append(["ST", 1, 7])
            else:
                row = ["ST", 0, 3]
        if not guard and i == pair["ablation"]["position"]:
            row = ["SLT", 0, 3, 3] if block == 14 else ["JNZ", 2, 6]
        original[i] = len(rows)
        rows.append(row)
    check(extra == FULL + 1 and 1 <= len(rows) <= 64, "layout size")
    for i, row in enumerate(rows):
        if row[0] == "JNZ":
            target = row[2]
            if isinstance(target, str):
                target = int(target[1:])
            rows[i] = ["JNZ", row[1], original[target]]
    return dict(main=rows, definitions=parent["definitions"]), sites


def apply(source, pos, row, replace):
    """Check the restricted lab-v1 generator and rebase *existing* targets."""
    rows = list(source["main"])
    check(0 <= pos < len(rows) + int(not replace), "edit site")
    if not replace:
        for i, old in enumerate(rows):
            if old[0] == "JNZ" and old[2] >= pos:
                rows[i] = ["JNZ", old[1], old[2] + 1]
    rows[pos : pos + int(replace)] = [row]
    op = row[0]
    limit = {"IMM": 4, "IN": 4, "JNZ": len(rows) + 1}
    regs = row[1:-1] if op in limit else row[1:]
    arity = {"IN": 1, "IMM": 1, "OUT": 1, "JNZ": 1, "ADD": 3, "SLT": 3, "ST": 2, "LD": 2}
    check(len(regs) == arity[op] and all(0 <= r < 8 for r in regs), "registers")
    if op in limit:
        check(0 <= row[-1] < limit[op], "generated operand")
    return dict(main=rows, definitions=source["definitions"])


def graph(pair, guard):
    """All rows and targets in this plan are legal. Fail closed on any mismatch."""
    programs = []
    block = pair["child"]["id"][0]
    for mask in range(FULL + 1):
        dest, sites = layout(pair, guard, mask)
        for bit in bits(mask):
            pos = sites[bit]
            row = dest["main"][pos]
            replace = bit == STORE and block == 14
            result = apply(programs[mask ^ bit], pos, row, replace)
            check(result == dest and result != programs[mask ^ bit], f"edge {mask} {bit}")
        programs.append(dest)
    return programs


def success(row):
    return row["rank"][:3] == [24, 48, 12]


def paths(rows, start=0, ceiling=FULL):
    """Count add-only paths. Absorb at first success, keeping multiplicities."""
    ranks = [order(r, deferred=True) for r in rows]
    ways, viable = Counter({start: 1}), Counter({start: 1})
    best = {start: (0, ())}
    wins, safe = Counter(), Counter()
    edges = Counter()
    stalls = 0
    for mask in range(start, ceiling + 1):
        if mask & ~ceiling or mask & start != start:
            continue
        hit = success(rows[mask])
        if hit:
            distance = (mask ^ start).bit_count()
            wins[distance] += ways[mask]
            safe[distance] += viable[mask]
        can_continue = False
        for bit in bits(ceiling ^ mask):
            nxt = mask | bit
            worse = ranks[nxt] > ranks[mask]
            edges["worse" if worse else "better" if ranks[nxt] < ranks[mask] else "tie"] += 1
            if hit or not ways[mask]:
                continue
            ways[nxt] += ways[mask]
            if not worse:
                viable[nxt] += viable[mask]
                can_continue = True
            losses, seq = best[mask]
            attempt = losses + worse, seq + (bit,)
            if nxt not in best or attempt < best[nxt]:
                best[nxt] = attempt
        stalls += int(not hit and viable[mask] and not can_continue)

    def choose(require_safe):
        candidates = [m for m in best if not require_safe or viable[m]]
        hits = [m for m in candidates if success(rows[m])]

        def preference(m):
            losses, seq = best[m]
            if hits:
                return len(seq), losses, ranks[m], seq
            return ranks[m], len(seq), losses, seq

        selected = min(hits or candidates, key=preference)
        losses, seq = best[selected]
        path = "".join(LABELS[b.bit_length() - 1] for b in seq)
        return dict(mask=selected, path=path, declines=losses, success=bool(hits))

    # Every permutation either stops at its first success or reaches a miss at the top.
    depth = (ceiling ^ start).bit_count()
    complete = sum(n * factorial(depth - d) for d, n in wins.items())
    check(complete + (0 if success(rows[ceiling]) else ways[ceiling]) == factorial(depth), "paths")
    return dict(
        states=1 << depth,
        edges=edges,
        viable_stalls=stalls,
        perfect_states=sum(
            success(rows[m]) for m in range(ceiling + 1) if not m & ~ceiling and m & start == start
        ),
        first_by_steps=+wins,
        nonworsening_by_steps=+safe,
        shortest=choose(False),
        nonworsening=choose(True),
    )
