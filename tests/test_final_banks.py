"""Synthetic and engineering keys only. Never opens a measured campaign."""

from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import bank_report as report
import bank_preflight as preflight
import bank_recovery
import bank_rules as r
import bank_store as store
import campaign
from checkpoint5_summary import read, save, sha
from dictionary_engine import Engine, ROOT
import final_banks as runner
from opportunity import rows, rank
from paired_results import digest
from replacement_plan import material


def rejects(fn):
    try:
        fn()
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError("accepted invalid analysis")


def geometry():
    spec = r.configuration()["engineering"]
    recipe = campaign.configuration("panel-diversity")[1]
    counts = [[0] * 16 for _ in range(16)]
    for b in range(32000):
        g = (b // 16 - b) % 16
        counts[(15 + b) % 16][(b + g) % 16] += 1
    assert counts == [[125] * 16] * 16
    for b in (0, 1, 15, 16, 255, 256, 31999):
        groups = r.elections(spec["panel_seed"], b, recipe)
        for group, arm in zip(groups, recipe["arms"], strict=True):
            for i, offset in enumerate(arm["offsets"]):
                g = (b // 16 - b + offset) % 16
                base = r.panel(spec["panel_seed"], b, g, False)
                assert group[2 * i : 2 * i + 2] == base[2 * i : 2 * i + 2]
    rejects(lambda: r.required(dict(spec, required_cases_sha256="bad")))


def precheck():
    recipe = campaign.configuration("panel-diversity")[1]
    seed = recipe["engineering_seed"]
    s = r.configuration()["engineering"]
    first = s["challenge_seed"]
    original = preflight.validation(first)
    cases = deepcopy(original)
    cases[-1]["ports"] = r.panel(seed, 1, 15, False)[0]["ports"]

    def inject(n):
        return cases if n == first else original

    # Even a collision in the last pair must prevent the first election.
    with patch.object(preflight, "validation", inject):
        args = (recipe, seed, s["panel_seed"], 2)
        rejects(lambda: preflight.scan(*args, [first]))
        proof, _, _ = preflight.scan(*args, [first, first + 3])
        assert proof["challenge_seed"] == first + 3 and proof["rejected"][0]["case_indices"] == [
            159
        ]
        cases[-1]["ports"] = original[0]["ports"]
        rejects(lambda: preflight.scan(*args, [first]))
        cases[-1]["ports"] = r.challenge_cases(seed)[0]["ports"]
        rejects(lambda: preflight.scan(*args, [first]))
        cases[-1]["ports"] = r.elections(s["panel_seed"], 1, recipe)[1][3]["ports"]
        rejects(lambda: preflight.scan(*args, [first]))


def synthetic():
    # The supplied winner cannot promote a runner-up. Two clones of a working
    # program remain hidden behind both fresh winners, one distinct solution.
    ids = ["supplied", "miss", "pass", "pass"] + ["miss"] * 60
    bank = dict(
        slots=ids,
        priority=list(range(64)),
        winners=[0, 0, 1],
        winner_ids=["supplied", "supplied", "miss"],
    )
    values = dict(supplied=[0, 0], miss=[0, 4], **{"pass": [1, 160]})
    hidden = report.flags(bank, values)
    assert hidden == [1, 0, 0, 0, 2, 1]
    zero = [0] * 6
    a = [1, 1, 1, 0, 3, 2]
    b = [1, 0, 0, 1, 1, 1]
    data = report.summarize(
        [(0, hidden, zero), (1, zero, a), (2, a, b), (3, b, b), (4, zero, zero)]
    )
    assert data["primary"]["p"] == 1 and data["primary"]["neither"] == 1
    assert data["rows"]["Repeat"]["switch"] == dict(
        neither=3, both=0, left_only=1, right_only=1, delta=0
    )
    assert data["interaction"] == 1 and data["rows"]["Repeat"]["slots"][0] == 2
    rejects(lambda: report.summarize([(0, zero, [0, 1, 0, 0, 0, 0])]))
    rejects(lambda: report.summarize([(1, a, b)]))
    # Rank deferral only when the minimum hit count is zero.
    for hits, expected in ((12, 1), (0, 0)):
        scores = {(0, "a"): [None, hits, 12, 12, 21, 40], (0, "b"): [None, hits, 12, 12, 20, 40]}
        assert r.elect(["a", "b"], [0, 1], scores, 0) == expected
        assert r.elect(["a", "a"], [1, 0], scores, 0) == 1


def receipt(root, source):
    out = root / "mock"
    raw = out / "raw"
    results = raw / "study/results"
    results.mkdir(parents=True)
    cfg, recipe = campaign.configuration("panel-diversity")
    expected = r.configuration()["source"]
    job = dict(
        campaign=recipe["name"],
        revision=expected["revision"],
        machine="desktop",
        image_id=cfg["image_id"],
        mode="experiment",
        seconds=cfg["seconds"],
    )
    pins = dict(launch=job, binary_sha256="x", input_sha256="y")
    freeze = dict(**pins, campaign=cfg, manifest_sha256=r.key(source.spec))
    status = dict(status="complete", launch_sha256=r.key(job), raw=dict(sha256="fixture"))
    (results / "pairs.csv").write_bytes(b"fixture")
    study = dict(
        arms=expected["arms"],
        pairs=source.n,
        manifest_sha256=freeze["manifest_sha256"],
        sha256=digest(results / "pairs.csv"),
        recipe_sha256=expected["recipe_sha256"],
    )
    save(results / "review.json", study)
    save(raw / "study/manifest.json", source.spec)
    save(raw / "freeze.json", freeze)
    save(raw / "identity.json", pins)
    save(out / "launch.json", job)
    save(out / "status.json", status)
    campaign.issue(
        out, dict(status="complete", resources=status, freeze=freeze, study=study), "fixture"
    )
    # The fixture's self-consistent receipt cannot pass the frozen source check.
    rejects(lambda: r.source_receipt(out, expected, cfg))
    expected = dict(expected, pairs=source.n, pair_sha256=study["sha256"], archive_sha256="fixture")
    r.source_receipt(out, expected, cfg)
    (results / "pairs.csv").write_text("wrong")
    rejects(lambda: r.source_receipt(out, expected, cfg))
    (out / "summary.md").write_text("wrong")
    rejects(lambda: r.source_receipt(out, expected, cfg))


def parity(source, engine):
    record = r.run.load_block(source.root, "selection", 0)[0][0]
    programs, priorities, winner = r.recover(engine, record, source.bank)
    old = r.run.panels(source.spec["seed"], 0, source.recipe)[0][15]
    final = rows(bytes.fromhex(record["history"]), 15)
    ids = [sha(material(p)) for p in programs]
    unique = dict(zip(ids, programs))
    scores = r.evaluate(engine, [(0, list(unique.items()), old)], r.Counter())
    for h, row in zip(ids, final, strict=True):
        assert tuple(scores[0, h][1:8]) == row[2:7] + row[8:10]
    assert (
        winner
        == r.elect(ids, priorities, scores, 0)
        == min(range(64), key=lambda i: rank(final[i]))
    )
    bad = deepcopy(record)
    bad["final"]["sha256"] = "wrong"
    rejects(lambda: r.recover(engine, bad, source.bank))
    for p in r.controls(source.bank).values():
        unique[sha(material(p))] = p
    candidates = list(unique.items())
    quick, charges = r.classify(engine, candidates, source.cases)
    full, all_charges = r.classify(engine, candidates, source.cases, exhaustive=True, width=1)
    assert all(
        quick[h][0] == full[h][0] and (not quick[h][0] or quick[h] == full[h]) for h in unique
    )
    assert charges["traces"] < all_charges["traces"] == len(unique) * 160
    # Independently read every answer, including beyond the 12-trace score window.
    for h, p in candidates[-5:]:
        trials = r.run.score(engine, [p], source.cases, 3)[0]
        out = r.run.assess(source.cases, trials)
        assert [out["confirmed"], 160, out["work"], out["bill"]] == full[h]
    return r.key([list(scores.values()), quick, full])


def resume(source, root, engine):
    def progress(*args):
        pass

    def proceed():
        pass

    def pause():
        raise runner.Pause()

    pins = dict(test=1)
    uninterrupted = store.Store(root / "straight", pins)
    with closing(uninterrupted.db):
        straight = store.run(uninterrupted, engine, source, progress, proceed)
        expected = report.reduce(uninterrupted, root / "straight.gz", progress, proceed)
    path = root / "resume"
    old = dict(test=0)
    for phase in ("election", "validation"):
        db = store.Store(path, old if phase == "election" else pins)
        with closing(db.db):

            def stop(where, count, plan):
                if where == phase:
                    pause()

            try:
                store.run(db, engine, source, stop, proceed)
            except runner.Pause:
                pass
            else:
                raise AssertionError("missed interruption")
            if phase == "election":
                assert not db.get("seal") and not db.get("controls")
            else:
                assert db.get("controls") and db.get("seal") == straight["seal"]
        if phase == "election":
            original = digest(path)
            imported = root / "imported"
            imported.write_bytes(path.read_bytes())
            rejects(lambda: bank_recovery.migrate(imported, source, old, pins, 9))
            fresh = deepcopy(source.fresh)
            fresh[0][0] = "wrong"
            with patch.object(source, "fresh", fresh):
                rejects(lambda: bank_recovery.migrate(imported, source, old, pins, 10))
            coverage = bank_recovery.migrate(imported, source, old, pins, 10)
            assert coverage["completed"] == 10 and digest(path) == original
            path = imported
        else:
            rejects(lambda: bank_recovery.migrate(path, source, pins, old, 10))
    rejects(lambda: store.Store(path, dict(test=2)))
    db = store.Store(path, pins)
    with closing(db.db):
        actual = store.run(db, engine, source, progress, proceed)
        assert (
            actual["seal"] == straight["seal"]
            and actual["validation_sha256"] == straight["validation_sha256"]
        )
        assert report.reduce(db, root / "resumed.gz", progress, proceed) == expected
        h, body = db.db.execute("SELECT h,body FROM programs LIMIT 1").fetchone()
        rejects(lambda: db.register(h, b"other", {}))
        db.db.execute("UPDATE verdicts SET pass=1-pass WHERE h=?", (h,))
        rejects(lambda: db.prefix("validation", db.count(), progress))
        db.db.execute("UPDATE batches SET digest='bad' WHERE phase='election'")
        rejects(lambda: db.prefix("election", source.n, progress))
    return r.key([actual["seal"], actual["validation_sha256"], expected])


def launcher(root):
    # Assemble the actual full-mode launch without Docker or a real archive.
    def capture(*args):
        if args[0] == "git":
            return "" if "status" in args else "fixture"
        if args[1] == "image":
            return campaign.configuration("panel-diversity")[0]["image_id"]
        if args[1] == "inspect":
            return "exited"
        assert args[1] == "run" and "--detach" in args and "--gpus" in args
        assert args[-2:] == ("tools/final_banks.py", "supervise") and "3595" in args
        assert str(archive) + ":/archive:ro" in args
        assert str(work / "data") + ":/analysis" in args
        return "container-id"

    with (
        patch.object(Path, "home", return_value=root),
        patch.object(runner, "capture", capture),
        patch("checkpoint5.capture", capture),
        patch.object(runner, "pin_checkout", return_value=ROOT),
    ):
        archive = campaign.destination("panel-diversity") / "evidence"
        archive.mkdir(parents=True)
        (archive / "summary.sha256").touch()
        work = runner.destination(False)
        runner.launch(False, False)
        first = runner.current(work)
        (work / "source").symlink_to(ROOT, target_is_directory=True)
        rejects(lambda: runner.launch(False, False, pause_test=True))
        (first / "raw").mkdir()
        save(
            first / "raw/identity.json",
            dict(launch=read(first / "launch.json"), binary_sha256=sha(b"original")),
        )
        save(work / "data/binary.json", dict(attempt=1))
        (work / "data/engine").write_bytes(b"wrong")
        rejects(lambda: runner.launch(False, True))
        (work / "data/engine").write_bytes(b"original")
        runner.launch(False, True)
        last = runner.current(work)
        assert read(last / "launch.json")["restore_sha256"] == sha(b"original")
        assert first != last and read(last / "launch.json")["attempt"] == 2
        (last / "summary.sha256").touch()
        rejects(lambda: runner.launch(False, True))
        with patch.object(Path, "home", return_value=root / "new"):
            archive = campaign.destination("panel-diversity") / "evidence"
            archive.mkdir(parents=True)
            (archive / "summary.sha256").touch()
            work = runner.destination(False)
            (work / "data").mkdir(parents=True)
            (work / "source").symlink_to(ROOT, target_is_directory=True)
            (work / "data/engine").write_bytes(b"original")
            (work / "data/banks.sqlite").write_bytes(b"prefix")
            cfg = r.configuration()
            cfg["recovery"]["binary_sha256"] = sha(b"original")
            prepared = dict(
                previous=cfg["recovery"],
                completed=590,
                revision="fixture",
                config_sha256=r.CONFIG_KEY,
                database_sha256=sha(b"prefix"),
            )
            save(work / "recovery.json", prepared)
            with patch.object(r, "configuration", return_value=cfg):
                runner.launch(False, False)
                rejects(lambda: runner.launch(False, False))
                runner.launch(False, True)
                assert read(runner.current(work) / "launch.json")["recovery"] == prepared


def main(exe, backend):
    geometry()
    precheck()
    synthetic()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        launcher(root)
        config = read(ROOT / "configs/empty-laptop.json")
        config["physical"]["batch_cap"] = 8
        preset = root / "preset.json"
        save(preset, config)
        with Engine(exe, preset, backend) as engine:
            folder = root / "fixture"
            runner.fixture(engine, folder, 11)
            source = r.Source(folder, fixture_pairs=11)
            receipt(root, source)
            rejects(lambda: source.disjoint(source.cases))
            checks = parity(source, engine)
            with patch.object(store, "CHUNK", 512):
                science = resume(source, root, engine)
            source.seals[0] = "bad"
            rejects(lambda: list(source.read(0, range(10))))
        # Exact digests of the CPU reference including ranks, charges, seals and verdicts.
        assert checks == "625ce3d97ed82eaf01683d8362bfb9168c2ec2e3712722fd1d78247d5f918afd"
        assert science == "1b0643cb3cd7307b079b5129fc7911572a9c88b377f7053f0e94f2fc710de985"
        print("final banks", backend, checks, science)


if __name__ == "__main__":
    main(*sys.argv[1:])
