"""Checkpoint 27 — Engineering and Optimization. Check grouping and cold partial-batch recovery."""

from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import test_zero_write as fixture
from checkpoint5_summary import canonical, read, save
import confirmation_benchmark as c
from dictionary_engine import Engine, ROOT
import discovery
import discovery_eval as ev
from discovery_store import Archive
from replacement_plan import material
from test_discovery import noop, rejects
import zero_eval as ze
import zero_lineage as zl
import zero_spacing as z


def decisions():
    rows = [
        dict(name=name, grouped=not name.startswith("serial"), study="fixture",
             wall_s=40 if name.startswith("serial") else 37,
             confirmation_s=9 if name.startswith("serial") else 6)
        for name in (*c.ORDER, "resume")
    ]
    assert c.decision(rows, "fixture")["passed"]
    rows[1]["wall_s"] = 39.9
    assert not c.decision(rows, "fixture")["passed"]
    rows[4]["study"] = "changed"
    rejects(lambda: c.decision(rows, "fixture"))
    assert discovery.grouped_confirmation(z)
    assert not discovery.grouped_confirmation(z.zw)
    assert not discovery.grouped_confirmation(z.cm)
    rejects(lambda: discovery.run(dict(mode="campaign", grouped=True), None, {}, None, None, z.zw))


def main(exe):
    decisions()
    pins, _, pools = z.resolve(True, 1, 64, noop)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        preset = root / "preset.json"
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        save(preset, cfg)
        with Engine(exe, preset, "reference") as vm:
            raws = [material(p) for p in ze.control_programs().values()]
            cases = pools["screen"]
            single = [ev.classify(vm, [raw], cases, 1, version=2)[0] for raw in raws]
            mixed = list(zip(raws, single, strict=True)) * 17
            assert len(mixed) > 64
            grouped = ev.scalar_batch(vm, "screen", mixed, pools, version=2)
            assert grouped == single * 17
            wrong = deepcopy(single[0])
            wrong["A"]["bill"] += 1
            rejects(lambda: ev.scalar_batch(vm, "screen", [(raws[0], wrong)], pools, version=2))
            fixture.positive(root, vm, vm, pins, pools)
            # Exercise the production assessment branch with the same synthetic archive.
            pins = dict(pins, engineering=False)
            path = root / "positive.sqlite"
            store = Archive(path)
            with closing(store.db):
                expected = canonical(zl.reduction(store, pins, pools, noop, noop))
                with store.db:
                    store.db.execute("DELETE FROM evidence WHERE kind='replay'")

                def pause(stage, done, n):
                    if stage == "confirmation" and done == 1:
                        raise InterruptedError()

                try:
                    zl.assess(store, vm, vm, pins, pools, 2, pause, noop, grouped=True)
                except InterruptedError:
                    pass
                assert store.get("replay", 0) and store.get("replay", 1) is None
        store = Archive(path)
        with closing(store.db), Engine(exe, preset, "reference") as vm:
            zl.assess(store, vm, vm, pins, pools, 2, noop, noop, grouped=True)
            assert canonical(zl.reduction(store, pins, pools, noop, noop)) == expected
    print(c.TITLE, "reference PASS")


if __name__ == "__main__":
    main(sys.argv[1])
