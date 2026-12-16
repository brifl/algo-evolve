"""Bounded selection, atomic receipts, global seal, and isolated fresh evaluation."""

from collections import Counter
import gzip
import json
import time

from checkpoint5_summary import GIB, canonical, check, publish, read, save, sha
from checkpoint10 import add, answers
from dictionary_engine import Engine
from opportunity import (
    CELLS,
    ENGINEERING,
    MEASURED,
    READERS,
    check_block,
    founders,
    fresh,
    panel,
    worlds,
)
from replacement_plan import material

SCALES = (256, 128, 64)
CAL_BLOCKS = 6
clock = time.perf_counter


def limits(n):
    def checked(x):
        return add(0, x)

    selected = checked(n * 24 * 16 * 64 * 12)
    # Up to 48 choices, replays, and last-edit reversions per block, plus two controls.
    extra = checked((n * 48 * 3 + 2) * 128)
    return dict(
        blocks=n,
        populations=checked(n * 24),
        slots=selected // 12,
        proposals=checked(n * 24 * 15 * 63),
        selection_traces=selected,
        additional_traces=extra,
        selection_work=checked(selected * 6 * 256),
        additional_work=checked(extra * 4096),
        disk_bytes=checked(GIB + n * 24 * 2**20),
    )


def manifest(seed, n):
    bank = founders()
    cases = fresh(seed)
    held = {canonical(c["ports"]) for c in cases}
    check(len(cases) == 128, "challenge geometry")
    panels = []
    for block in range(n):
        arms = [[panel(seed, block, g, early) for g in range(16)] for early in (False, True)]
        check(
            all(canonical(t["ports"]) not in held for arm in arms for group in arm for t in group),
            "challenge overlaps training",
        )
        panels.append(sha(canonical(arms)))
    return dict(
        seed=seed,
        challenge_seed=seed + 1,
        bounds=limits(n),
        cells=list(map(list, CELLS)),
        panel_sha256=panels,
        challenge_sha256=sha(canonical(cases)),
        material={k: sha(material(v)) for k, v in bank.items()},
    )


def write_archive(path, value):
    publish(path, gzip.compress(canonical(value), compresslevel=1, mtime=0))


