"""Checkpoint 22 — Controlled Research. Separate path selection from outcome access."""

import argparse
from contextlib import closing
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

import campaign
import channel_memory as cm
from checkpoint5_summary import canonical, check, publish, read, save, sha
from dictionary_engine import Engine, ROOT
import discovery_eval as ev
import discovery_report as report
from discovery_store import Archive, STRIDE, task_for
from final_banks import current
from paired_results import digest
import reread_cases as cases
import reread_edits as lineage
from replacement_plan import material

TITLE = "Checkpoint 22 — Controlled Research"
TRACK = "Controlled Research"
CONFIG = ROOT / "configs/analyses/reread-reuse-v1.json"
CONFIG_KEY = "99f23076772e808ee7eea679ccd4101986af3e67529861d9d49b9156dc1704da"
PLAN = ROOT / "docs/results/checkpoint-22/plan.json"
PRESET = ROOT / "configs/empty-laptop.json"


def configuration():
    config = read(CONFIG)
    check(cm.key(config) == CONFIG_KEY, "changed analysis plan")
    return config


def git(*args):
    return subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT}", "-C", ROOT, *args]
    ).strip()


def identity():
    check(not git("status", "--porcelain"), "clean analysis checkout required")
    return dict(
        title=TITLE,
        track=TRACK,
        revision=git("rev-parse", "HEAD").decode(),
        tools=git("rev-parse", "HEAD:tools").decode(),
        config=CONFIG_KEY,
    )


def archive(root, source):
    version = source.get("channel_version", 1)
    task = task_for(version)
    out = current(root)
    brief = campaign.receipt(out)
    review = ROOT / source["review"]
    check(
        digest(review) == source["review_sha256"]
        and digest(out / "report.json") == source["report_sha256"],
        "source receipts",
    )
    r = read(out / "report.json")
    pins = r["freeze"]["pins"]
    science = pins["science"]
    check(
        r["freeze"] == read(review)["freeze"]
        and pins["mode"] == "campaign"
        and r["resources"]["status"] == "complete"
        and not r["study"]["engineering"]
        and not science["engineering"]
        and science.get("channel_version", 1) == version
        and science["seed"] == task.DESIGN["seeds"]["search"]
        and science["design"] == task.KEY
        and science["vectors"] == task.VECTOR_KEY
        and report.brief(r) == brief
        and cm.key(r["study"]) == source["study_sha256"],
        "campaign pins",
    )
    data = root / "data"
    db = data / "history.sqlite"
    check(
        not any(data.glob("history.sqlite-*"))
        and digest(db) == r["store_sha256"] == source["store_sha256"]
        and read(data / "identity.json") == pins
        and digest(data / "engine") == pins["binary"],
        "archive identity",
    )
    return r


def engine(root, temp, binary):
    exe = Path(temp) / "engine"
    publish(exe, (root / "data/engine").read_bytes())
    check(digest(exe) == binary, "scalar engine")
    exe.chmod(0o755)
    return exe


