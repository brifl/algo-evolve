"""Dictionary populations at committed generation boundaries, including fresh-process restart."""

import gzip
import json
import os
import signal
import sys
import time

from checkpoint5_summary import canonical, check, publish, read, sha
from dictionary_cases import (
    LOADS,
    STAGES,
    VERSION,
    Stream,
    diagnostic,
    panel_id,
    training,
    transfer_case,
)
from dictionary_engine import cases, directed, order, program, winner

ARMS = ("baseline", "eligible")
MAX64 = 2**64 - 1


def u64(x):
    check(type(x) is int and 0 <= x <= MAX64, "counter overflow")
    return x


def manifest(mode, arm):
    check(arm in ARMS, "unknown treatment")
    check(mode in ("engineering", "calibration", "pilot"), "unknown scope")
    pilot = mode == "pilot"
    ids = list(range(8)) if pilot else list(range(101, 104 if mode == "engineering" else 109))
    loads = STAGES if pilot else [4] * 4 if mode == "calibration" else [1, 1, 2, 4, 1]
    population = 8 if mode == "engineering" else 64
    return dict(
        schema="algo-evolve.dictionary-pilot/1",
        mode=mode,
        arm=arm,
        task="dictionary-v1",
        profile="vm32-v1",
        tariff="word-market-v1",
        tier_price="off",
        words=16,
        frame=256,
        lifetime=4096,
        rank=["min_class", "total", "complete", "lower_rank_bill", "shorter_bytes", "lower_id"],
        generator=VERSION,
        seed=6 if pilot else 606,
        replicates=ids,
        loads=loads,
        population=population,
        founders="calibration/1" if mode == "calibration" else "lab-v1-empty-8",
        checkpoint_every=2,
        selection_traces=12,
        diagnostic_traces=4,
        trace_cap=len(ids) * population * len(loads) * 16,
        proposal_cap=len(ids) * (population - 1) * (len(loads) - 1),
        search_work_cap=u64(len(ids) * population * len(loads) * 16 * 4096),
        transfer=dict(
            loads=LOADS,
            per_load=64,
            directed=6,
            domain=6 if pilot else 2,
            threshold=244,
            work_cap=len(ids) * 326 * 4096,
        ),
    )


def atomic(path, data):
    publish(path, data)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def commit(path, value):
    data = canonical(value)
    blob = gzip.compress(data, compresslevel=1, mtime=0)
    if path.exists():
        check(gzip.decompress(path.read_bytes()) == data, "conflicting generation on restart")
    else:
        atomic(path, blob)
    return sha(data)


def sealed(path, value):
    data = canonical(value)
    if path.exists():
        check(path.read_bytes() == data, "immutable record changed")
    else:
        atomic(path, data)
    return sha(data)


def generation(folder, g):
    return folder / f"g{g:03d}.json.gz"


def load_generation(folder, g, digest):
    data = gzip.decompress(generation(folder, g).read_bytes())
    check(sha(data) == digest, f"generation checksum {folder.name} {g}")
    return json.loads(data)


def history(folder, allow_partial=False):
    spec = read(folder / "manifest.json")
    if "priority_rule" in spec:
        from slot_priority import validate, verify_bank

        validate(spec)
    frontier = read(folder / "latest.json")
    check(frontier["run"] == panel_id(spec), "manifest checksum")
    records = frontier["records"]
    if not allow_partial:
        check(len(records) == len(spec["loads"]), "incomplete frontier")
    previous = frontier["run"]
    for g, entry in enumerate(records):
        row = load_generation(folder, g, entry)
        check(row["generation"] == g and row["previous"] == previous, "broken generation chain")
        if "priority_rule" in spec:
            check([w["id"] for w in row["worlds"]] == spec["replicates"], "priority populations")
            for w in row["worlds"]:
                verify_bank(spec, w, g)
        previous = entry
        yield row


def calibration_founders():
    scans = cases()["evaluator_only"]
    # Exactly 252 work when the wallet admits the complete frame.
    long = program(
        ["IMM", 0, 124],
        ["IMM", 1, 4294967295],
        ["ADD", 0, 0, 1],
        ["JNZ", 0, 2],
        ["OUT", 0],
        ["END"],
    )
    fault = program(["IMM", 0, 16], ["LD", 1, 0])
    return [long, scans["linear_scan"], scans["cached_scan"], fault] * 16


