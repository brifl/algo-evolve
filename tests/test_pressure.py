"""Instrument and restart checks using only engineering populations and evaluator controls."""

from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read
from dictionary_cases import Stream, training
from dictionary_engine import Engine, ROOT, program, cases, winner
from dictionary_run import history, run_arm
from pressure_archive import transfer
from pressure_stats import analyze, effects, validate_world
from pressure import ARMS, design, exposure, inherit, manifest, readout, sensitivity, verify_local

exe, backend = sys.argv[1:3]
preset = ROOT / "configs/empty-desktop.json"
fixture = cases("pressure-v1")


def controls(cpu, target):
    panel = training(606, 101, 0, 1)["cases"]

    def batch(bank, arm="B", generation=0):
        def call(e):
            return e.evaluate(
                [dict(id=101, programs=bank, panel=panel)],
                seed=707,
                generation=generation,
                policy=arm,
                breed=True,
                slice=7,
            )["worlds"][0]

        rows = call(target)
        assert rows == call(cpu)
        return rows

    for a, b, plain, late in fixture["edges"]:
        rows = [dict(rank=a), dict(rank=b)]
        assert winner(rows) == plain and winner(rows, True) == late
    for row, k, options in fixture["fields"]:
        mat = program(row, ["END"], ["END"])
        if row[0] == "CALL":
            mat["definitions"] = {str(i): [["ADD", 0, 1, 2], ["ST", 0, 1]] for i in (0, 2, 6)}
        fields = cpu.request("fields", program=mat, pos=0)
        assert (fields[k] if k >= 0 else fields) == options
    for x in (0, 1, 2**32 - 1, 2**31):
        out = cpu.request("fields", program=program(["IMM", 2, x]), pos=0)[1]
        assert out == list(
            dict.fromkeys([(x - 1) % 2**32, (x + 1) % 2**32] + [x ^ (1 << i) for i in range(32)])
        )
    simple = program(["OUT", 4])
    sample = batch([simple] * 10)
    plain = batch([simple] * 10, "A")
    for item in fixture["vectors"]:
        s = item["slot"]
        r = sample[s]["child"]["receipt"]
        for domain, key in ((4, "d4"), (7, "d7")):
            stream = Stream(707, 101, 0, s, domain)
            assert [stream.uniform(2**32) for _ in item[key]] == item[key]
        assert r["edit_draws"] == len(item["d4"]) and r["local"]["draws"] == len(item["d7"])
        assert r["row"] == item["row"] and r["u7"] == item["u7"]
        if "field" in item:
            assert all(r["local"][k] == item[k] for k in ("before", "after", "field"))
        else:
            assert r["row"] == plain[s]["child"]["receipt"]["row"]
    no_op = batch([program(["END"])] * 6)[5]["child"]["receipt"]["local"]
    assert no_op["noop"] and no_op["draws"] == 1 and no_op["field"] == -1
    good = cases()["evaluator_only"]["linear_scan"]
    bad = cases()["evaluator_only"]["linear_scan"]
    bad["main"][16] = ["OUT", 2]
    reader = program(*fixture["reader"])
    for arm in ARMS:
        rows = batch([simple, reader, bad, good], arm)
        assert [r["rank"] for r in rows] == fixture["rank"]
        assert rows[0]["child"]["receipt"]["parent"] == 3
        assert rows[1]["trials"][0]["executed"] == [12, 6, 6, 6]
        pair = batch([reader, simple], arm)
        assert pair[0]["child"]["receipt"]["parent"] == int(arm in "AB")
        stopped = batch(
            [program(["END"], ["IN", 0, 0], ["ST", 0, 1], ["LD", 0, 1], ["OUT", 1])], arm
        )
        assert stopped[0]["trials"][0]["executed"] == [0] * 4
    repair = batch([bad] * 57, "B", 16)[56]["child"]
    assert repair["material"] == good
    local = repair["receipt"]["local"]
    assert (local["field"], local["before"], local["after"]) == (0, 2, 5)
    nested = cases("platform-v1")["genomes"]["nested"]
    for orig, edited in zip(batch([nested] * 64, "A"), batch([nested] * 64, "B"), strict=True):
        left, right = [z["child"]["receipt"] for z in (orig, edited)]
        assert all(left[k] == right[k] for k in ("u7", "kind", "pos", "body", "pair"))
        if not right.get("local", {}).get("chosen"):
            assert orig["child"]["material"] == edited["child"]["material"]


