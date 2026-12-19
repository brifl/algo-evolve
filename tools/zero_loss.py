"""Checkpoint 25 — Controlled Research. Freeze the last exit using v2 screens only."""

import argparse
from contextlib import closing
import gzip
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import channel_memory as cm
from checkpoint5_summary import check, read, save, sha
from dictionary_engine import Engine, ROOT
import discovery_eval as ev
from discovery_report import artifact_lineage
from discovery_store import Archive, STRIDE, WINDOW
from history_store import decode
from opportunity import ROW
from paired_results import digest
import reread
import reread_edits as edits
from replacement_plan import material
import zero_eval
from zero_lineage import compare_rows
import zero_write as zw

TITLE = "Checkpoint 25 — Controlled Research"
CONFIG = read(ROOT / "configs/analyses/zero-loss-v1.json")
KEY = "ca8694a69214b3d70f60f7c1b180a8df8f1135437cd92e9a7fb154815afa7dd7"
check(cm.key(CONFIG) == KEY, "changed loss protocol")
SOURCE, LIMITS = CONFIG["source"], CONFIG["limits"]
FIRST, LAST = (CONFIG["interval"][k] for k in ("first_bank", "last_bank"))
TEST = CONFIG["intervention"]
ARMS = CONFIG["accounting"]["arms"]
LABEL = dict(title=TITLE, track=CONFIG["track"], config=KEY)
PLAN = ROOT / "docs/results/checkpoint-25/plan.json"


def controls():
    fixture = ROOT / CONFIG["fixture"]
    check(
        sha(fixture.read_bytes().replace(b"\r\n", b"\n")) == CONFIG["fixture_sha256"],
        "fixture digest",
    )
    return read(fixture)


def assembly(raw):
    """Match replay_path's mutable JSON rows, including jumps inside definitions."""
    p = decode(raw)
    return dict(
        main=list(map(list, p["main"])),
        definitions={k: list(map(list, rows)) for k, rows in p["definitions"].items()},
    )


def boundary():
    rows = []
    for a in TEST["boundary_channels"]:
        for x in TEST["boundary_values"]:
            for op in (1, 0):
                ports = [
                    [k, a, v, TEST["boundary_price"]]
                    for k, v in ((0, 0), (1, x), (0, 0), (op, 0), (0, 0), (0, 0))
                ]
                rows.append(
                    dict(ports=ports, answers=zw.oracle(ports)[0], wallet=TEST["boundary_wallet"])
                )
    return rows


