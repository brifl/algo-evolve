"""Sealed Checkpoint 12 selection, same-panel service checks and fresh gates."""

from collections import Counter
from copy import deepcopy
from time import perf_counter as clock

from checkpoint5_summary import GIB, canonical, check, read, save, sha
from checkpoint10 import add, answers
from dictionary_engine import Engine
from memory_cost import (
    CELLS,
    ENGINEERING,
    MEASURED as MEASURED,
    TIMES,
    challenge_cases,
    check_block,
    controls,
    panels,
    worlds,
)
from opportunity import founders, rows
from opportunity_run import archive, load_block, save_block, score, write_archive
from replacement_plan import material

SCALES = (512, 256, 128)
CAL_BLOCKS = 6
CASES = 192


def limits(n):
    selection = add(0, n * 24 * 16 * 64 * 12)
    # At most 48 choices, each with 15 parent comparisons and four fresh passes.
    lineage = add(0, n * 48 * 15 * 12)
    fresh = add(0, (n * 48 * 4 + 5) * CASES)
    return dict(
        blocks=n,
        populations=add(0, n * 24),
        slots=selection // 12,
        proposals=add(0, n * 24 * 15 * 63),
        selection_traces=selection,
        parent_traces=lineage,
        fresh_traces=fresh,
        additional_traces=add(lineage, fresh),
        selection_work=add(0, selection * 6 * 256),
        parent_work=add(0, lineage * 6 * 256),
        fresh_work=add(0, fresh * 4096),
        additional_work=add(lineage * 6 * 256, fresh * 4096),
        snapshots=add(0, n * 2),
        disk_bytes=add(GIB, n * 32 * 2**20),
    )


def manifest(seed, n):
    bank = founders()
    cases = challenge_cases(seed)
    check(len(cases) == CASES, "fresh count")
    ports = {canonical(c["ports"]) for c in cases}
    check(len(ports) == CASES, "duplicate fresh cases")
    panel_ids = []
    for b in range(n):
        inputs = panels(seed, b)
        check(
            all(
                canonical(c["ports"]) not in ports
                for schedules in inputs.values()
                for group in schedules
                for c in group
            ),
            "fresh overlap",
        )
        panel_ids.append(sha(canonical(inputs)))
    starts = {k: sha(material(bank["14/" + k])) for k in ("start", "input_only", "consumer_only")}
    return dict(
        seed=seed,
        challenge_seeds=[seed + 1, seed + 2],
        bounds=limits(n),
        cells=list(map(list, CELLS)),
        panel_sha256=panel_ids,
        challenge_sha256=sha(canonical(cases)),
        starts=starts,
        controls={k: sha(material(v)) for k, v in controls(bank).items()},
    )


def choices(records):
    return [
        dict(cell="/".join(key), kind=kind, **r[kind])
        for key, r in zip(CELLS, records, strict=True)
        for kind in ("final", "first")
        if kind in r
    ]


def commitment(records):
    return sha(canonical([choices(records), [r["checkpoint"] for r in records]]))


def select(engine, root, seed, b, width, bank):
    start = clock()
    inputs = list(worlds(bank, seed, b))
    records = []
    timing = Counter()
    before = engine.elapsed_ns
    for i in range(0, 24, width):
        r = engine.request(
            "contest",
            pricing=True,
            seed=seed,
            begin=0,
            end=16,
            slice=64,
            worlds=inputs[i : i + width],
        )
        records.extend(r.pop("worlds"))
        timing.update(r)
    timing["roundtrip_ns"] = engine.elapsed_ns - before
    audit = clock()
    data = check_block(seed, b, bank, records)
    write = clock()
    save_block(root, "selection", b, records)
    end = clock()
    return commitment(records), dict(
        seconds=end - start,
        audit_s=write - audit,
        evidence_s=end - write,
        work=sum(row["work"] for row in data.values()),
        **timing,
    )


def intervention(program):
    # Prefer an operation read next to the key comparison. Preserve operands and row count.
    copy = deepcopy(program)
    main = copy["main"]
    sites = [i for i, r in enumerate(main) if r[0] == "IN" and r[2] == 0]
    if sites:
        i = sites[0]
        main[i][2] = 2
    else:
        sites = [i for i, r in enumerate(main) if r[0] == "IN" and r[2] == 2]
        check(sites, "no payload or operation input in passing program")
        i = sites[0]
        main[i][2] = 0
    return copy, [i, program["main"][i], main[i]]