def export(root, source, r, store, directory, exe):
    i = source["island"]
    path = directory / f"abc-{i}.json"
    report.artifact(root, r, i, "ABC", path)
    replay = report.replay(path, exe)
    p = read(path)["artifact"]
    item = p["choice"]
    slots = bytes.fromhex(item["slots"])
    edges = store.edges(i)
    check(
        p["island"] == i
        and i // 2 == source["pair"]
        and p["lead"] == "ABC"
        and p["origin"] == store.get("origins")[i // 2]
        and source["generation"] == item["age"] * STRIDE == len(slots) - 1 == replay["births"]
        and source["slot"] == item["slot"] == slots[-1]
        and item["origin"] == slots[0]
        and item["samples"] == list(slots[::STRIDE])
        and replay["verified"] == item["sha256"] == source["sha256"]
        and cm.key(p["evidence"]) == source["evidence_sha256"]
        and all(edges[g * 64 + s] & 63 == slots[g] for g, s in enumerate(slots[1:])),
        "wrong ABC branch",
    )
    return p, digest(path)


def cached_screen(store, cpu, programs, panel, cache, stats):
    """One verified archive, pool and evaluator per invocation. No writes to that cache."""
    raws = list(map(material, programs))
    fresh = list(dict.fromkeys(v for v in raws if v not in cache))
    for start in range(0, len(fresh), 512):
        chunk = fresh[start : start + 512]
        ids = {sha(raw): raw for raw in chunk}
        check(len(ids) == len(chunk), "material collision")
        known = store.db.execute(
            "SELECT h FROM cache WHERE pool='screen' AND h IN (" + ",".join("?" * len(ids)) + ")",
            list(ids),
        )
        hits = ev.lookup(store, "screen", [ids[h] for (h,) in known])
        cache.update(hits)
        stats["archived"] += len(hits)
        missing = [raw for raw in chunk if raw not in hits]
        if missing:
            results = ev.classify(cpu, missing, panel, 1)
            cache.update(zip(missing, results, strict=True))
            stats["evaluated"] += len(missing)
            for k, v in ev.costs(results).items():
                stats["charges"][k] = stats["charges"].get(k, 0) + v
    # All sampled verdicts must exist independently in the original archive.
    saved = ev.lookup(store, "screen", raws[::STRIDE])
    check(all(saved[x] == cache[x] for x in raws[::STRIDE]), "stored screen")
    return [ev.bits(cache[raw]) for raw in raws]


def history(bits):
    result = {}
    for name, mask in (("A", 1), ("B", 2), ("C", 4), ("AB", 3), ("ABC", 7)):
        flags = [x & mask == mask for x in bits]
        gains = [j for j in range(1, len(flags)) if flags[j] and not flags[j - 1]]
        losses = [j for j in range(1, len(flags)) if flags[j - 1] and not flags[j]]
        result[name] = dict(
            first=flags.index(True) if any(flags) else None,
            gains=gains,
            losses=losses,
            recoveries=gains if flags[0] else gains[1:],
        )
    return result


def select(bits):
    h = history(bits)
    gains = h["B"]["gains"]
    first = h["B"]["first"]
    chosen = []
    if first:
        chosen.append(("primary", first))
    if gains and gains[-1] != first:
        chosen.append(("secondary", gains[-1]))
    return h, chosen


def proposal(programs, edits, bits, birth, role, first_abc):
    change = edits[birth]
    check(change is not None, "B gain on identical program")
    before, after = programs[birth - 1 : birth + 1]
    simultaneous = birth == first_abc
    if simultaneous:
        lineage.exact_gain(before, after, change)
        mapping = dict(status="simultaneous")
    else:
        mapping = lineage.endpoint(programs, edits, birth)
    if "at_birth" in mapping:
        j = mapping["at_birth"]
        e = edits[j]
        k = e["body"]
        pos = e["pos"]
        old, new = lineage.span(e, programs[j - 1], programs[j])
        mapping.update(
            blocker=e,
            removed=lineage.body(programs[j - 1], k)[pos : pos + old],
            replacement=lineage.body(programs[j], k)[pos : pos + new] if new else [],
        )
    return dict(
        role=role,
        birth=birth,
        simultaneous=simultaneous,
        parent_A=bool(bits[birth - 1] & 1),
        screen=bits[birth - 1 : birth + 1],
        parent=before,
        gain=after,
        edit=change,
        mapping=mapping,
    )


def branch(store, cpu, p, target, package_digest, cache, stats):
    programs, edits = lineage.reconstruct(cpu, p)
    raw = list(map(material, programs))
    check([sha(v) for v in raw[::STRIDE]] == p["evidence"]["samples"], "sample materials")
    bits = cached_screen(store, cpu, programs, p["pools"]["screen"], cache, stats)
    check(bits[::STRIDE] == p["choice"]["bits"] and bits[-1] == 7, "sample masks")
    hist, chosen = select(bits)
    events = [proposal(programs, edits, bits, j, k, hist["ABC"]["first"]) for k, j in chosen]
    plan = dict(
        **target,
        package_sha256=package_digest,
        origin=p["origin"],
        founder_slot=p["choice"]["origin"],
        founder_sha256=sha(raw[0]),
        slots_sha256=sha(bytes.fromhex(p["choice"]["slots"])),
        records_sha256=p["evidence"]["records_sha256"],
        samples=len(bits[::STRIDE]),
        occurrences=len(bits),
        unique=len(set(raw)),
        history=hist,
        events=events,
        founder_B=bool(bits[0] & 2),
        anchor=p["program"],
    )
    return plan, dict(materials=[v.hex() for v in raw], edits=edits, bits=bits)


def save_compressed(path, value):
    publish(path, gzip.compress(canonical(value), compresslevel=1, mtime=0))


def freeze(root, work):
    started = perf_counter()
    config = configuration()
    plan = identity()
    src = config["source"]
    result = archive(root, src)
    pins = result["freeze"]["pins"]
    science = pins["science"]
    work.mkdir()
    store = Archive(root / "data/history.sqlite", True)
    stats = dict(archived=0, evaluated=0, charges={})
    branches = []
    cache = {}
    paths = {}
    with closing(store.db), TemporaryDirectory() as temp:
        check(
            store.get("freeze") == pins
            and store.get("search") == result["study"]["search"]
            and store.get("nominations") == result["study"]["nominations"]
            and cm.key(store.get("schedule")) == science["schedules"]
            and {k: cm.key(v) for k, v in store.get("pools").items()} == science["pools"],
            "archive pins",
        )
        exe = engine(root, temp, pins["binary"])
        with Engine(exe, PRESET, "reference") as cpu:
            for target in src["paths"]:
                p, h = export(root, target, result, store, work, exe)
                b, data = branch(store, cpu, p, target, h, cache, stats)
                branches.append(b)
                paths[str(target["island"])] = data
    limits = config["limits"]
    check(
        len(branches) == limits["paths"]
        and len({b["pair"] for b in branches}) == limits["pair_ids"]
        and sum(b["generation"] for b in branches) == limits["edges"]
        and sum(b["occurrences"] for b in branches) == limits["occurrences"]
        and all(len(b["events"]) <= limits["max_events_per_path"] for b in branches)
        and len(cache) == stats["archived"] + stats["evaluated"],
        "analysis bounds",
    )
    save_compressed(
        work / "paths.gz", dict(paths=paths, verdicts={sha(k): v for k, v in cache.items()})
    )
    plan.update(
        source=src,
        binary=pins["binary"],
        pools=science["pools"],
        branches=branches,
        limits=limits,
        screen=stats,
        paths_sha256=digest(work / "paths.gz"),
    )
    save(work / "plan.json", plan)
    print(digest(work / "plan.json"), "frozen in", round(perf_counter() - started, 2), "s")


def frozen(work):
    plan = read(PLAN)
    check(
        cm.key(plan) == cm.key(read(work / "plan.json"))
        and plan["config"] == CONFIG_KEY
        and plan["source"] == configuration()["source"]
        and digest(work / "paths.gz") == plan["paths_sha256"],
        "changed freeze",
    )
    return plan


def confirmation(work, plan):
    for b in plan["branches"]:
        path = work / f"abc-{b['island']}.json"
        check(digest(path) == b["package_sha256"], "changed anchor")
    pools = read(path)["artifact"]["pools"]
    check(
        {k: cm.key(v) for k, v in pools.items()} == plan["pools"]
        and all(len(v) == 192 for v in pools["confirmation"].values()),
        "confirmation pools",
    )
    return pools["confirmation"]


def events(plan):
    for b in plan["branches"]:
        for e in b["events"]:
            name = f"{b['island']}-{e['role']}"
            variants = lineage.variants(b["anchor"], e["mapping"], e["edit"]["body"])
            yield b, e, name, dict(parent=e["parent"], gain=e["gain"], **variants)


def measure(root, work):
    info = identity()
    plan = frozen(work)
    check(
        git("show", "HEAD:" + str(PLAN.relative_to(ROOT))) == PLAN.read_bytes().strip()
        and plan["tools"] == info["tools"],
        "commit unchanged tools and plan first",
    )
    obs = work / "observations.gz"
    check(not obs.exists() and not (work / "receipt.json").exists(), "outcomes already opened")
    panel = confirmation(work, plan)
    tests = cases.panels(panel)
    info.update(plan_sha256=digest(PLAN), cases=cm.key(tests))
    trials = {}
    with (
        TemporaryDirectory() as temp,
        Engine(engine(root, temp, plan["binary"]), PRESET, "reference") as cpu,
    ):
        with (work / "opened.json").open("xb") as marker:
            marker.write(canonical(info))
        for _, _, name, programs in events(plan):
            trials[name] = {
                k: cases.evaluate(cpu, v, panel if k in ("parent", "gain") else tests)
                for k, v in programs.items()
            }
    save_compressed(obs, trials)
    save(work / "receipt.json", dict(**info, observations_sha256=digest(obs)))
    print(digest(work / "receipt.json"), "measured")


def reduce(work, out):
    plan = frozen(work)
    receipt = read(work / "receipt.json")
    obs = work / "observations.gz"
    tests = cases.panels(confirmation(work, plan))
    check(
        receipt["plan_sha256"] == digest(PLAN)
        and receipt["observations_sha256"] == digest(obs)
        and receipt["cases"] == cm.key(tests),
        "outcome seal",
    )
    observations = json.loads(gzip.decompress(obs.read_bytes()))
    results = []
    for b, e, name, variants in events(plan):
        evidence = cases.reduce_event(e, variants, observations.pop(name), tests)
        results.append(
            dict(island=b["island"], pair=b["pair"], role=e["role"], birth=e["birth"], **evidence)
        )
    check(not observations, "unplanned event")
    out.mkdir()
    summary = []
    for role in ("primary", "secondary"):
        rows = [r for r in results if r["role"] == role]
        qualified = [r for r in rows if r["classification"] == "specific_reuse"]
        summary.append(
            dict(
                role=role,
                events=len(rows),
                confirmed=sum(r["confirmed"] for r in rows),
                qualified_islands=[r["island"] for r in qualified],
                qualified_pairs=sorted({r["pair"] for r in qualified}),
            )
        )
    # Preserve raw trials locally. Repeated identical controls share a summary only
    # after every output, stop and charge has matched.
    for row in results:
        for k in ("sham", "restored"):
            if k in row["variants"]:
                row["variants"][k] = dict(identical_to="original")
    publish(
        out / "results.json",
        canonical(dict(**receipt, limits=plan["limits"], summary=summary, events=results)) + b"\n",
    )
    print(digest(out / "results.json"), "reduced")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("freeze", "measure"):
        p = sub.add_parser(name)
        p.add_argument("archive", type=Path)
        p.add_argument("work", type=Path)
    p = sub.add_parser("reduce")
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.action == "reduce":
        reduce(args.work, args.out)
    else:
        (freeze if args.action == "freeze" else measure)(args.archive.resolve(), args.work)
