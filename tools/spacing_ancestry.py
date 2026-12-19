"""Checkpoint 28 — Controlled Research. Follow the nominated 307 path across one gap."""

import argparse
import os
from contextlib import closing
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import campaign
from checkpoint5 import capture
from checkpoint5_summary import canonical, check, publish, read, save, sha
from dictionary_engine import Engine, ROOT
import discovery
import discovery_eval as ev
import discovery_lineage as dl
from discovery_report import artifact_lineage
from discovery_store import Archive, STRIDE
from history_store import decode
from opportunity import ROW
from paired_results import digest
from replacement_plan import material
import reread
import reread_edits as edits
import spacing_review as sr
import zero_review as review
import zero_eval as ze
import zero_lineage as zl
import zero_loss
import zero_spacing as z

TITLE = "Checkpoint 28 — Controlled Research"
TAG = dict(title=TITLE, track="Controlled Research")
STUDY = "6c261b1e4bdfa90487816b3af4b8b2540a09aa27b2776368f0a63933e0d52669"
ISLAND, START, END = 307, 2880, 2944
CASES = 16 * 15
ANCHOR = next(e for e in read(ROOT / "docs/fixtures/spacing-paths-v1.json")["examples"]
              if e["island"] == ISLAND)


def panel():
    traces = []
    for a in range(16):
        for b in range(16):
            if a == b:
                continue
            for middle, expected in ((a, 41), (b, 17)):
                ports = [[1, a, 41, 1], [1, b, 17, 1], [0, b, 0, 1],
                         [0, middle, 0, 1], [0, b, 0, 1]]
                answers = z.zw.oracle(ports)[0]
                check(answers == [None, None, 17, expected, 17], "cross-read oracle")
                traces.append(dict(ports=ports, answers=answers, wallet=5120))
    return traces


def extract(store, report):
    entry = report["study"]["catalog"][ISLAND]
    item, samples, records, proof = artifact_lineage(store, report, ISLAND, zl.FULL)
    banks = store.observations(ISLAND, 4096)
    edges = store.edges(ISLAND)
    slots = bytes.fromhex(item["slots"])
    path = dl.nomination_path(banks, edges, item["age"], item["slot"])
    check(
        entry["leads"][zl.FULL]["verified"] and entry["arm"] == "Spaced"
        and all(item[k] == v for k, v in path.items())
        and len(slots) - 1 == item["age"] * STRIDE == END == proof["edges"]
        and item["bits"][-2:] == [[3, 3], [7, 7]]
        and samples[-2:] == [material(ANCHOR[k]) for k in ("prior", "nominee")],
        "expected island 307 path",
    )
    raw = bytes.fromhex(records)
    zero_loss.check_records(raw, slots, edges)
    # The earlier prefix is authenticated by the archived record and sample commitments.
    part = raw[START * ROW.size:]
    package = dict(
        choice=dict(slots=slots[START:].hex(), edits=sum(not r[13] & 32 for r in ROW.iter_unpack(part))),
        founder=zero_loss.assembly(samples[-2]), program=zero_loss.assembly(samples[-1]),
        records=part.hex(), evidence=dict(records_sha256=sha(part), edges=END - START),
        full_slots_sha256=sha(slots), full_records_sha256=sha(raw), evidence_sha256=z.cm.key(proof),
    )
    return package


def change(before, after, action):
    key, pos = action["body"], action["pos"]
    if action["kind"] == "drop":
        return dict(**action, removed=edits.body(before, key), added=[])
    n, m = edits.span(action, before, after)
    return dict(**action, removed=edits.body(before, key)[pos : pos + n],
                added=edits.body(after, key)[pos : pos + m])