def assess(cases, trials):
    result = Counter()
    for c, (status, w, b, y) in zip(cases, trials, strict=True):
        check(0 <= w <= b <= c["wallet"] and w <= 4096, "challenge costs")
        group = c["group"]
        field = group if group in ("delete", "second", "confirmation") else "original"
        if status == "COMPLETE" and answers(c) == y:
            result[field] += 1
            if field == "confirmation" and c["new"] == 0:
                result["zero"] += 1
        result["bill"] += b
        result["work"] += w
    return dict(
        result,
        gate=result["original"] == 96,
        confirmed=result["original"] == 96 and result["confirmation"] == 64,
    )


def gain_requests(selected, bank, pad, timings=TIMES, capacity=24):
    # One parent per changed step. The child already has a score on this panel.
    requests = {(t, g): [] for t in timings for g in range(1, 16)}
    for i, c in enumerate(selected):
        name, t, _ = c["cell"].split("/")
        parent = bank["14/" + (name if c["origin"] == 63 else "start")]
        for edit in c["edits"]:
            requests[t, edit["g"]].append((i, edit["slot"], parent))
            parent = edit["program"]
    if pad:
        for batch in requests.values():
            batch.extend([(None, 0, bank["14/start"])] * (capacity - len(batch)))
    return [(key, batch) for key, batch in requests.items() if batch]


def parent_scores(engine, requests, inputs, width):
    # Different banks have different numbers of changed ancestors. Batch only equal sizes.
    scores = [None] * len(requests)
    groups = {}
    for i, (_, batch) in enumerate(requests):
        groups.setdefault(len(batch), []).append(i)
    for indices in groups.values():
        for start in range(0, len(indices), width):
            ix = indices[start : start + width]
            jobs = []
            for j in ix:
                (t, g), batch = requests[j]
                jobs.append(dict(id=j, programs=[p for _, _, p in batch], panel=inputs[t][g]))
            for j, group in zip(ix, engine.evaluate(jobs, policy="P")["worlds"], strict=True):
                scores[j] = [
                    [
                        r["sha256"],
                        r["rank"],
                        sum(t["work"] for t in r["trials"]),
                        sum(t["bill"] for t in r["trials"]),
                    ]
                    for r in group
                ]
    return scores


def challenge(engine, root, b, spec, seal, cases, width, bank):
    start = clock()
    seed = spec["seed"]
    pad = seed == ENGINEERING
    records = load_block(root, "selection", b)
    check(commitment(records) == seal[b], "broken seal")
    selected = choices(records)
    requests = gain_requests(selected, bank, pad)
    parents = parent_scores(engine, requests, panels(seed, b), width)
    if pad:
        selected += [selected[0]] * (48 - len(selected))
    original = score(engine, [c["program"] for c in selected], cases, width)
    prior = score(engine, [c["prior"] for c in selected], cases, width)
    ids = [i for i, t in enumerate(original) if pad or assess(cases, t)["gate"]]
    replay = score(engine, [selected[i]["program"] for i in ids], cases, width, 7) if ids else []
    check(replay == [original[i] for i in ids], "challenge replay")
    altered = (
        score(engine, [intervention(selected[i]["program"])[0] for i in ids], cases, width)
        if ids
        else []
    )
    write = clock()
    save_block(
        root,
        "challenge",
        b,
        dict(original=original, prior=prior, replay=replay, altered=altered, parents=parents),
    )
    return dict(seconds=clock() - start, evidence_s=clock() - write)


def check_gains(selected, block, records, requests, scores, cells=CELLS):
    logs = {"/".join(k): bytes.fromhex(r["history"]) for k, r in zip(cells, records, strict=True)}
    work = count = 0
    for ((_, g), batch), results in zip(requests, scores, strict=True):
        for (i, slot, p), (digest, rank, w, bill) in zip(batch, results, strict=True):
            check(sha(material(p)) == digest and 0 <= w <= bill <= 27300, "parent comparison")
            work += w
            count += 12
            if i is None:
                continue
            c = selected[i]
            out = block[c["cell"]]["choices"][c["kind"]]
            r = rows(logs[c["cell"]], g)[slot]
            service = [min(r[2:4]), sum(r[2:4]), r[4]]
            if service > rank[:3] and "gain" not in out:
                out["gain"] = dict(
                    g=g,
                    slot=slot,
                    parent=digest,
                    before=rank[:3],
                    after=service,
                    parent_cost=[w, bill],
                    child_cost=list(r[8:10]),
                )
    return count, work