def first_bank(engine, spec, r):
    if spec["mode"] == "calibration":
        return calibration_founders()
    return engine.founders(spec["seed"], r, spec["population"])


def verify_panel(rows, panel):
    # Independent evaluator check using only delivered words and exogenous answers.
    for row in rows:
        hits = misses = finished = expense = 0
        for c, t in zip(panel, row["trials"][:12], strict=True):
            correct = [
                v
                for v, k in zip(
                    t["outputs"], [x for x in c["answers"] if x is not None], strict=True
                )
                if v == k
            ]
            absent = correct.count(0)
            check([len(correct) - absent, absent] == [t["present"], t["absent"]], "score mismatch")
            hits += t["present"]
            misses += absent
            ok = t["status"] == "COMPLETE"
            finished += ok
            expense += t["bill"] if ok else c["wallet"]
        check(
            row["rank"][:4] == [min(hits, misses), hits + misses, finished, expense],
            "rank mismatch",
        )


def births(rows, spec, rep, g, run, probe, priority=None):
    children = []
    deferred = spec.get("deferred", False)
    for s, row in enumerate(rows):
        child = row.pop("child")
        receipt = child["receipt"]
        parent = receipt["parent"]
        if s:
            pick = Stream(spec["seed"], rep, g, s, 3)
            pair = [pick.uniform(len(rows)) for _ in range(2)]
            check(
                receipt["pair"] == pair and receipt["parent_draws"] == pick.draw, "tournament draw"
            )
            check(
                parent
                == min(
                    pair, key=lambda j: (order(rows[j], deferred), priority[j] if priority else j)
                ),
                "tournament rank",
            )
            check(
                receipt["tie"]
                == (
                    pair[0] != pair[1]
                    and order(rows[pair[0]], deferred) == order(rows[pair[1]], deferred)
                ),
                "tie",
            )
            draw = Stream(spec["seed"], rep, g, s, 4).uniform(7)
            check(
                receipt["u7"] == draw and (draw != 0 or receipt["kind"] == "COPY"), "mutation gate"
            )
        else:
            check(
                parent == winner(rows, deferred, priority)
                and receipt["kind"] == "ELITE"
                and rows[parent]["sha256"] == child["sha256"],
                "elite",
            )
        child.update(
            run=run,
            id=[rep, g + 1, s],
            parent_id=[rep, g, parent],
            parent_hash=rows[parent]["sha256"],
            panel=probe,
        )
        children.append(child)
    return children


def scored_generation(engine, spec, g, previous, run, width, slice_work, diagnostics):
    worlds = []
    ids = spec["replicates"]
    for i in range(0, len(ids), width):
        batch = []
        meta = []
        for j, r in enumerate(ids[i : i + width], i):
            selection = training(spec["seed"], r, g, spec["loads"][g])
            probe = diagnostic(spec["seed"], r) if diagnostics else dict(cases=[])
            bank = (
                first_bank(engine, spec, r)
                if not g
                else [s["material"] for s in previous[j]["children"]]
            )
            batch.append(dict(id=r, programs=bank, panel=selection["cases"] + probe["cases"]))
            meta.append(
                dict(
                    id=r,
                    selection=selection,
                    selection_hash=panel_id(selection),
                    probe=probe,
                    probe_hash=panel_id(probe),
                    bank=bank,
                )
            )
        breed = g + 1 < len(spec["loads"])
        result = engine.evaluate(
            batch,
            generation=g,
            seed=spec["seed"],
            policy=spec["arm"],
            breed=breed,
            slice=slice_work,
        )
        for j, (world, rows) in enumerate(zip(meta, result["worlds"], strict=True), i):
            check(len(rows) == spec["population"], "partial population")
            if g:
                for s, (row, birth) in enumerate(zip(rows, previous[j]["children"], strict=True)):
                    check(
                        row["sha256"] == birth["sha256"]
                        and birth["id"] == [world["id"], g, s]
                        and birth["run"] == run
                        and birth["panel"] == world["probe_hash"],
                        "birth join",
                    )
            verify_panel(rows, world["selection"]["cases"])
            priority = None
            if "priority_rule" in spec:
                from slot_priority import record

                rec = world["priority"] = record(spec, world["id"], g)
                priority = rec["by_slot"]
                if spec["arm"] == "P":
                    check(
                        result["priorities"][j - i] == dict(by_slot=priority, draws=rec["draws"]),
                        "device priority mismatch",
                    )
            world.update(slots=rows, winner=winner(rows, spec.get("deferred", False), priority))
            if breed:
                world["children"] = births(
                    rows, spec, world["id"], g, run, world["probe_hash"], priority
                )
            worlds.append(world)
    return worlds