def inputs(pools, schedule):
    """Recreate only the specified 64 matched panels and verify each 16-bank seal."""
    pair = SOURCE["pair"]
    panels = {name: [] for name in ARMS}
    for g in range(FIRST, LAST):
        for name, panel in zip(ARMS, zw.panels(zw.SEEDS["search"], pair, g), strict=True):
            panels[name].append(panel)
    seals = {}
    for arm, name in enumerate(ARMS):
        hashes = [
            cm.panel_hash(panels[name][i : i + WINDOW]).hex()
            for i in range(0, LAST - FIRST, WINDOW)
        ]
        check(
            "".join(hashes)
            == schedule[str(2 * pair + arm)][FIRST // WINDOW * 64 : LAST // WINDOW * 64],
            "matched panel seal",
        )
        seals[name] = hashes
    tests = {k: pools["confirmation"][k] for k in TEST["confirmation"]}
    check(all(len(rows) == 192 for rows in tests.values()), "confirmation coverage")
    tests["operation"] = pools["diagnostic"]["twins"]["B"]
    tests["boundary"] = boundary()
    check(len(tests["operation"]) == 24 and len(tests["boundary"]) == 128, "probe coverage")
    for k in ("operation", "boundary"):
        for a, b in zip(tests[k][::2], tests[k][1::2], strict=True):
            check(
                a["ports"][3][0] == 1
                and zw.modify(a, 3, 0) == b
                and a["wallet"] == 5120
                and all(p[3] == 64 for p in a["ports"]),
                "unmatched twins",
            )
    return dict(panels=panels, tests=tests, seals=seals)


def check_records(raw, slots, edges):
    check(len(raw) == ROW.size * (len(slots) - 1), "record count")
    for g, row in enumerate(ROW.iter_unpack(raw)):
        link = edges[64 * g + slots[g + 1]]
        check(
            row[10] == slots[g] == (link & 63) and (link >> 6) == int(not row[13] & 32),
            f"parent or change flag at birth {g + 1}",
        )


def interval(cpu, store, report, target):
    i = target["island"]
    item, samples, records, proof = artifact_lineage(store, report, i, target["role"])
    entry = report["study"]["catalog"][i]
    slots = bytes.fromhex(item["slots"])
    raw = bytes.fromhex(records)
    check(
        entry["pair"] == i // 2 == SOURCE["pair"]
        and entry["arm"] == target["arm"]
        and entry["origin"] == sha(store.bank(i, 0)) == target["origin"]
        and target["founder_slot"] == slots[0] == item["origin"]
        and slots[-1] == item["slot"] == target["slot"]
        and target["generation"] == len(slots) - 1 == item["age"] * STRIDE == proof["edges"]
        and list(slots[::STRIDE]) == item["samples"]
        and sha(samples[-1]) == item["sha256"] == target["sha256"]
        and cm.key(proof) == target["evidence_sha256"]
        and sha(raw) == target["records_sha256"],
        "wrong nominated path",
    )
    check_records(raw, slots, store.edges(i))
    # Do not call the artifact CLI replay here. That would also run fresh probes.
    replay = cpu.request("replay_path", founder=decode(samples[0]), records=records)
    check(
        replay["samples"] == list(map(sha, samples)) and material(replay["program"]) == samples[-1],
        "full path replay",
    )
    for a in target["published_anchors"]:
        check(
            slots[a["bank"]] == a["slot"] and sha(samples[a["bank"] // STRIDE]) == a["sha256"],
            "published anchor",
        )
    part = raw[FIRST * ROW.size : LAST * ROW.size]
    rows = list(ROW.iter_unpack(part))
    path = slots[FIRST : LAST + 1]
    package = dict(
        choice=dict(slots=path.hex(), edits=sum(not r[13] & 32 for r in rows)),
        founder=assembly(samples[FIRST // STRIDE]),
        program=assembly(samples[LAST // STRIDE]),
        records=part.hex(),
        evidence=dict(records_sha256=sha(part), edges=len(rows)),
    )
    programs, actions = edits.reconstruct(cpu, package)
    check(
        material(programs[0]) == samples[FIRST // STRIDE]
        and material(programs[-1]) == samples[LAST // STRIDE],
        "interval replay",
    )
    return dict(
        slots=list(path),
        materials=[material(p).hex() for p in programs],
        edits=actions,
        records=part.hex(),
        samples=proof["samples"],
        full_slots_sha256=sha(slots),
    )


def masks(cpu, store, screen, paths):
    # One verified evaluator and pool per invocation. Key by full material bytes.
    keys = list(dict.fromkeys(bytes.fromhex(h) for path in paths for h in path["materials"]))
    rows = ev.classify(cpu, keys, screen, 1, version=2)
    cache = dict(zip(keys, rows, strict=True))
    for path, target in zip(paths, SOURCE["paths"], strict=True):
        raws = list(map(bytes.fromhex, path["materials"]))
        saved = ev.lookup(store, "screen", [raws[0], raws[-1]], version=2)
        for raw, row in saved.items():
            # The campaign's GPU rows lack the scalar-only dynamic call counter.
            compare_rows(row, cache[raw])
        path["bits"] = [list(zero_eval.flags(cache[k])) for k in raws]
        path["untested"] = [[t for t in "ABC" if "zero_" + t not in cache[k]] for k in raws]
        check(
            [path["bits"][0], path["bits"][-1]] == target["masks_at_first_and_last"],
            "endpoint masks",
        )
    return len(cache)


def transitions(bits, index):
    passed = [pair[index] & 3 == 3 for pair in bits]
    return dict(
        start=passed[0],
        end=passed[-1],
        exits=[FIRST + j for j in range(1, len(bits)) if passed[j - 1] and not passed[j]],
        gains=[FIRST + j for j in range(1, len(bits)) if not passed[j - 1] and passed[j]],
    )


def select(bits):
    joint = transitions(bits, 1)
    check(joint["start"] and not joint["end"] and joint["exits"], "missing final exit on 240")
    return joint["exits"][-1]


def variants(parent, child, action):
    check(action is not None and material(parent) != material(child), "exit on copy")
    undo, redo = edits.exact_gain(parent, child, action)
    sham = assembly(material(child))
    check(material(sham) == material(child), "sham changed material")
    return dict(
        parent=parent, child=child, sham_child=sham, reverted_child=undo, restored_child=redo
    )


def mutation(parent, child, action):
    key, pos = action["body"], action["pos"]
    if action["kind"] == "drop":
        return dict(**action, removed=edits.body(parent, key), inserted=[])
    removed, added = edits.span(action, parent, child)
    detail = dict(
        **action,
        removed=edits.body(parent, key)[pos : pos + removed],
        inserted=edits.body(child, key)[pos : pos + added],
    )
    if action["kind"] == "factor":
        (new,) = child["definitions"].keys() - parent["definitions"].keys()
        detail["new_definition"] = {new: edits.body(child, new)}
    return detail


def selection(paths):
    birth = select(paths[0]["bits"])
    j = birth - FIRST
    branches = []
    for target, p in zip(SOURCE["paths"], paths, strict=True):
        check(
            len(p["bits"]) == len(p["slots"]) == len(p["materials"]) == len(p["edits"]) == 65
            and [p["bits"][0], p["bits"][-1]] == target["masks_at_first_and_last"],
            "interval coverage",
        )
        branches.append(
            dict(
                island=target["island"],
                samples_sha256=cm.key(p["samples"]),
                full_slots_sha256=p["full_slots_sha256"],
                slots_sha256=sha(bytes(p["slots"])),
                materials_sha256=cm.key([sha(bytes.fromhex(x)) for x in p["materials"]]),
                records_sha256=sha(bytes.fromhex(p["records"])),
                masks_sha256=cm.key(p["bits"]),
                changes=[
                    dict(bank=FIRST + k, masks=bits, untested=p["untested"][k])
                    for k, bits in enumerate(p["bits"])
                    if not k or bits != p["bits"][k - 1] or p["untested"][k] != p["untested"][k - 1]
                ],
                ordinary=transitions(p["bits"], 0),
                joint=transitions(p["bits"], 1),
                adjacent_slots=p["slots"][j - 1 : j + 1],
                adjacent_sha256=[sha(bytes.fromhex(h)) for h in p["materials"][j - 1 : j + 1]],
                adjacent_masks=p["bits"][j - 1 : j + 1],
            )
        )
    p = paths[0]
    parent, child = [assembly(bytes.fromhex(h)) for h in p["materials"][j - 1 : j + 1]]
    action = p["edits"][j]
    programs = variants(parent, child, action)
    change = mutation(parent, child, action)
    event = dict(
        birth=birth,
        first_exit=branches[0]["joint"]["exits"][0],
        island=240,
        edit=change,
        inverse=dict(
            body=change["body"],
            pos=change["pos"],
            remove=change["inserted"],
            insert=change["removed"],
            delete_definitions=list(change.get("new_definition", {})),
            original_jump_targets={
                str(i): row[2] for i, row in enumerate(parent["main"]) if row[0] == "JNZ"
            },
        ),
        programs=programs,
        hashes={k: sha(material(v)) for k, v in programs.items()},
    )
    return dict(branches=branches, event=event, exclusions=[], rule=CONFIG["selection"])


def identity():
    check(not reread.git("status", "--porcelain"), "dirty checkout")
    return dict(
        **LABEL,
        revision=reread.git("rev-parse", "HEAD").decode(),
        tools=reread.git("rev-parse", "HEAD:tools").decode(),
    )


def readonly(path):
    check(os.statvfs(path).f_flag & os.ST_RDONLY, "read-only mount required")


def freeze(root, release, work):
    info = identity()
    controls()
    readonly(root)
    readonly(release)

    def git(*args):
        return (
            subprocess.check_output(
                [
                    "git",
                    "--no-optional-locks",
                    "-c",
                    f"safe.directory={release}",
                    "-C",
                    release,
                    *args,
                ]
            )
            .decode()
            .strip()
        )

    check(
        git("rev-parse", "HEAD") == SOURCE["revision"] and not git("status", "--porcelain"),
        "changed release",
    )
    check(not work.exists(), "fresh workspace required")
    report = reread.archive(root, SOURCE)
    pins = report["freeze"]["pins"]
    science = pins["science"]
    check(
        pins["revision"] == SOURCE["revision"]
        and pins["binary"] == SOURCE["binary"]
        and read(root / "data/binary.json")
        == dict(revision=SOURCE["revision"], sha256=SOURCE["binary"])
        and science["pairs"] == 256
        and science["rounds"] == 4096,
        "release pins",
    )
    store = Archive(root / "data/history.sqlite", True)
    with closing(store.db), TemporaryDirectory() as tmp:
        pools, schedule = store.get("pools"), store.get("schedule")
        check(
            store.get("freeze") == pins
            and store.get("search") == report["study"]["search"]
            and store.get("nominations") == report["study"]["nominations"]
            and store.get("cache_identity") == cm.key([pins, science["pools"], 2])
            and cm.key(schedule) == science["schedules"]
            and {k: cm.key(v) for k, v in pools.items()} == science["pools"],
            "sealed campaign",
        )
        probes = inputs(pools, schedule)
        with Engine(reread.engine(root, tmp, SOURCE["binary"]), reread.PRESET, "reference") as cpu:
            paths = [interval(cpu, store, report, t) for t in SOURCE["paths"]]
            check(
                sum(len(p["samples"]) for p in paths) == LIMITS["full_path_samples"]
                and sum(t["generation"] for t in SOURCE["paths"]) == LIMITS["full_path_edges"],
                "path bounds",
            )
            unique = masks(cpu, store, pools["screen"], paths)
    chosen = selection(paths)
    work.mkdir()
    reread.save_compressed(work / "paths.gz", dict(**LABEL, paths=paths, inputs=probes))
    plan = dict(
        **info,
        source=SOURCE,
        limits=LIMITS,
        interval=CONFIG["interval"],
        **chosen,
        pools=science["pools"],
        schedule=science["schedules"],
        unique=unique,
        inputs_sha256=cm.key(probes),
        seals=probes["seals"],
        probes={k: cm.key(v) for k, v in probes["tests"].items()},
        paths_sha256=digest(work / "paths.gz"),
    )
    save(work / "plan.json", plan)
    print("Frozen", digest(work / "plan.json"), "birth", chosen["event"]["birth"])


def frozen(work):
    info = identity()
    plan = read(PLAN)
    check(
        reread.git("show", "HEAD:" + str(PLAN.relative_to(ROOT))) == PLAN.read_bytes().strip()
        and plan["tools"] == info["tools"]
        and plan["config"] == KEY
        and plan["source"] == SOURCE
        and digest(PLAN) == digest(work / "plan.json")
        and digest(work / "paths.gz") == plan["paths_sha256"],
        "commit intact plan and tools first",
    )
    data = json.loads(gzip.decompress((work / "paths.gz").read_bytes()))
    check(
        cm.key(data["inputs"]) == plan["inputs_sha256"]
        and all(plan[k] == v for k, v in selection(data["paths"]).items()),
        "changed paths or cases",
    )
    return plan, data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("archive", type=Path)
    f.add_argument("release", type=Path)
    f.add_argument("work", type=Path)
    args = parser.parse_args()
    freeze(args.archive.resolve(), args.release.resolve(), args.work.resolve())
