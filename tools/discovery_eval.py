"""Evaluator-only channel assessment, full-material cache and private-state tests."""

from collections import Counter
import json
import zlib

from bank_store import release_material
import channel_memory as cm
from checkpoint5_summary import canonical, check, read, sha
from history_store import decode
from replacement_plan import material

SUMS = ("work", "bill", "touches", "complete", "present", "absent")
ERRORS = ("faults", "false_hits", "lost_rereads", "zero_substitutions")


def controls(engine):
    vectors = read(cm.VECTORS)
    fixture = vectors["panel"]
    check(all(cm.oracle(t["ports"]) == t["answers"] for t in fixture), "vector oracle")
    world = dict(id=0, programs=[v["program"] for v in vectors["controls"].values()], panel=fixture)
    result = None
    for size in (1, 7, 64):
        rows = engine.evaluate([world], slice=size)["worlds"][0]
        result = result or rows
        check(result == rows, "slice dependence")
        for v, row in zip(vectors["controls"].values(), rows, strict=True):
            check(v["sha256"] == row["sha256"] and v["bytes"] == row["rank"][-1], "control bytes")
            for expected, trial in zip(v["expected"], row["trials"], strict=True):
                check(
                    trial["status"] == "COMPLETE"
                    and all(trial[k] == x for k, x in expected.items()),
                    "directed evidence",
                )
    check(sum(t["bill"] for t in rows[-1]["trials"]) == 800, "control cost")
    return cm.key(result)