def run_arm(engine, folder, spec, width, slice_work=64, stop=None, resume=False, diagnostics=True):
    import fcntl

    if "priority_rule" in spec:
        from slot_priority import validate

        validate(spec)
    elif "cohort" in spec:
        from pressure import validate

        validate(spec)
    else:
        check(spec == manifest(spec["mode"], spec["arm"]), "configuration differs from protocol")
    check(
        0 < width <= 8 and (diagnostics or spec["mode"] == "engineering"),
        "invalid engineering override",
    )
    folder.mkdir(exist_ok=resume, parents=True)
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return advance(engine, folder, spec, width, slice_work, stop, resume, diagnostics)


def advance(engine, folder, spec, width, slice_work, stop, resume, diagnostics):
    start = time.monotonic_ns()
    run = sealed(folder / "manifest.json", spec)
    latest = folder / "latest.json"
    frontier = dict(run=run, records=[], work=0, traces=0, diagnostics=diagnostics)
    prev = []
    if resume:
        frontier = read(latest)
        check(frontier["diagnostics"] == diagnostics and frontier["run"] == run, "resume identity")
        work = traces = 0
        for gen in history(folder, True):
            work += gen["work"]
            traces += gen["traces"]
            prev = gen["worlds"]
        check([work, traces] == [frontier["work"], frontier["traces"]], "resume counters")
    restored = time.monotonic_ns()
    paused = False

    def pause(*_):
        nonlocal paused
        paused = True

    old = signal.signal(signal.SIGTERM, pause)
    records = frontier["records"]
    end = len(spec["loads"])
    evidence_ns = 0
    try:
        for g in range(len(records), end):
            worlds = scored_generation(engine, spec, g, prev, run, width, slice_work, diagnostics)
            if "cohort" in spec and diagnostics:
                from pressure import paths

                for i, w in enumerate(worlds):
                    w["paths"] = paths(w, g, prev[i] if g else None)
            t = time.monotonic_ns()
            work = u64(sum(t["work"] for w in worlds for s in w["slots"] for t in s["trials"]))
            traces = sum(len(s["trials"]) for w in worlds for s in w["slots"])
            frontier["work"] = u64(frontier["work"] + work)
            frontier["traces"] = u64(frontier["traces"] + traces)
            check(
                frontier["work"] <= spec["search_work_cap"]
                and frontier["traces"] <= spec["trace_cap"],
                "exposure",
            )
            item = dict(
                previous=records[-1] if records else run,
                generation=g,
                worlds=worlds,
                work=work,
                traces=traces,
            )
            records.append(commit(generation(folder, g), item))
            if paused or g + 1 in (stop, end) or (g + 1) % spec["checkpoint_every"] == 0:
                atomic(latest, canonical(frontier))
            evidence_ns += time.monotonic_ns() - t
            print(
                f"{spec['arm']} generation {g} work {work} history {records[-1][:12]}",
                file=sys.stderr,
                flush=True,
            )
            prev = worlds
            if paused or g + 1 == stop:
                break
    finally:
        signal.signal(signal.SIGTERM, old)
    if len(records) == end and diagnostics:
        check(frontier["traces"] == spec["trace_cap"], "short exposure")
    return dict(
        status="complete" if len(records) == end else "paused",
        history=panel_id(frontier),
        generations=len(records),
        work=frontier["work"],
        traces=frontier["traces"],
        restore_ns=restored - start,
        evidence_ns=evidence_ns,
        engine_ns=engine.elapsed_ns,
        elapsed_ns=time.monotonic_ns() - start,
        plans=engine.plans,
    )


