"""Batch paired dictionary populations, seal all selections and audit offline."""

from collections import Counter
from math import ceil
from time import perf_counter as clock

from checkpoint5_summary import GIB, MIB, canonical, check, read, save, sha
from checkpoint10 import add
from dictionary_engine import Engine
from memory_cost import challenge_cases, controls
from memory_run import (
    CASES,
    assess,
    check_gains,
    gain_requests,
    intervention,
    parent_scores,
)
from opportunity import founders, TURN
from opportunity_run import archive, load_block, save_block, score, write_archive
from replacement_plan import material
from memory_cost import LEDGER
from paired_protocol import recipe_digest, validate
from tournament import (
    BOOT,
    CELLS,
    ENGINEERING,
    MEASURED as MEASURED,
    check_pair,
    panels,
    worlds,
)
import tournament_stats

SCALES = (5120, 2560, 1280)
BATCH = 10
CAL_BLOCKS = 6 * BATCH
DESKTOP_WIDTH = 2 * BATCH
SMOKE_BLOCKS = BATCH


def projection(cal):
    t = cal["timing"]
    v = t["verification"]
    worst = limits(CAL_BLOCKS)
    batches = worst["batches"]
    device = cal["device"]["peaks"]
    physical = cal["physical"]
    check(
        cal["blocks"] == CAL_BLOCKS
        and physical["batch_cap"] == DESKTOP_WIDTH
        and v["additional_traces"] == worst["additional_traces"]
        and len(t["selection"]) == len(t["challenge"]) == len(v["per_batch"]) == batches,
        "incomplete engineering workload",
    )
    check(
        device["traffic_bytes"] <= worst["staging_bytes"] <= physical["pinned_staging_bytes"]
        and device["estimated_attributable_peak_bytes"] <= physical["vram_ceiling_bytes"]
        and cal["host_peak_bytes"] + 2 * GIB <= physical["host_ceiling_bytes"]
        and limits(SCALES[0])["disk_bytes"] <= physical["disk_quota_bytes"],
        "calibration resource ceiling",
    )
    phase = [max(row["seconds"] for row in t[k]) for k in ("selection", "challenge")]
    verify = max(v["per_batch"])
    extra = (
        sum(
            cal["gpu_seconds"][name] * worst[field] / v[field]
            for name, field in (
                ("selection", "selection_work"),
                ("challenge", "additional_work"),
            )
        )
        / batches
    )
    # Retain observed compute, evidence and checks. Add capped compute a second
    # time plus two manifest builds, two verifications and full-size analysis.
    per_batch = sum(phase) + 2 * verify + extra + 2 * t["manifest_s"] / batches
    setup = ceil(1.3 * cal["setup_s"] + 30)
    analysis = ceil(1.35 * t["analysis_5120_s"])
    estimates = {
        str(n): ceil(setup + analysis + 1.35 * per_batch * limits(n)["batches"] + 180)
        for n in SCALES
    }
    n = next((size for size in SCALES if estimates[str(size)] < 2700), None)
    return dict(
        passed=bool(n),
        blocks=n,
        estimates_s=estimates,
        setup_s=setup,
        analysis_s=analysis,
        phases_s=phase,
        verify_s=verify,
        extra_compute_s=extra,
        per_batch_s=per_batch,
        full_seconds=estimates[str(n)] if n else None,
    )


def limits(n, *, maximum=SCALES[0]):
    check(0 < n <= maximum, "pair count")
    batches = ceil(n / BATCH)
    selection = 2 * n * 16 * 64 * 12
    parents = 4 * n * 15 * 12
    fresh = (4 * n * 4 + 5) * CASES
    ledger = 2 * n * 16 * (TURN + LEDGER)
    bounds = dict(
        blocks=n,
        pairs=n,
        batches=batches,
        populations=n * 2,
        slots=selection // 12,
        proposals=2 * n * 15 * 63,
        selection_traces=selection,
        parent_traces=parents,
        fresh_traces=fresh,
        additional_traces=parents + fresh,
        selection_work=selection * 1536,
        parent_work=parents * 1536,
        fresh_work=fresh * 4096,
        additional_work=parents * 1536 + fresh * 4096,
        selection_bill=selection // 12 * 27300,
        parent_bill=parents // 12 * 27300,
        fresh_bill=fresh * 5120,
        additional_bill=parents // 12 * 27300 + fresh * 5120,
        replay_edges=n * 2 * 15 * 64,
        path_edges=n * 4 * 15,
        snapshots=batches * 2,
        history_and_ledger_bytes=ledger,
        staged_history_bytes=2 * BATCH * 16 * (TURN + LEDGER),
        staging_bytes=256 * MIB,
        disk_bytes=GIB + batches * 32 * MIB,
    )
    return {k: add(0, v) for k, v in bounds.items()}