def classify(engine, raws, pools, width, *, exhaustive=False, admit=lambda: None, version=1):
    """Test each task independently. The common probes are the first trace of each task."""
    programs = [decode(r) for r in raws]
    release_material()
    results = [{} for _ in raws]
    # Reloaded JSON keys may be sorted. Always finish ordinary banks before conditional ones.
    for task in sorted(pools) if version >= 2 else pools:
        cases = pools[task]
        active = list(range(len(raws)))
        if version >= 2 and not exhaustive and task.startswith("zero_"):
            active = [k for k in active if results[k][task[-1]]["failure"] is None]
        for start in range(0, len(cases), 16):
            if not active:
                break
            part = cases[start : start + 16]
            survivors = []
            pos = 0
            while pos < len(active):
                admit()
                remaining = len(active) - pos
                size = min(remaining, 64)
                count = min(width, remaining // size)
                groups = [active[pos + i * size : pos + (i + 1) * size] for i in range(count)]
                pos += size * count
                worlds = [
                    dict(id=i, programs=[programs[k] for k in group], panel=part)
                    for i, group in enumerate(groups)
                ]
                rows = engine.request(
                    "evaluate",
                    worlds=worlds,
                    seed=0,
                    generation=0,
                    slice=64,
                    frame=256,
                    lifetime=4096,
                    policy="D",
                    breed=False,
                    compact=True,
                    channel=True,
                    channel_version=version,
                )["worlds"]
                for group, batch in zip(groups, rows, strict=True):
                    for k, row in zip(group, batch, strict=True):
                        check(
                            row["sha256"] == sha(raws[k]) and row["bytes"] == len(raws[k]),
                            "assessment bytes",
                        )
                        r = results[k].setdefault(
                            task,
                            dict(
                                probe=row["probe"],
                                failure=None,
                                traces=0,
                                calls=None if row["calls"] is None else 0,
                            ),
                        )
                        for field in SUMS:
                            r[field] = r.get(field, 0) + row[field]
                        if row["calls"] is not None:
                            r["calls"] += row["calls"]
                        if version == 3:
                            for field in ERRORS:
                                r[field] = r.get(field, 0) + row[field]
                        if version >= 2:
                            for label in ("hits", "offered"):
                                counts = r.setdefault(label, [0, 0, 0])
                                for j, value in enumerate(row[label]):
                                    counts[j] += value
                            r["passes"] = r.get("passes", 0) | (row["passes"] << start)
                            r["digest"] = cm.key([r.get("digest"), row["trials"]])
                        r["traces"] += len(part)
                        if row["failure"] and r["failure"] is None:
                            f, *detail = row["failure"]
                            r["failure"] = [start + f, *detail]
                        if exhaustive or r["failure"] is None:
                            survivors.append(k)
            active = survivors
    for row in results:
        for t, record in row.items():
            n = record["traces"]
            if version >= 2:
                check(
                    sum(record["offered"]) == 4 * n
                    and record["hits"][0] == record["present"]
                    and sum(record["hits"][1:]) == record["absent"]
                    and (
                        record["failure"] is not None
                        or (
                            n == len(pools[t]) == record["complete"]
                            and record["passes"] == (1 << n) - 1
                            and record["hits"] == record["offered"]
                        )
                    ),
                    "v2 assessment coverage",
                )
                continue
            check(
                record["failure"]
                or (
                    n == len(pools[t]) == record["complete"] == record["absent"]
                    and record["present"] == 3 * n
                ),
                "short pass",
            )
    return results


def bits(result, tasks=cm.TASKS):
    return sum(1 << j for j, t in enumerate(tasks) if result[t]["failure"] is None)


def lookup(
    store, name, raws, engine=None, pools=None, width=1, admit=lambda: None, *, version=1, scope=""
):
    check(bool(scope) == (version == 3), "assessment pool scope")
    meter = getattr(engine, "screen_meter", None)
    if meter:
        meter("hash")
    cache = scope + name
    unique = {}
    for raw in raws:
        h = sha(raw)
        check(unique.setdefault(h, raw) == raw, "material collision")
    keys = list(unique)
    found = {}

    def misses():
        for start in range(0, len(keys), 512):
            if meter:
                meter("cache_lookup")
            ids = keys[start : start + 512]
            query = (
                "SELECT h,raw,result,proof FROM cache WHERE pool=? AND h IN ("
                + ",".join("?" * len(ids))
                + ")"
            )
            for h, raw, data, proof in store.db.execute(query, [cache, *ids]):
                check(
                    unique[h] == raw and proof == sha(cache.encode() + raw + data),
                    "assessment cache integrity",
                )
                found[raw] = json.loads(zlib.decompress(data))
            missing = [unique[h] for h in ids if unique[h] not in found]
            if missing:
                check(engine is not None and pools is not None, "missing sealed verdict")
                yield missing

    def evaluate(vm, missing):
        if meter:
            meter("classify")
        return classify(
            vm,
            missing,
            pools[name],
            width,
            admit=admit,
            version=version,
            exhaustive=version >= 2 and name != "screen",
        )

    # An optional second VM may classify only disjoint blocks of this screen.
    # SQLite stays on the coordinator, with one ordered transaction per block.
    blocks = misses()
    parallel = getattr(engine, "screen_blocks", None) if name == "screen" else None
    if parallel:
        check(version == 3 and meter is None, "unsupported parallel screen")
        batches = parallel(blocks, evaluate)
    else:
        batches = ((block, evaluate(engine, block)) for block in blocks)
    for missing, rows in batches:
        with store.db:
            for raw, result in zip(missing, rows, strict=True):
                if meter:
                    meter("compress")
                data = zlib.compress(canonical(result), 1)
                if meter:
                    meter("insert")
                store.db.execute(
                    "INSERT INTO cache VALUES(?,?,?,?,?)",
                    (cache, sha(raw), raw, data, sha(cache.encode() + raw + data)),
                )
                found[raw] = result
            if meter:
                meter("commit")
    if meter:
        meter("other")
    return found


def costs(rows):
    total = Counter()
    for row in rows:
        for r in row.values():
            total.update({k: r[k] for k in (*SUMS, "traces")})
    return dict(total)


def compare_controls(cpu, pools):
    names = read(cm.VECTORS)["controls"]
    raws = [material(v["program"]) for v in names.values()]
    out = {}
    for pool in ("screen", "confirmation", "transfer"):
        rows = classify(cpu, raws, pools[pool], 1, exhaustive=True)
        check(list(map(bits, rows)) == [0, 1, 3, 7], "control abilities")
        out[pool] = {
            k: dict(bytes=len(v), tasks=r) for k, v, r in zip(names, raws, rows, strict=True)
        }
    return out


def intervention(cpu, raw, pools, task):
    pair = pools["diagnostic"][task]
    f = {"A": 2, "B": 3, "C": 5}[task]
    expected = [t["answers"][f] for t in pair]
    check(
        sum(x != y for x, y in zip(pair[0]["ports"], pair[1]["ports"], strict=True)) == 1
        and expected[0] != expected[1]
        and all(expected),
        "diagnostic histories",
    )
    program = decode(raw)
    rows = cpu.evaluate([dict(id=0, programs=[program], panel=pair)])["worlds"][0][0]["trials"]
    control = cpu.request("intervene", program=program, pair=pair, frame=f)
    clean = all(r["status"] == "COMPLETE" and r["present"] == 3 and r["absent"] == 1 for r in rows)
    clean = clean and "directions" in control
    for i, (original, zero, swap) in enumerate(control.get("directions", [])):
        clean = clean and (
            all(r["status"] == "COMPLETE" for r in (original, zero, swap))
            and original["answer"] == expected[i]
            and zero["answer"] != expected[i]
            and swap["answer"] == expected[1 - i]
        )
    return dict(task=task, frame=f, expected=expected, clean=clean, trials=rows, controls=control)


def scalar_batch(cpu, name, requests, pools, *, version=1, admit=lambda: None):
    """Every occurrence gets a separate VM trial, even for identical material."""
    if not requests:
        return []
    rows = classify(
        cpu,
        [raw for raw, _ in requests],
        pools[name],
        1,
        admit=admit,
        version=version,
        exhaustive=version >= 2 and name != "screen",
    )
    for row, (_, expected) in zip(rows, requests, strict=True):
        check(row.keys() == expected.keys(), "scalar task mismatch")
        for task, r in row.items():
            check(
                all(r[k] == v for k, v in expected[task].items() if k != "calls"),
                "scalar witness mismatch",
            )
    return rows


def scalar_check(cpu, raw, pools, results, *, version=1):
    return {
        name: scalar_batch(cpu, name, [(raw, expected)], pools, version=version)[0]
        for name, expected in results.items()
    }