def archive(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def save_block(root, name, block, value):
    write_archive(root / f"{name}-{block:03d}.gz", value)


def load_block(root, name, block):
    return archive(root / f"{name}-{block:03d}.gz")


def choices(records):
    return [
        dict(cell="/".join(k), kind=kind, **r[kind])
        for k, r in zip(CELLS, records, strict=True)
        for kind in ("final", "first")
        if kind in r
    ]


def digest(records):
    return sha(canonical([choices(records), [r["digest"] for r in records]]))


def plan_summary(plans, physical):
    totals = Counter()
    peaks = Counter()
    for p in plans:
        check(
            p["estimated_attributable_peak_bytes"] <= physical["vram_ceiling_bytes"]
            and p["allocation_retries"] == 0
            and p["batch"] == p["requested_replicates"],
            "device admission",
        )
        for k in ("upload_bytes", "download_bytes", "blocking_copy_ns"):
            totals[k] += p[k]
        totals.update(p["measurement"])
        for k in (
            "live_payload_bytes",
            "reserved_bytes",
            "arena_request_bytes",
            "peak_reserved_bytes",
            "estimated_attributable_peak_bytes",
            "pool_used_high_bytes",
        ):
            peaks[k] = max(peaks[k], p[k])
        peaks["traffic_bytes"] = max(
            peaks["traffic_bytes"], p["upload_bytes"] + p["download_bytes"]
        )
    return dict(totals=totals, peaks=peaks)


def select(engine, root, seed, block, width, bank):
    start = clock()
    inputs = list(worlds(bank, seed, block))
    records = []
    timing = Counter()
    before = engine.elapsed_ns
    for i in range(0, 24, width):
        r = engine.request(
            "contest", seed=seed, begin=0, end=16, slice=64, worlds=inputs[i : i + width]
        )
        records.extend(r.pop("worlds"))
        timing.update(r)
    timing["roundtrip_ns"] = engine.elapsed_ns - before
    audit = clock()
    data = check_block(seed, block, bank, records)
    save = clock()
    save_block(root, "selection", block, records)
    end = clock()
    return digest(records), dict(
        seconds=end - start,
        audit_s=save - audit,
        evidence_s=end - save,
        work=sum(row["work"] for row in data.values()),
        **timing,
    )


def score(engine, programs, cases, width, slice=64):
    check(0 < len(programs) <= 48 and len(cases)%16==0, "challenge width")
    panels = [dict(id=i, programs=programs, panel=cases[i : i + 16]) for i in range(0, len(cases), 16)]
    trials = [[] for p in programs]
    for i in range(0, len(panels), width):
        result = engine.evaluate(panels[i : i + width], policy="P", slice=slice, breed=False)
        for rows in result["worlds"]:
            for p, row, log in zip(programs, rows, trials, strict=True):
                check(sha(material(p)) == row["sha256"], "challenge order")
                log.extend([t["status"], t["work"], t["bill"], t["outputs"]] for t in row["trials"])
    return trials


def assess(cases, trials):
    report = dict(passed=True, delete=True, second=True)
    for c, (status, work, bill, outputs) in zip(cases, trials, strict=True):
        check(0 <= work <= 4096 and work <= bill <= c["wallet"], "challenge bill")
        tag = c["group"] if c["group"] in ("delete", "second") else "passed"
        report[tag] &= status == "COMPLETE" and answers(c) == outputs
    return report


def challenge(engine, root, block, seal, cases, width, engineering):
    start = clock()
    records = load_block(root, "selection", block)
    check(seal[block] == digest(records), "selection seal")
    selected = choices(records)
    if engineering:
        selected += [selected[0]] * (48 - len(selected))
    programs = [c["program"] for c in selected]
    original = score(engine, programs, cases, width)
    prior = score(engine, [c["prior"] for c in selected], cases, width)
    indices = [i for i, t in enumerate(original) if engineering or assess(cases, t)["passed"]]
    replay = score(engine, [programs[i] for i in indices], cases, width, 7) if indices else []
    check(replay == [original[i] for i in indices], "challenge replay")
    evidence = clock()
    save_block(root, "challenge", block, dict(original=original, prior=prior, replay=replay))
    return dict(seconds=clock() - start, evidence_s=clock() - evidence)


def verify(root, spec):
    start = clock()
    n = spec["bounds"]["blocks"]
    seed = spec["seed"]
    bank, cases = founders(), fresh(seed)
    seal = read(root / "seal.json")
    check(
        len(seal) == n
        and dict(seal=sha(canonical(seal)), cases=cases) == read(root / "challenge.json"),
        "seal length or hash",
    )
    controls = [sha(material(bank[r + "/pair"])) for r in READERS]
    logs = archive(root / "controls.gz")
    check(len(logs) == 2 and all(assess(cases, t)["passed"] for t in logs), "known repairs failed")
    extra = work = selected = 0
    blocks, times = [], []

    def charge(batches):
        nonlocal extra, work
        for batch in batches:
            extra = add(extra, len(batch) * 128, spec["bounds"]["additional_traces"])
            work = add(
                work, sum(t[1] for trial in batch for t in trial), spec["bounds"]["additional_work"]
            )

    charge([logs])
    for b in range(n):
        begin = clock()
        records = load_block(root, "selection", b)
        check(digest(records) == seal[b], "record seal")
        block = check_block(seed, b, bank, records)
        for row in block.values():
            selected = add(selected, row["work"], spec["bounds"]["selection_work"])
        tests = load_block(root, "challenge", b)
        original, prior, replay = (tests[k] for k in ("original", "prior", "replay"))
        charge([original, prior, replay])
        entries = choices(records)
        check(
            len(original) == len(prior) == (48 if seed == ENGINEERING else len(entries)),
            "challenge count",
        )
        outcomes = [assess(cases, t) for t in original]
        reversions = [assess(cases, t) for t in prior]
        check(
            replay == [t for t, o in zip(original, outcomes) if seed == ENGINEERING or o["passed"]],
            "replay",
        )
        for i, c in enumerate(entries):
            choice = block[c["cell"]]["choices"][c["kind"]]
            choice.update(
                **outcomes[i], known=c["sha256"] in controls, reverted=reversions[i]["passed"]
            )
        blocks.append(block)
        times.append(clock() - begin)
    return blocks, dict(
        selection_work=selected,
        additional_traces=extra,
        additional_work=work,
        controls=[assess(cases, t) for t in logs],
        verify_s=clock() - start,
        per_block=times,
    )


def execute(root, exe, preset, spec, width):
    seed, n = spec["seed"], spec["bounds"]["blocks"]
    bank = founders()
    save(root / "manifest.json", spec)
    seal, selection, challenges = [], [], []
    with Engine(exe, preset, "cuda") as engine:
        for b in range(n):
            commitment, stats = select(engine, root, seed, b, width, bank)
            seal.append(commitment)
            selection.append(stats)
            print("selected", b, stats, flush=True)
        save(root / "seal.json", seal)
        check(read(root / "seal.json") == seal, "incomplete seal")
        # No fresh execution until the entire ordered list is durably committed.
        cases = fresh(seed)
        save(root / "challenge.json", dict(seal=sha(canonical(seal)), cases=cases))
        w = min(8, width)
        controls = score(engine, [bank[r + "/pair"] for r in READERS], cases, w)
        write_archive(root / "controls.gz", controls)
        check(all(assess(cases, t)["passed"] for t in controls), "evaluator controls")
        for b in range(n):
            stats = challenge(engine, root, b, seal, cases, w, seed != MEASURED)
            challenges.append(stats)
            print("challenged", b, stats, flush=True)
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