def manifest(seed, n, recipe=None, *, gated=False):
    if gated:
        check(
            recipe and seed == recipe["engineering_seed"], "gated fixture requires engineering seed"
        )
    cells = validate(recipe) if recipe is not None else list(map(list, CELLS))
    if recipe is not None:
        check(seed in (recipe["engineering_seed"], recipe["measurement_seed"]), "undeclared seed")
        check(seed != recipe["measurement_seed"] or n == recipe["target_pairs"], "fixed sample")
    widths = [a["width"] for a in recipe["arms"]] if recipe is not None else [2, 4]
    bounds = limits(n, maximum=recipe["target_pairs"] if recipe is not None else SCALES[0])
    bank = founders()
    cases = challenge_cases(seed)
    ports = {canonical(c["ports"]) for c in cases}
    check(len(ports) == len(cases) == CASES, "duplicate fresh cases")
    digests = []
    for b in range(n):
        inputs = panels(seed, b, recipe)
        # Both arms are permutations of the same traces within each economic cell.
        base = inputs[0] if recipe is not None else inputs
        check(
            all(canonical(c["ports"]) not in ports for p in base for c in p),
            "selection overlap",
        )
        digests.append(sha(canonical(inputs)))
    return dict(
        seed=seed,
        challenge_seeds=[seed + 1, seed + 2],
        analysis_seed=BOOT,
        bootstrap=4096 if recipe is None else 0,
        exact_alpha=0.05,
        cells=cells,
        widths=widths,
        **(
            {"recipe": recipe, "recipe_sha256": recipe_digest(recipe)} if recipe is not None else {}
        ),
        **({"engineering_challenges": "gated"} if gated else {}),
        schedule="FF",
        slice=64,
        replay_slice=7,
        batch_pairs=BATCH,
        bounds=bounds,
        panel_sha256=digests,
        challenge_sha256=sha(canonical(cases)),
        starts={k: sha(material(bank["14/" + k])) for k in ("start", "consumer_only")},
        target_sha256=sha(material(bank["14/pair"])),
        controls={k: sha(material(p)) for k, p in controls(bank).items()},
    )


def batches(n):
    for i in range(0, n, BATCH):
        yield i // BATCH, range(i, min(n, i + BATCH))


def choices(records, cells=CELLS):
    return [
        dict(cell=k, kind=kind, **r[kind])
        for k, r in zip(map("/".join, cells), records, strict=True)
        for kind in ("final", "first")
        if kind in r
    ]


def commitment(spec, b, records):
    parts = [spec["seed"], b, spec["panel_sha256"][b], spec["widths"], records]
    if "recipe" in spec:
        parts.append(spec["recipe_sha256"])
    return sha(canonical(parts))


def select(engine, root, spec, index, ids, width, bank):
    start = clock()
    seed = spec["seed"]
    inputs = []
    for b in ids:
        p = panels(seed, b, spec.get("recipe"))
        check(sha(canonical(p)) == spec["panel_sha256"][b], "panel drift")
        inputs.extend(worlds(bank, seed, b, p, spec.get("recipe")))
    outputs = []
    timing = Counter()
    before = engine.elapsed_ns
    for i in range(0, len(inputs), width):
        result = engine.request(
            "contest",
            pricing=True,
            seed=seed,
            begin=0,
            end=16,
            slice=64,
            worlds=inputs[i : i + width],
        )
        outputs.extend(result.pop("worlds"))
        timing.update(result)
    timing["roundtrip_ns"] = engine.elapsed_ns - before
    check(len(outputs) == len(inputs), "population count")
    records = [outputs[i : i + 2] for i in range(0, len(outputs), 2)]
    write = clock()
    digests = [commitment(spec, b, pair) for b, pair in zip(ids, records, strict=True)]
    save_block(root, "selection", index, records)
    return digests, dict(seconds=clock() - start, evidence_s=clock() - write, **timing)