def inheritance(programs, actions):
    """Conservative row identity. An identical reappearance cannot revive a broken link."""
    positions = [1]
    inline = None
    for j, action in enumerate(actions[1:], 1):
        if not action:
            continue
        at = START + j
        key, pos = action["body"], action["pos"]
        if key != "main":
            if inline is None and key == "0":
                return dict(inline=None, interrupted=at, reason="definition edited")
            continue
        parent, child = programs[j-1:j+1]
        n, m = edits.span(action, parent, child)
        if inline is None and action["kind"] == "inline" and pos == positions[0]:
            check(parent["main"][pos] == ANCHOR["prior"]["main"][1]
                  and parent["definitions"]["0"] == ANCHOR["prior"]["definitions"]["0"]
                  and child["main"][pos:pos+m] == [["LD", 7, 0], ["ST", 0, 4]],
                  "inherited expansion")
            positions = [pos, pos + 1]
            inline = at
        elif any(pos <= p < pos + n for p in positions):
            return dict(inline=inline, interrupted=at, reason="tracked row edited")
        else:
            positions = [p + (m - n if p >= pos + n else 0) for p in positions]
    check(inline is not None and positions == [2, 4], "unexpected final row identities")
    return dict(inline=inline, final_rows=positions)


def evaluate(cpu, program, screen, cases):
    raw = material(program)
    row = ev.classify(cpu, [raw], screen, 1, version=2)[0]
    trials = ze.detailed(cpu, program, cases)
    passed = [ze.correct(t, c) for t, c in zip(trials, cases, strict=True)]
    success = [a and b for a, b in zip(passed[::2], passed[1::2], strict=True)]
    # These traces differ only in the address supplied at the second read.
    sensitive = sum(
        a["status"] == b["status"] == "COMPLETE"
        and len(a["outputs"]) == len(b["outputs"]) == 3
        and a["outputs"][1] is not None and b["outputs"][1] is not None
        and a["outputs"][1] != b["outputs"][1]
        for a, b in zip(trials[::2], trials[1::2], strict=True)
    )
    return dict(
        sha256=sha(raw), bytes=len(raw), bits=list(ze.flags(row)), cross=sum(success),
        sensitive=sensitive, alternating=sum(passed[::2]), repeated=sum(passed[1::2]),
        cross_mask=hex(sum(1 << i for i, ok in enumerate(success) if ok)),
        work=sum(t["work"] for t in trials), bill=sum(t["bill"] for t in trials),
        screen_sha256=z.cm.key(row), trials_sha256=z.cm.key(trials),
    ), row, trials


def transitions(rows):
    flags = dict(
        sensitive=[r["sensitive"] > 0 for r in rows],
        cross=[r["cross"] == CASES for r in rows],
        joint=[r["bits"][1] == 7 for r in rows],
    )

    def crossings(bits, target):
        return [START + j for j in range(1, len(bits)) if bits[j] == target != bits[j-1]]

    return ({k: crossings(v, True) for k, v in flags.items()},
            {k: crossings(v, False) for k, v in flags.items()})


def intervention(cpu, programs, actions, rows, birth, screen, cases):
    j = birth - START
    parent, child = programs[j-1:j+1]
    action = actions[j]
    undo, redo = edits.exact_gain(parent, child, action)

    def test(variants, index):
        out = {k: evaluate(cpu, p, screen, cases)[0] for k, p in variants.items()}
        check(out["original"] == out["sham"] == out.get("restored", out["original"]) == rows[index],
              "sham or rescue mismatch")
        return out

    local = test(dict(original=child, sham=decode(material(child)), reverted=undo, restored=redo), j)
    check(local["reverted"] == rows[j-1], "parent not recovered")
    mapping = edits.endpoint(programs, actions, j)
    endpoint = test(edits.variants(programs[-1], mapping, action["body"]), -1)
    if "at_birth" in mapping:
        mapping["at_birth"] += START
    return dict(birth=birth, local=local, mapping=mapping, endpoint=endpoint)