def ancestry():
    empty = effects({i: dict.fromkeys(ARMS, 0) for i in range(32)})
    assert 0.089 < empty["arms"]["A"]["upper95"] < 0.090
    assert all(v["mean"] == v["se"] == 0 for v in empty["estimates"].values())
    full = effects({i: dict(A=0, B=1, C=0, D=0) for i in range(3)})
    assert full["estimates"]["interaction"]["mean"] == -1
    assert full["estimates"]["local"]["mean"] == 0.5

    def child(parent, x, g, used=False):
        return inherit(parent, x, [101, g, 1], used)

    f = child(None, False, 0)
    a = child(f, True, 1, True)
    assert a["event"] == "origin" and a["use"] == a["origin"]
    lost = child(a, False, 2)
    assert lost["event"] == "lost" and child(lost, True, 3)["event"] == "restored"
    assert child(child(child(f, None, 1), False, 2), True, 3)["event"] == "ambiguous"
    assert child(child(child(None, True, 0), False, 1), True, 2)["event"] == "restored"
    b = child(f, True, 1)
    assert child(b, True, 2, True)["use"] == [101, 2, 1] and not b["use"]
    answers = [[1], [2], [2], [1]]
    ts = [dict(after_put=[[0]] * 3 + [[i]], outputs=x) for i, x in enumerate(answers)]
    assert sensitivity(ts, 2) and readout(ts, answers, 2)
    ts[0]["after_put"].pop()
    assert sensitivity(ts, 2) is None
    ts[0]["outputs"] = ts[1]["outputs"] = [None]
    assert not readout(ts, answers, 2)
    assert exposure(design("experiment")) == dict(
        slots=262144, attempts=249984, search=4194304, transfer=41728, work=17350787072
    )


def main():
    if len(sys.argv) > 3:
        root, arm, step = sys.argv[3:]
        with Engine(exe, preset, backend) as engine:
            run_arm(
                engine,
                Path(root) / ("0" + arm),
                manifest("engineering", arm),
                2 if step == "pause" else 1,
                7 if step == "pause" else 3,
                stop=2 if step == "pause" else None,
                resume=step == "resume",
            )
        return
    ancestry()
    with (
        Engine(exe, preset, "reference") as cpu,
        Engine(exe, preset, backend) as target,
        tempfile.TemporaryDirectory() as d,
    ):
        controls(cpu, target)
        root = Path(d)
        for arm in ARMS:
            spec = manifest("engineering", arm)
            full = root / "full" / ("0" + arm)
            run_arm(cpu, full, spec, 1)
            for step in ("pause", "resume", "resume"):
                subprocess.run(
                    [sys.executable, "-B", __file__, exe, backend, root, arm, step], check=True
                )
                if step == "pause":
                    assert len(read(root / ("0" + arm) / "latest.json")["records"]) == 2
                else:
                    assert read(root / ("0" + arm) / "latest.json") == read(full / "latest.json")
            for row in history(full):
                for w in row["worlds"]:
                    for b in w.get("children", []):
                        verify_local(spec, w["bank"][b["receipt"]["parent"]], b)
        for engine, folder in ((cpu, root / "full"), (target, root)):
            transfer(engine, folder, "engineering")
        assert analyze(root, "engineering") == analyze(root / "full", "engineering")

        def reject(action):
            try:
                action()
            except (ValueError, FileNotFoundError):
                return
            raise AssertionError("accepted altered evidence")

        world = next(history(root / "0A"))["worlds"][0]
        world["children"][1]["parent_id"][2] ^= 1
        reject(
            lambda: validate_world(
                world, manifest("engineering", "A"), None, 0, read(root / "0A/latest.json")["run"]
            )
        )
        for p in (root / "0A/latest.json", root / "transfer/101.json.gz"):
            saved = p.with_suffix(".removed")
            p.rename(saved)
            reject(lambda: analyze(root, "engineering"))
            saved.rename(p)
        print("PASS", backend, "local edits, rank, controls, paths and restart")


if __name__ == "__main__":
    main()