def read_selection(root, spec, index, ids, seal, bank):
    records = load_block(root, "selection", index)
    inputs, selected, requests, sizes = {}, [], [], []
    for b, pair in zip(ids, records, strict=True):
        check(commitment(spec, b, pair) == seal[b], "broken selection seal")
        recipe = spec.get("recipe")
        panels_b = panels(spec["seed"], b, recipe)
        check(sha(canonical(panels_b)) == spec["panel_sha256"][b], "panel drift")
        found = choices(pair, spec["cells"])
        selected.extend(found)
        first = len(requests)
        if recipe:
            # The parent of a changed child must face that child's exact panel.
            # Indices into the pair's sealed choices stay global across the arms.
            for i, cell in enumerate(spec["cells"]):
                inputs[b, i] = panels_b[i]
                ids_here = [j for j, c in enumerate(found) if c["cell"] == "/".join(cell)]
                jobs = gain_requests([found[j] for j in ids_here], bank, padded(spec), ("late",), 2)
                for (_, g), job in jobs:
                    mapped = [(ids_here[j] if j is not None else None, s, p) for j, s, p in job]
                    requests.append((((b, i), g), mapped))
        else:
            inputs[b] = panels_b
            jobs = gain_requests(found, bank, padded(spec), ("late",), 4)
            requests.extend([((b, g), job) for ((_, g), job) in jobs])
        sizes.append(len(requests) - first)
    return records, inputs, selected, requests, sizes


def padded(spec):
    return (
        spec["seed"] == spec.get("recipe", {}).get("engineering_seed", ENGINEERING)
        and spec.get("engineering_challenges") != "gated"
    )


def challenge(engine, root, spec, index, ids, width, bank, seal, cases):
    start = clock()
    pad = padded(spec)
    _, inputs, selected, requests, _ = read_selection(root, spec, index, ids, seal, bank)
    parents = parent_scores(engine, requests, inputs, width)
    if pad:
        selected += [selected[0]] * (4 * len(ids) - len(selected))
    original = score(engine, [c["program"] for c in selected], cases, width)
    prior = score(engine, [c["prior"] for c in selected], cases, width)
    gated = [i for i, t in enumerate(original) if pad or assess(cases, t)["gate"]]
    replay = (
        score(engine, [selected[i]["program"] for i in gated], cases, width, 7) if gated else []
    )
    check(replay == [original[i] for i in gated], "challenge replay")
    altered = (
        score(
            engine,
            [intervention(selected[i]["program"])[0] for i in gated],
            cases,
            width,
        )
        if gated
        else []
    )
    write = clock()
    save_block(
        root,
        "challenge",
        index,
        dict(
            **(
                dict(
                    batch=index,
                    ids=list(ids),
                    commitments=seal[ids.start : ids.stop],
                    cases_sha256=spec["challenge_sha256"],
                )
                if "recipe" in spec
                else {}
            ),
            original=original,
            prior=prior,
            replay=replay,
            altered=altered,
            parents=parents,
        ),
    )
    return dict(seconds=clock() - start, evidence_s=clock() - write)


def fresh_scores(spec, cases, archive_data, selected, count, totals):
    pad = padded(spec)
    original, prior, replay, altered = (
        archive_data[k] for k in ("original", "prior", "replay", "altered")
    )
    check(
        len(original) == len(prior) == (4 * count if pad else len(selected)),
        "fresh count",
    )
    outcomes = [assess(cases, t) for t in original]
    gated = [i for i, t in enumerate(outcomes) if pad or t["gate"]]
    check(
        replay == [original[i] for i in gated] and len(altered) == len(gated),
        "replay or edit",
    )
    reversions = [assess(cases, t) for t in prior]
    edited = {i: assess(cases, t) for i, t in zip(gated, altered, strict=True)}
    for scores in (
        outcomes,
        reversions,
        list(edited.values()),
        [outcomes[i] for i in gated],
    ):
        charge(spec, totals, scores)
    for i, c in enumerate(selected):
        out = dict(outcome=outcomes[i], reversion=reversions[i])
        if outcomes[i]["gate"]:
            modified, edit = intervention(c["program"])
            out["intervention"] = dict(edit=edit, sha256=sha(material(modified)), outcome=edited[i])
        yield out