def analyze(cpu, package, screen, saved):
    programs, actions = edits.reconstruct(cpu, package)
    cases = panel()
    check(len(programs) == END - START + 1 and len(cases) == 2 * CASES, "interval size")
    cache, rows, events = {}, [], []
    for j, program in enumerate(programs):
        raw = material(program)
        if raw not in cache:
            cache[raw] = evaluate(cpu, program, screen, cases)
        result, row, trials = cache[raw]
        rows.append(result)
        if j in (0, len(programs)-1):
            zl.compare_rows(saved[raw], row)
        if not actions[j]:
            continue
        before = programs[j-1]
        previous = cache[material(before)][2]
        event = change(before, program, actions[j])
        event.update(birth=START+j, changed_trials={
            k: sum(a[k] != b[k] for a, b in zip(previous, trials, strict=True))
            for k in ("outputs", "status", "work", "bill", "touched")
        })
        events.append(event)
    check((rows[0]["bits"], rows[-1]["bits"]) == ([3, 3], [7, 7])
          and (rows[0]["cross"], rows[-1]["cross"]) == (0, CASES)
          and (rows[0]["sensitive"], rows[-1]["sensitive"]) == (0, CASES), "anchor responses")
    gains, losses = transitions(rows)
    tests = [intervention(cpu, programs, actions, rows, b, screen, cases)
             for b in sorted({v[0] for v in gains.values()})]
    return dict(package=package, events=events, rows=rows, distinct=len(cache), gains=gains,
                losses=losses, inherited=inheritance(programs, actions), tests=tests,
                probes_sha256=z.cm.key(cases), screen_sha256=z.cm.key(screen))


def source(root):
    out = discovery.current(root)
    summary = campaign.receipt(out)
    report = read(out / "report.json")
    pins = report["freeze"]["pins"]
    science = pins["science"]
    data = root / "data"
    check(
        pins == read(data / "identity.json") and pins["revision"] == sr.SOURCE
        and pins["mode"] == "campaign" and not science["engineering"]
        and science["design"] == z.KEY and science["seed"] == z.SEEDS["search"]
        and (science["pairs"], science["rounds"]) == (512, 4096)
        and report["store_sha256"] == sr.ARCHIVE and z.cm.key(report["study"]) == STUDY
        and z.brief(report) == summary and not any(data.glob("history.sqlite-*"))
        and (data / "history.sqlite").stat().st_size == report["store_bytes"]
        and digest(data / "engine") == pins["binary"], "expected the completed CP26 campaign",
    )
    return report


def worker(root, out, revision):
    zero_loss.readonly(root)
    report = source(root)
    pins = report["freeze"]["pins"]
    store = Archive(root / "data/history.sqlite", readonly=True)
    with closing(store.db), TemporaryDirectory() as tmp:
        screen = store.get("pools")["screen"]
        check(store.get("freeze") == pins and z.cm.key(screen) == pins["science"]["pools"]["screen"],
              "screen identity")
        package = extract(store, report)
        anchors = [material(package[k]) for k in ("founder", "program")]
        saved = ev.lookup(store, "screen", anchors, version=2)
        exe = reread.engine(root, tmp, pins["binary"])
        with Engine(exe, reread.PRESET, "reference") as cpu:
            analysis = analyze(cpu, package, screen, saved)
        # Terminal programs are separate observations and never select an intervention.
        details = []
        for i in (307, 699):
            entry = report["study"]["catalog"][i]
            check(store.get("choice", i)[zl.TERMINAL]["slot"] == 0, "terminal slot")
            details.append(review.detail(entry, store, 4096))
        terminal = sr.terminals(dict(selected=details, store_sha256=sr.ARCHIVE, study_sha256=STUDY))
    save(out / "analysis.json", dict(
        **TAG, revision=revision, source=sr.SOURCE, study=STUDY, store_sha256=sr.ARCHIVE,
        image_id=pins["image_id"], binary=pins["binary"], backend="reference",
        island=ISLAND, start=START, end=END, terminal=terminal, **analysis,
    ))


