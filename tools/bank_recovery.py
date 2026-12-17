"""One-way, offline recovery of the pinned CP17 election-only prefix into a new directory."""

from contextlib import closing
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import bank_rules as rules
from bank_store import Store, release_material
import campaign
from checkpoint5 import ROOT, capture, pin_checkout
from checkpoint5_summary import canonical, check, read, save, sha
from paired_results import digest
from replacement_plan import material

# Changes allowed relative to the interrupted run. The VM, replay, scoring,
# persistence format, reduction, recipe and prior protocol must remain identical.
CHANGES = {
    "configs/analyses/final-banks-v2.json",
    "tools/bank_preflight.py",
    "tools/bank_rules.py",
    "tools/bank_recovery.py",
    "tools/final_banks.py",
    "tests/test_final_banks.py",
}


def validate_prefix(store, source, pins, expected):
    db = store.db
    check(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "damaged recovery database")
    check(
        db.execute("SELECT name FROM state").fetchall() == [("pins",)]
        and store.get("pins") == pins
        and not db.execute("SELECT 1 FROM verdicts LIMIT 1").fetchone()
        and not db.execute("SELECT 1 FROM batches WHERE phase!='election' LIMIT 1").fetchone(),
        "recovery requires an unsealed election-only prefix",
    )
    refs = set()
    stop = 0
    for start, stop, items, costs, _ in store.batches("election"):
        check(
            stop - start == len(items) == rules.run.BATCH
            and costs["logical_traces"] == len(items) * 128 * 24,
            "incomplete election batch",
        )
        for i, item in enumerate(items, start):
            check(
                item["pair"] == i
                and item["source"] == source.seals[i]
                and item["panels"] == source.fresh[i]
                and len(item["banks"]) == 2,
                "recovery binding",
            )
            for bank in item["banks"]:
                slots, winners = bank["slots"], bank["winners"]
                check(
                    len(slots) == 64
                    and sorted(bank["priority"]) == list(range(64))
                    and len(winners) == 3
                    and all(0 <= i < 64 for i in winners)
                    and bank["winner_ids"] == [slots[i] for i in winners],
                    "damaged bank map",
                )
                refs.update(slots)
    check(stop == expected < source.n and len(refs) == store.count(), "recovery coverage")
    for i, (index, h, body) in enumerate(db.execute("SELECT * FROM programs ORDER BY id"), 1):
        check(i == index and h in refs and sha(material(json.loads(body))) == h, "damaged material")
        refs.remove(h)
        if not i % 1024:
            release_material()
    release_material()
    check(not refs, "missing material")
    return dict(completed=stop, programs=store.count())


def migrate(path, source, old, new, expected):
    # This function only operates on the staged copy. Never loosen Store.bind
    # or mutate the old pins in place on the interrupted run.
    store = Store.readonly(path)
    with closing(store.db):
        coverage = validate_prefix(store, source, old, expected)
    store = Store(path, old)
    with closing(store.db), store.db:
        store.db.execute("UPDATE state SET data=? WHERE name='pins'", (canonical(new),))
        store.bind("import", dict(**coverage, previous_pins=rules.key(old)))
        check(store.get("pins") == new, "recovery pin persistence")
    return coverage


def prepare():
    config = rules.configuration()
    frozen = config["recovery"]
    origin = campaign.destination("final-banks-v1")
    target = campaign.destination("final-banks-v2")
    check(not target.exists(), "recovery destination exists")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use clean recovery checkout")
    revision = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    attempt = origin / "attempt-0001"
    job = read(attempt / "launch.json")
    status = read(attempt / "status.json")
    raw = attempt / "raw"
    old = read(raw / "pins.json")
    check(
        read(origin / "current.json") == {"attempt": 1}
        and capture("docker", "inspect", "--format", "{{.State.Status}}", job["container"])
        == "exited"
        and not (attempt / "summary.sha256").exists()
        and status["status"] == "incomplete"
        and status["error"] == "ValueError: validation overlap"
        and status["launch_sha256"] == rules.key(job)
        and job == read(raw / "identity.json")["launch"]
        and job["revision"] == old["revision"] == frozen["revision"]
        and rules.key(old) == frozen["pins_sha256"]
        and old["config_sha256"] == config["base_sha256"]
        and old["binary"] == frozen["binary_sha256"],
        "wrong interrupted analysis",
    )
    before, after = read(raw / "inputs.json"), campaign.inputs()
    changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    check(
        rules.key(before) == old["inputs"] and changed <= CHANGES,
        "unexpected implementation change",
    )
    source = rules.Source(campaign.destination(config["source"]["campaign"]) / "evidence")
    check(
        source.receipt == old["source"]
        and rules.key(source.spec) == old["manifest_sha256"]
        and rules.key(source.seals) == old["source_seal"]
        and dict(
            old["settings"],
            challenge_seed=source.settings["challenge_seed"],
            required_cases_sha256=rules.key(source.cases),
        )
        == source.settings,
        "changed election inputs",
    )
    new = dict(
        old,
        revision=revision,
        inputs=rules.key(after),
        config_sha256=rules.CONFIG_KEY,
        settings=source.settings,
    )
    original = origin / "data"
    wal = original / "banks.sqlite-wal"
    check(not wal.exists() or not wal.stat().st_size, "uncheckpointed source WAL")
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "prepared"
        work = stage / "data"
        work.mkdir(parents=True)
        for name, field in (("banks.sqlite", "database_sha256"), ("engine", "binary_sha256")):
            shutil.copyfile(original / name, work / name)
            check(digest(work / name) == frozen[field], "source digest " + name)
        path = work / "banks.sqlite"
        coverage = migrate(path, source, old, new, frozen["pairs"])
        pin_checkout(stage, revision)
        receipt = dict(
            **coverage,
            revision=revision,
            config_sha256=rules.CONFIG_KEY,
            pins_sha256=rules.key(new),
            database_sha256=digest(path),
            previous=frozen,
        )
        save(stage / "recovery.json", receipt)
        check(digest(original / "banks.sqlite") == frozen["database_sha256"], "source changed")
        stage.rename(target)
    print(canonical(receipt).decode())


if __name__ == "__main__":
    prepare()