def charge(spec, totals, scores):
    for k, v in (
        ("fresh_traces", len(scores) * CASES),
        ("fresh_work", sum(t["work"] for t in scores)),
        ("fresh_bill", sum(t["bill"] for t in scores)),
    ):
        totals[k] = add(totals[k], v, spec["bounds"][k])


class Verifier:
    """One ordered pass, owned either by the serial caller or a spawned CPU process."""

    def __init__(self, root, spec, emit, expected_seal=None):
        seed, bounds = spec["seed"], spec["bounds"]
        n = bounds["pairs"]
        bank, cases = founders(), challenge_cases(seed)
        seal = read(root / "seal.json")
        check(
            len(seal) == n
            and sha(canonical(cases)) == spec["challenge_sha256"]
            and (expected_seal is None or sha(canonical(seal)) == expected_seal)
            and read(root / "challenge.json") == dict(cases=cases, seal=sha(canonical(seal))),
            "seal or challenge manifest",
        )
        tests = {
            k: assess(cases, t)
            for k, t in zip(controls(bank), archive(root / "controls.gz"), strict=True)
        }
        check(
            all(t["confirmed"] for k, t in tests.items() if k != "payload")
            and not tests["payload"]["gate"]
            and [tests["payload"][k] for k in ("original", "confirmation", "zero")] == [84, 48, 16],
            "controls",
        )
        totals = Counter()
        charge(spec, totals, list(tests.values()))
        if "recipe" in spec:
            recipe = spec["recipe"]
            check(
                recipe_digest(recipe) == spec["recipe_sha256"]
                and spec["cells"] == validate(recipe)
                and spec["widths"] == [a["width"] for a in recipe["arms"]],
                "recipe mismatch",
            )
        self.root, self.spec, self.emit = root, spec, emit
        self.bank, self.cases, self.seal = bank, cases, seal
        # The earlier compact/recovery format predates per-batch challenge bindings.
        self.require_binding = expected_seal is not None
        self.totals, self.tests = totals, tests
        self.verified = 0
        self.intervals = []

    def batch(self, index):
        begin = clock()
        root, spec, bank = self.root, self.spec, self.bank
        seal, cases, totals = self.seal, self.cases, self.totals
        bounds, seed = spec["bounds"], spec["seed"]
        check(index == len(self.intervals) < bounds["batches"], "unordered verification")
        ids = range(self.verified, min(self.verified + BATCH, bounds["pairs"]))
        records, inputs, selected, requests, sizes = read_selection(
            root, spec, index, ids, seal, bank
        )
        logs = load_block(root, "challenge", index)
        if "recipe" in spec and (self.require_binding or "batch" in logs):
            check(
                logs.get("batch") == index
                and logs.get("ids") == list(ids)
                and logs.get("commitments") == seal[ids.start : ids.stop]
                and logs.get("cases_sha256") == spec["challenge_sha256"],
                "challenge binding",
            )
        check(len(requests) == len(logs["parents"]), "ancestor count")
        outcomes = iter(fresh_scores(spec, cases, logs, selected, len(ids), totals))
        cursor = 0
        for b, pair, size in zip(ids, records, sizes, strict=True):
            recipe = spec.get("recipe")
            pair_inputs = [inputs[b, i] for i in range(2)] if recipe is not None else inputs[b]
            arms = check_pair(bank, seed, b, pair_inputs, pair, recipe)
            batch = slice(cursor, cursor + size)
            chosen = choices(pair, spec["cells"])
            count, work = check_gains(
                chosen, arms, pair, requests[batch], logs["parents"][batch], spec["cells"]
            )
            cursor += size
            for k, v in (
                ("parent_traces", count),
                ("parent_work", work),
                ("parent_bill", sum(r[3] for group in logs["parents"][batch] for r in group)),
                ("selection_work", sum(r["work"] for r in arms.values())),
                ("selection_bill", sum(r["bill"] for r in arms.values())),
            ):
                totals[k] = add(totals[k], v, bounds[k])
            for c in chosen:
                out = arms[c["cell"]]["choices"][c["kind"]]
                check(
                    out["founder"] == (c["sha256"] in spec["starts"].values()),
                    "supplied choice",
                )
                out.update(next(outcomes))
            self.emit(b, arms)
            self.verified += 1
        check(next(outcomes, None) is None, "unassigned fresh scores")
        self.intervals.append((begin, clock()))

    def finish(self):
        bounds, totals = self.spec["bounds"], self.totals
        for field in ("work", "traces", "bill"):
            totals["additional_" + field] = add(
                totals["parent_" + field],
                totals["fresh_" + field],
                bounds["additional_" + field],
            )
        check(self.verified == bounds["pairs"], "incomplete verification")
        for prefix in ("selection", "challenge"):
            check(
                {p.name for p in self.root.glob(prefix + "-*.gz")}
                == {f"{prefix}-{i:03d}.gz" for i in range(bounds["batches"])},
                "archive completeness",
            )
        times = [end - begin for begin, end in self.intervals]
        return dict(**totals, controls=self.tests, verify_s=sum(times), per_batch=times)