def brief(data):
    rows = data["rows"]

    def score(r):
        return f"{r['bits'][1]}/{r['sensitive']}/{r['cross']}"

    info = data["inherited"]
    lines = [
        f"# {TITLE} · Island 307, births {START+1}–{END}",
        f"{len(data['events'])} changes, {data['distinct']} distinct programs. "
        f"Inherited call inline at {info['inline'] or 'unproven'}.",
        (f"Tracked expansion survives in main rows {info['final_rows']} (zero based)."
         if "final_rows" in info else
         f"Exact row tracking ended at {info['interrupted']} · {info['reason']}."),
        "Joint screen mask (7 = ABC) / middle answer differs / both correct (240 pairs).",
        f"At {START} · {score(rows[0])}. At {END} · {score(rows[-1])}.",
    ]
    for name in ("sensitive", "cross", "joint"):
        lines.append(f"{name} gains {data['gains'][name]} · losses {data['losses'][name]}")
    for e in data["events"]:
        j = e["birth"] - START
        if (e["kind"] not in ("inline", "factor", "drop")
                and score(rows[j-1]) == score(rows[j])):
            continue

        def listing(key):
            return sr.listing(dict(main=e[key], definitions={})) or "∅"

        lines.append(f"{e['birth']} {e['kind']} {e['body']}[{e['pos']}] "
                     f"{listing('removed')} → {listing('added')} · {score(rows[j])}")
        if e["kind"] == "inline":
            c = e["changed_trials"]
            lines.append(f"  Changed outputs/status/work/bill/touches on {c['outputs']}/"
                         f"{c['status']}/{c['work']}/{c['bill']}/{c['touched']} of 480 trials.")
    for test in data["tests"]:
        local, final = test["local"], test["endpoint"]
        mapping = test["mapping"]
        effect = (f"{score(final['reverted'])} → {score(final['restored'])}"
                  if "reverted" in final else f"excluded ({mapping['status']})")
        lines.append(f"Undo → restore edit {test['birth']} · at birth "
                     f"{score(local['reverted'])} → {score(local['restored'])} · at {END} {effect}.")
    lines += ["One ancestral path. Intermediate screens are diagnostic.", "", data["terminal"]]
    return "\n".join(lines) + "\n"


def display(out):
    receipt = read(out / "receipt.json")
    path = out / "analysis.json"
    check(receipt["analysis_sha256"] == digest(path), "analysis checksum")
    result = read(path)
    text = brief(result)
    check(result["study"] == STUDY and result["store_sha256"] == sr.ARCHIVE
          and result["revision"] == receipt["revision"] and (out / "summary.md").read_text() == text,
          "unexpected report")
    print(text, end="")
    print("Reader", result["revision"], "· analysis", receipt["analysis_sha256"])


def launch(root, out):
    check(not reread.git("status", "--porcelain"), "clean checkout required")
    revision = reread.git("rev-parse", "HEAD").decode()
    image = source(root)["freeze"]["pins"]["image_id"]
    check(capture("docker", "image", "inspect", "--format", "{{.Id}}", image) == image,
          "original Docker image required")
    print("Checking one 64-birth path with the archived reference engine.", flush=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        subprocess.run([
            "docker", "run", "--rm", "--init", "--network", "none", "--gpus", "all",
            "--memory", "3g", "--memory-swap", "3g", "--cpus", "2",
            "--user", f"{os.getuid()}:{os.getgid()}",
            "-v", f"{ROOT}:/work:ro", "-v", f"{root}:/archive:ro",
            "-v", f"{work}:/output", "-w", "/work", image,
            "timeout", "-k", "5", "180", "python3", "-B", "tools/spacing_ancestry.py",
            "--worker", revision,
        ], check=True)
        check(reread.git("rev-parse", "HEAD").decode() == revision
              and not reread.git("status", "--porcelain"), "checkout changed during analysis")
        path = work / "analysis.json"
        result = read(path)
        check(result["revision"] == revision and result["image_id"] == image
              and result["study"] == STUDY and result["store_sha256"] == sr.ARCHIVE, "run identity")
        publish(work / "summary.md", brief(result).encode())
        save(work / "receipt.json", dict(**TAG, revision=revision, analysis_sha256=digest(path)))
        check(not out.exists(), "destination already present")
        work.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--read", action="store_true")
    group.add_argument("--worker", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return worker(Path("/archive"), Path("/output"), args.worker)
    out = Path.home() / "cp28-review"
    if not args.read and not out.exists():
        launch(discovery.destination("campaign", "desktop", z), out)
    display(out)


if __name__ == "__main__":
    main()
