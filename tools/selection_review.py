"""Checkpoint 29.1 — Algorithm Discovery. Compact the verified, sealed comparison."""

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

import association as a
from association_review import example
import association_selection as task
import campaign
from checkpoint5_summary import check, read
from dictionary_engine import Engine, ROOT
import discovery as d
from discovery_lineage import path
from discovery_store import Archive, STRIDE
from opportunity import fingerprint, rows
from paired_results import digest
import selection_metrics as metrics
import zero_eval as ze

REPORT = "de2d90df4aed8a6250227a3dfb59d640eb446ceeb0e167a0fa26534c881c1c40"
KEYS = [0, 1, 4]


def label_check(vm, program):
    # Post hoc only. Hold the B history fixed and vary the single live label.
    cases = [a.example("B", 5, key, 3, (41, 83), 0, False) for key in KEYS]
    trials = ze.detailed(vm, program, cases)
    return [
        dict(key=k, outputs=t["outputs"], status=t["status"], passed=ze.correct(t, case))
        for k, t, case in zip(KEYS, trials, cases, strict=True)
    ]


def endpoint(store, entry, role):
    lead = entry["leads"][role]
    case = example(store, entry["island"], lead["generation"], lead["slot"])
    check(case["sha256"] == lead["sha256"], "changed endpoint")
    return dict(
        **case,
        pair=entry["pair"],
        screen=entry["screen"],
        founder_slot=lead["founder_slot"],
        trajectory_AB=lead["joint_AB"],
        confirmation=lead["confirmation_flags"],
        transfer=lead["transfer_flags"],
        probes={k: [p["passed"], p["swaps"]] for k, p in lead["probes"].items()},
        fault_pairs=lead["fault_pairs"],
        decoy_errors=[lead["confirmation"][k]["false_hits"] for k in ("F", "zero_F")],
    )


def original_contest(store, near):
    # The original contest helper assumes raw ranking. Compare the recorded
    # draws and incoming edges without using that assumption on the new arms.
    base = metrics.BASE["diagnostic"]
    original = base["contest"]
    i, g, slot = (original[k] for k in ("island", "generation", "slot"))
    check(
        (i, g, slot) == (near["island"], near["generation"], near["slot"])
        and near["sha256"] == base["near_misses"][str(i)]["sha256"],
        "different reader",
    )
    (data,) = store.db.execute("SELECT log FROM turns WHERE island=? AND g=?", (i, g)).fetchone()
    bank = rows(zlib.decompress(data), 0)
    check(
        bank[slot][0] == fingerprint(near["program"])
        and list(bank[slot][2:8]) == original["score"],
        "different score",
    )
    draws = {}
    for dest, row in enumerate(bank[1:], 1):
        draw = [*row[11:13], row[27] & 63, (row[27] >> 6) & 63]
        if slot in draw:
            draws[dest] = draw
    check(draws == {v["destination"]: v["draw"] for v in original["contests"]}, "different draws")
    edges = store.edges(i)
    return dict(
        score=original["score"],
        elite=bank[0][10],
        winners=[[dest, bank[dest][10]] for dest in draws],
        same_former_winners=[
            example(store, i, g, item["winner"]["slot"])["sha256"] == item["winner"]["sha256"]
            for item in original["contests"]
        ],
        terminal_descendants=sum(path(edges, 4096 // STRIDE, s)[g] == slot for s in range(64)),
        terminal_champion_descends=path(edges, 4096 // STRIDE, 0)[g] == slot,
    )


def inspect(store, study, vm):
    winners, near, champions = [], [], []
    for e in study["catalog"]:
        if a.PRIMARY in e["leads"]:
            lead = e["leads"][a.PRIMARY]
            item = endpoint(store, e, a.PRIMARY)
            item.update(
                gates=lead["gates"],
                verified=lead["verified"],
                joint_C=lead["stretch_C"],
                descendants=len(e["terminal"]["nominee_descendants"]),
                post_hoc_B=label_check(vm, item["program"]),
            )
            winners.append(item)
        if e["arm"] == "Opaque" and e["screen"]["AB"][0] is not None:
            near.append(endpoint(store, e, a.NEAR))
            champions.append(endpoint(store, e, a.TERMINAL))
    contest = original_contest(store, next(v for v in near if v["island"] == 377))
    return dict(winners=winners, opaque_AB=near, terminal_champions=champions, contest_377=contest)


def review(root, vm):
    out = d.current(root)
    campaign.receipt(out)
    check(digest(out / "report.json") == REPORT, "wrong release report")
    r = read(out / "report.json")
    pins, job = r["freeze"]["pins"], r["freeze"]["launch"]
    check(
        not r["study"]["engineering"] and digest(vm.exe) == pins["binary"],
        "campaign binary",
    )
    groups = {metrics.RAW: task.baseline()}
    members = {}
    for name in task.POLICIES:
        folder, m = task.member_report(root, r, name)
        study = m["study"]
        check(a.cm.key(study) == r["members"][name]["study_sha256"], "study mismatch")
        groups[name] = metrics.extract(study, study["effort"], lambda e: e["screen"])
        archive = folder / "data/history.sqlite"
        check(
            not any(archive.parent.glob("history.sqlite-*"))
            and digest(archive) == m["store_sha256"],
            "archive mismatch",
        )
        store = Archive(archive, readonly=True)
        with closing(store.db):
            cases = inspect(store, study, vm)
        members[name] = dict(
            **cases,
            study_sha256=a.cm.key(study),
            nominations=study["nominations"],
            store_sha256=m["store_sha256"],
            store_bytes=m["store_bytes"],
            phases_s={k: v["wall_s"] for k, v in m["phases"].items() if "wall_s" in v},
            verdicts=sum(x["unique"] for arm in study["validation"].values() for x in arm.values()),
            **{k: study[k] for k in ("search", "paired", "milestone", "arms")},
        )
    rebuilt = metrics.comparison(groups)
    check(a.cm.key(rebuilt) == a.cm.key(r["study"]["comparison"]), "changed comparison")
    changes = {
        name: [
            [i, x[0], y[0]]
            for i, (x, y) in enumerate(
                zip(groups[metrics.RAW]["rows"], groups[name]["rows"], strict=True)
            )
            if x[0] != y[0]
        ]
        for name in task.POLICIES
    }
    return dict(
        report_sha256=REPORT,
        pins=pins,
        attempt=job["attempt"],
        approved_s=job["approved"],
        elapsed_s=r["resources"]["elapsed_s"],
        monitor=r["resources"]["monitor"],
        device=r["device"]["aggregate_bounds"],
        members=members,
        first_A_changes_from_raw=changes,
        **r["study"],
    )


if __name__ == "__main__":
    root = d.destination("campaign", "desktop", task)
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "engine"
        exe.write_bytes((root / "data/engine").read_bytes())
        exe.chmod(0o700)
        with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
            print(a.cm.canonical(review(root, vm)).decode())