def verify(root, spec, *, emit=None):
    blocks = []
    audit = Verifier(root, spec, emit or (lambda b, arms: blocks.append(arms)))
    for index, _ in batches(spec["bounds"]["pairs"]):
        audit.batch(index)
    return blocks, audit.finish()


def execute(
    root,
    exe,
    preset,
    spec,
    width,
    *,
    backend="cuda",
    emit=None,
    device_log=None,
    pipeline=None,
    progress=None,
):
    bounds = spec["bounds"]
    n, seed = bounds["pairs"], spec["seed"]
    save(root / "manifest.json", spec)
    bank = founders()
    seal, selection, challenges, blocks = [], [], [], []
    progress = progress or (lambda phase, count: None)
    intervals = []
    with Engine(exe, preset, backend, device_log=device_log) as engine:
        for index, ids in batches(n):
            digests, t = select(engine, root, spec, index, ids, width, bank)
            seal.extend(digests)
            selection.append(t)
            progress("selected", ids.stop)
        start = clock()
        save(root / "seal.json", seal)
        check(len(seal) == n and read(root / "seal.json") == seal, "seal persistence")
        cases = challenge_cases(seed)
        key = sha(canonical(seal))
        save(root / "challenge.json", dict(cases=cases, seal=key))
        w = min(8, width)
        write_archive(root / "controls.gz", score(engine, list(controls(bank).values()), cases, w))
        controls_s = clock() - start
        start = clock()
        if pipeline:
            pipeline.start(spec, key)
        else:
            audit = Verifier(root, spec, emit or (lambda b, arms: blocks.append(arms)), key)
        startup_s = clock() - start
        for index, ids in batches(n):
            begin = clock()
            t = challenge(engine, root, spec, index, ids, w, bank, seal, cases)
            challenges.append(t)
            check(
                sum(
                    (root / f"{name}-{index:03d}.gz").stat().st_size
                    for name in ("selection", "challenge")
                )
                <= 32 * MIB,
                "batch evidence quota",
            )
            intervals.append((begin, clock()))
            progress("challenged", ids.stop)
            if pipeline:
                pipeline.submit(index)
        if device_log is None:
            write_archive(root / "plans.gz", engine.plans)
    start = clock()
    if pipeline:
        progress("draining", None)
        stats = pipeline.finish()
        schedule = pipeline.timing(intervals)
    else:
        for index, ids in batches(n):
            audit.batch(index)
            progress("verified", ids.stop)
        stats = audit.finish()
        schedule = dict(profile="serial", overlap_s=0, queue_wait_s=0, stalls=0)
    schedule.update(controls_s=controls_s, startup_s=startup_s, drain_s=clock() - start)
    if emit is None and not pipeline:
        write_archive(root / "counts.gz", blocks)
    timing = dict(
        selection=selection,
        challenge=challenges,
        verification=stats,
        schedule=schedule,
        engine_ns=engine.elapsed_ns,
    )
    if "recipe" not in spec and n == CAL_BLOCKS and seed == ENGINEERING:
        start = clock()
        check(manifest(seed, n) == spec, "engineering manifest")
        timing["manifest_s"] = clock() - start
        # Measure full-size resampling and aggregation on repeated engineering pairs only.
        start = clock()
        tournament_stats.analyze((blocks * ceil(SCALES[0] / n))[: SCALES[0]])
        timing["analysis_5120_s"] = clock() - start
    save(root / "timing.json", timing)