def seal_winners(root):
    """Commit both final banks before generating any transfer case."""
    winners = {}
    for arm in ARMS:
        folder = root / arm
        spec = read(folder / "manifest.json")
        check(spec == manifest(spec["mode"], arm), "winner manifest")
        frontier = read(folder / "latest.json")
        check(frontier["diagnostics"] and frontier["traces"] == spec["trace_cap"], "short arm")
        last = None
        for rec in history(folder):
            last = rec
        selections = []
        for w in last["worlds"]:
            slot = winner(w["slots"])
            check(slot == w["winner"], "unsealed rank winner")
            selections.append(
                dict(
                    id=[w["id"], last["generation"], slot],
                    material=w["bank"][slot],
                    sha256=w["slots"][slot]["sha256"],
                    rank=w["slots"][slot]["rank"],
                )
            )
        winners[arm] = dict(history=panel_id(frontier), mode=spec["mode"], winners=selections)
    check(winners["baseline"]["mode"] == winners["eligible"]["mode"], "mixed pairing")
    sealed(root / "winners.json", winners)
    return winners


def transfer(engine, root):
    winners = seal_winners(root)
    mode = winners["baseline"]["mode"]
    spec = manifest(mode, "baseline")
    # Dummy bank has a separate seed and task domain for engineering.
    seed, domain = (spec["seed"], 6) if mode == "pilot" else (706, 2)
    target = root / "transfer"
    target.mkdir()
    ledger = {arm: 0 for arm in ARMS}
    files = {}
    for i, r in enumerate(spec["replicates"]):
        panel = directed() + [
            transfer_case(seed, r, k, j, domain) for k in range(5) for j in range(64)
        ]
        selected = [winners[arm]["winners"][i] for arm in ARMS]
        check(all(w["id"][0] == r for w in selected), "unpaired winner")
        results = {arm: [] for arm in ARMS}
        for start in range(0, len(panel), 16):
            response = engine.evaluate(
                [
                    dict(
                        id=r,
                        programs=[w["material"] for w in selected],
                        panel=panel[start : start + 16],
                    )
                ]
            )
            for arm, row, w in zip(ARMS, response["worlds"][0], selected, strict=True):
                check(row["sha256"] == w["sha256"], "changed winner")
                results[arm].extend(row["trials"])
                ledger[arm] = u64(ledger[arm] + sum(t["work"] for t in row["trials"]))
        files[str(r)] = commit(
            target / f"{r}.json.gz", dict(cases=panel, results=results, replicate=r)
        )
    check(max(ledger.values()) <= spec["transfer"]["work_cap"], "transfer work")
    sealed(target / "index.json", dict(files=files, work=ledger, winners=panel_id(winners)))
    return ledger


def replay(engine, folder, rep, g, slot, case):
    entry = next(v for v in history(folder, True) if v["generation"] == g)
    world = next(w for w in entry["worlds"] if w["id"] == rep)
    c = (world["selection"]["cases"] + world["probe"]["cases"])[case]
    p = world["bank"][slot]
    frames = []
    for n in range(1, len(c["ports"]) + 1):
        prefix = {**c, "ports": c["ports"][:n], "answers": c["answers"][:n]}
        res = engine.evaluate([dict(id=rep, programs=[p], panel=[prefix])], slice=7, audit=True)
        row = res["worlds"][0][0]
        t = row["trials"][0]
        frames.append(dict(ports=c["ports"][n - 1], state=res["states"][0], wallet=t["wallet"]))
        if t["status"] != "COMPLETE":
            break
    original = world["slots"][slot]
    expected = original["trials"][case]
    check(
        row["sha256"] == original["sha256"]
        and all(
            t[k] == expected[k]
            for k in ("work", "bill", "status", "touched", "present", "absent", "frames")
        )
        and t["outputs"] == expected["outputs"][: len(t["outputs"])],
        "replay mismatch",
    )
    return dict(id=[rep, g, slot], sha256=row["sha256"], material=p, case=case, frames=frames)