def verify(root, spec):
    start = clock()
    seed = spec["seed"]
    pad = seed == ENGINEERING
    bounds = spec["bounds"]
    bank = founders()
    cases = challenge_cases(seed)
    seal = read(root / "seal.json")
    check(
        len(seal) == bounds["blocks"]
        and read(root / "challenge.json") == dict(cases=cases, seal=sha(canonical(seal))),
        "seal or challenge manifest",
    )
    controls_log = archive(root / "controls.gz")
    tests = {k: assess(cases, t) for k, t in zip(controls(bank), controls_log, strict=True)}
    check(
        all(t["confirmed"] for k, t in tests.items() if k != "payload")
        and not tests["payload"]["gate"]
        and tests["payload"]["zero"] == 16
        and tests["payload"]["confirmation"] == 48,
        "controls",
    )
    totals = Counter()

    def charge(batches):
        for batch in batches:
            for t in batch:
                check(len(t) == CASES, "fresh shape")
                totals["fresh_traces"] = add(totals["fresh_traces"], CASES, bounds["fresh_traces"])
                totals["fresh_work"] = add(
                    totals["fresh_work"], sum(x[1] for x in t), bounds["fresh_work"]
                )

    charge([controls_log])
    blocks, times = [], []
    for b, h in enumerate(seal):
        begin = clock()
        records = load_block(root, "selection", b)
        check(h == commitment(records), "commitment")
        block = check_block(seed, b, bank, records)
        totals["selection_work"] = add(
            totals["selection_work"],
            sum(r["work"] for r in block.values()),
            bounds["selection_work"],
        )
        selected = choices(records)
        archive_data = load_block(root, "challenge", b)
        n, w = check_gains(
            selected, block, records, gain_requests(selected, bank, pad), archive_data["parents"]
        )
        for key, value in (("parent_traces", n), ("parent_work", w)):
            totals[key] = add(totals[key], value, bounds[key])
        original, prior, replay, altered = (
            archive_data[k] for k in ("original", "prior", "replay", "altered")
        )
        check(len(original) == len(prior) == (48 if pad else len(selected)), "challenge count")
        charge([original, prior, replay, altered])
        outcomes = [assess(cases, t) for t in original]
        ids = [i for i, r in enumerate(outcomes) if pad or r["gate"]]
        check([original[i] for i in ids] == replay and len(ids) == len(altered), "replays")
        for i, c in enumerate(selected):
            choice = block[c["cell"]]["choices"][c["kind"]]
            choice["outcome"] = outcomes[i]
            choice["reversion"] = assess(cases, prior[i])
            choice["founder"] = c["sha256"] in spec["starts"].values()
            if outcomes[i]["gate"]:
                modified, edit = intervention(c["program"])
                choice["intervention"] = dict(
                    edit=edit,
                    sha256=sha(material(modified)),
                    outcome=assess(cases, altered[ids.index(i)]),
                )
        blocks.append(block)
        times.append(clock() - begin)
    for field in ("work", "traces"):
        totals["additional_" + field] = add(
            totals["parent_" + field], totals["fresh_" + field], bounds["additional_" + field]
        )
    check(
        len(list(root.glob("selection-*.gz"))) + len(list(root.glob("challenge-*.gz")))
        == bounds["snapshots"],
        "snapshot count",
    )
    return blocks, dict(**totals, controls=tests, verify_s=clock() - start, per_block=times)


def execute(root, exe, preset, spec, width, *, backend="cuda"):
    seed, n = spec["seed"], spec["bounds"]["blocks"]
    bank = founders()
    save(root / "manifest.json", spec)
    seal, selection, challenges = [], [], []
    with Engine(exe, preset, backend) as engine:
        for b in range(n):
            h, t = select(engine, root, seed, b, width, bank)
            seal.append(h)
            selection.append(t)
            print("selected", b, t, flush=True)
        save(root / "seal.json", seal)
        check(read(root / "seal.json") == seal, "seal persistence")
        cases = challenge_cases(seed)
        save(root / "challenge.json", dict(cases=cases, seal=sha(canonical(seal))))
        w = min(8, width)
        write_archive(root / "controls.gz", score(engine, list(controls(bank).values()), cases, w))
        for b in range(n):
            t = challenge(engine, root, b, spec, seal, cases, w, bank)
            challenges.append(t)
            print("challenged", b, t, flush=True)
        write_archive(root / "plans.gz", engine.plans)
    blocks, stats = verify(root, spec)
    write_archive(root / "counts.gz", blocks)
    save(
        root / "timing.json",
        dict(
            selection=selection,
            challenge=challenges,
            verification=stats,
            engine_ns=engine.elapsed_ns,
        ),
    )
