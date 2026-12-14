"""Checkpoint 7 design and inherited observations. These never enter a VM request."""

from checkpoint5_summary import check
from dictionary_cases import LOADS, STAGES, VERSION, Stream
from dictionary_run import u64

ARMS = "ABCD"
ORDERS = ("ABDC", "BCAD", "CDBA", "DACB")
SCHEMA = "algo-evolve.value-pressure/1"
SCOPES = ("engineering", "smoke", "calibration", "experiment")


def manifest(scope, arm, cohort=0):
    check(scope in SCOPES and arm in tuple(ARMS), "unknown pressure arm")
    full = scope == "experiment"
    small = scope == "engineering"
    check(0 <= cohort < (4 if full else 1), "cohort")
    n = 8 if small else 64
    start = 8 * cohort if full else 101
    ids = list(range(start, start + (3 if small else 8)))
    loads = STAGES if full else [4] * 4 if scope == "calibration" else [1, 1, 2, 4, 1]
    slots = len(ids) * len(loads) * n
    return dict(
        schema=SCHEMA,
        mode=scope,
        cohort=cohort,
        order=ORDERS[cohort],
        arm=arm,
        seed=7 if full else 707,
        replicates=ids,
        population=n,
        loads=loads,
        founders="calibration/1" if scope == "calibration" else "lab-v1-empty-8",
        task="dictionary-v1",
        profile="vm32-v1",
        tariff="word-market-v1",
        words=16,
        frame=256,
        lifetime=4096,
        tier_price="off",
        generator=VERSION,
        selection_traces=12,
        diagnostic_traces=4,
        checkpoint_every=2,
        local=arm in "BD",
        deferred=arm in "CD",
        local_domain=7,
        proposal_cap=u64(len(ids) * (n - 1) * (len(loads) - 1)),
        trace_cap=u64(16 * slots),
        search_work_cap=u64(16 * slots * 4096),
        transfer=dict(
            seed=7 if full else 807,
            domain=6 if full else 2,
            loads=LOADS,
            directed=6,
            per_load=64,
            threshold=244,
            work_cap=u64(326 * len(ids) * 4096),
        ),
    )


def design(scope):
    return [
        manifest(scope, a, c) for c in range(4 if scope == "experiment" else 1) for a in ORDERS[c]
    ]


def exposure(specs):
    search = u64(sum(s["trace_cap"] for s in specs))
    transfer = u64(sum(len(s["replicates"]) * 326 for s in specs))
    return dict(
        slots=search // 16,
        attempts=u64(sum(s["proposal_cap"] for s in specs)),
        search=search,
        transfer=transfer,
        work=u64((search + transfer) * 4096),
    )


def validate(spec):
    check(spec == manifest(spec["mode"], spec["arm"], spec["cohort"]), "pressure manifest mismatch")


def sensitivity(trials, i, put=4):
    if any(len(t["after_put"]) < put for t in trials):
        return None
    words = [t["after_put"][put - 1] for t in trials]
    return words[0] != words[i] or words[3 - i] != words[3]


def readout(trials, answers, i):
    # An entry in outputs is valid only for a GET that finished normally.
    return any(
        u and v and u != v and x == u and y == v
        for a, b in ((0, i), (3 - i, 3))
        for x, y, u, v in zip(
            trials[a]["outputs"], trials[b]["outputs"], answers[a], answers[b], strict=True
        )
    )


def inherit(previous, now, birth, used=False):
    """Retain the earliest verified origin even across a later loss or unknown."""
    prior = previous or {}
    event = None
    origin = prior.get("origin")
    if now is None:
        event = "unknown"
    elif now:
        if previous is None:
            event = "founder"
        elif prior["current"] is True:
            event = "inherited"
        elif prior["current"] is None:
            event = "ambiguous"
        elif prior["positive"]:
            event = "restored"
        elif prior["unknown"]:
            event = "ambiguous"
        else:
            event = "origin"
            origin = birth
    elif prior.get("current") is True:
        event = "lost"
    use = prior.get("use")
    if origin and used and use is None:
        use = birth
    return dict(
        current=now,
        positive=bool(now or prior.get("positive")),
        unknown=now is None or prior.get("unknown", False),
        event=event,
        origin=origin,
        use=use,
    )


def paths(world, g, old):
    states = []
    answers = [[a for a in c["answers"] if a is not None] for c in world["probe"]["cases"]]
    for s, slot in enumerate(world["slots"]):
        past = old["paths"][old["children"][s]["receipt"]["parent"]] if g else {}
        ts = slot["trials"][12:]
        point = inherit(
            past or None, sensitivity(ts, 2), [world["id"], g, s], readout(ts, answers, 2)
        )
        point["present"] = any(t["present"] for t in slot["trials"][:12])
        point["ever_present"] = point["present"] or past.get("ever_present", False)
        point["absent_all"] = all(t["status"] == "COMPLETE" and t["absent"] == 2 for t in ts)
        point["ever_absent_all"] = point["absent_all"] or past.get("ever_absent_all", False)
        # For p required present hits, remember the best absent score on a
        # complete panel with at least p present hits along this exact path.
        best = past.get("best", [-1] * 9).copy()
        if all(t["status"] == "COMPLETE" for t in ts):
            absent = sum(t["absent"] for t in ts)
            for i in range(1 + sum(t["present"] for t in ts)):
                best[i] = max(best[i], absent)
        point["best"] = best
        states.append(point)
    return states


def local_choice(row, main, length, occupied, stream):
    """Independent assembly-level check. CALL stores the ID first in JSON, last in bytes."""
    op = row[0]
    if op == "END":
        return row, -1, 0, 0
    field = stream.uniform(len(row) - 1)
    index = [2, 3, 4, 5, 1][field] if op == "CALL" else field + 1
    old = row[index]
    if op == "CALL" and index == 1:
        values = sorted(map(int, occupied))
    elif op == "IMM" and index == 2:
        values = list(
            dict.fromkeys(
                [(old - 1) % 2**32, (old + 1) % 2**32] + [old ^ (1 << b) for b in range(32)]
            )
        )
    elif op == "JNZ" and index == 2:
        values = range(length + 1)
    else:
        values = range(4 if not main or (op == "IN" and index == 2) else 8)
    choices = [v for v in values if v != old]
    new = choices[stream.uniform(len(choices))] if choices else old
    changed = row.copy()
    changed[index] = new
    return changed, field, old, new


def verify_local(spec, parent, birth):
    r = birth["receipt"]
    if not spec["local"] or r["kind"] != "REPLACE":
        check("local" not in r, "unexpected stream")
        return
    rep, g, s = birth["id"]
    stream = Stream(spec["seed"], rep, g - 1, s, 7)
    local = r["local"]
    chosen = stream.uniform(2) == 0
    if chosen:
        main = r["body"] < 0
        rows = parent["main"] if main else parent["definitions"][str(r["body"])]
        row = rows[r["pos"]]
        new, i, x, y = local_choice(row, main, len(rows), parent["definitions"], stream)
        check(
            new == r["row"]
            and (i, x, y, new == row)
            == (local["field"], local["before"], local["after"], local["noop"]),
            "local receipt",
        )
    check(chosen == local["chosen"] and stream.draw == local["draws"], "local stream")
