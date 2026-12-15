"""Checkpoint 8 engineering keys only. Compare the old selector, CPU and CUDA."""

import gzip
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import canonical, read, sha
from dictionary_cases import Stream, diagnostic, training
from dictionary_engine import Engine, ROOT, cases, order, program, winner
from dictionary_run import history, run_arm
from pressure import exposure
from pressure_archive import seal, transfer
from pressure_report import CAP, compact, table
from pressure_stats import analyze, effects, validate_world
from priority_flow import get_flow
from priority_stats import shadow
import slot_priority as protocol

exe, backend = sys.argv[1:3]
preset = ROOT / "configs/empty-desktop.json"


def reject(action):
    try:
        action()
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError("accepted invalid evidence")


def controls(cpu, target):
    panel = training(808, 101, 0, 1)["cases"] + diagnostic(808, 101)["cases"]

    def evaluate(bank, g=0, breed=True, arm="P"):
        def run(e):
            return e.evaluate(
                [dict(id=101, programs=bank, panel=panel)],
                seed=808,
                generation=g,
                policy=arm,
                slice=7,
                breed=breed,
            )

        data = run(cpu)
        assert data == run(target)
        return data

    zero = program(["OUT", 1])
    for f in cases("slot-priority-v1"):
        n = f["population"]
        seed, rep, g, entity, domain = f["key"]
        rng = Stream(seed, rep, g, entity, domain)
        assert [rng.uniform(i) for i in range(n, 1, -1)] == f["swaps"]
        assert [f["by_slot"][s] for s in f["order"]] == list(range(n))
        expected = dict(by_slot=f["by_slot"], draws=f["draws"])
        assert protocol.permutation(seed, rep, g, n) == expected
        assert evaluate([zero] * n, g, False)["priorities"] == [expected]
        plain = evaluate([zero] * n, g, True, "D")["worlds"][0]
        result = evaluate([zero] * n, g)
        assert result["priorities"] == [expected]
        rows = result["worlds"][0]
        seen = {}
        for s, (d, p) in enumerate(zip(plain, rows, strict=True)):
            a, b = d.pop("child"), p.pop("child")
            r, t = a.pop("receipt"), b.pop("receipt")
            left, right = r.pop("parent"), t.pop("parent")
            assert d == p and a == b and r == t
            if not s:
                assert left == 0 and right == f["order"][0] and r["tie"]
            else:
                i, j = pair = tuple(r["pair"])
                seen[pair] = right
                assert left == min(pair) and right == min(pair, key=f["by_slot"].__getitem__)
                assert r["tie"] == (i != j)
        if n == 64:
            assert seen[35, 19] == seen[19, 35] == 35 and seen[46, 46] == 46

    # A nonzero weaker class restores the original cost and size comparisons.
    scan = cases()["evaluator_only"]["linear_scan"]
    expensive = dict(scan, main=scan["main"] + [["END"]])
    bank = [scan, expensive, zero, program(["END"])]
    result = evaluate(bank)
    rows = result["worlds"][0]
    assert rows[0]["rank"][0] and len({order(r, True) for r in rows}) == 4
    assert rows[0]["child"]["receipt"]["parent"] == winner(rows, True) == 0
    # Priority starts with slots 1, 7, 4. The first two are more expensive.
    ranked = evaluate([scan, expensive] * 4)["worlds"][0]
    assert ranked[0]["child"]["receipt"]["parent"] == 4
    for r in rows[1:]:
        t = r["child"]["receipt"]
        assert t["parent"] == min(t["pair"], key=lambda j: order(rows[j], True))

    reader = program(*cases("pressure-v1")["reader"])
    late = program(["ST", 0, 0], ["LD", 1, 0], ["OUT", 1])
    nested = program(["CALL", 0, 2, 1, 0, 0], ["OUT", 2])
    nested["definitions"] = {"0": [["LD", 0, 1], ["ADD", 0, 0, 0]]}
    flow = evaluate([reader, late, nested, scan])["worlds"][0]
    for i, (mat, row) in enumerate(zip([reader, late, nested, scan], flow, strict=True)):
        for case, t in zip(panel[12:], row["trials"][12:], strict=True):
            events = get_flow(mat, case, t)
            if i < 3:
                assert len(events) == 4
                assert all(e["sources"] == [2, 0, 1][i] for e in events)
                assert all(e["loads"][0][3] == (i != 1) for e in events)


def design():
    specs = protocol.design("experiment")
    assert exposure(specs) == CAP
    assert "".join(s["arm"] for s in specs) == "DPPD" * 4
    for arm in protocol.ARMS:
        assert [r for s in specs if s["arm"] == arm for r in s["replicates"]] == list(range(64))
    assert all(
        s["local"] and s["deferred"] and s["seed"] == s["transfer"]["seed"] == 8 for s in specs
    )
    empty = effects({i: dict(D=0, P=0) for i in range(64)}, "DP")
    assert 0.0457 < empty["arms"]["P"]["upper95"] < 0.0458
    e = effects({i: dict(D=0, P=int(i < 3)) for i in range(4)}, "DP")["estimates"]["P-D"]
    assert e["exact_two_sided_p"] == 0.25 and e["mean"] == 0.75 and e["se"] == 0.25
    reject(lambda: effects({0: dict(P=0)}, "DP"))


def corrupt(root, target):
    folder = root / "0P"
    front = folder / "latest.json"
    saved = front.read_bytes()
    last = folder / "g004.json.gz"
    raw = last.read_bytes()
    spec = protocol.manifest("engineering", "P")
    w = next(history(folder))["worlds"][0]
    w["paths"][0]["unknown"] = not w["paths"][0]["unknown"]
    reject(lambda: validate_world(w, spec, None, 0, read(front)["run"]))
    for key in ("draws", "sha256", "by_slot"):
        row = read_gzip(raw)
        priority = row["worlds"][0]["priority"]
        priority[key] = 0
        data = canonical(row)
        last.write_bytes(gzip.compress(data))
        index = read(front)
        index["records"][-1] = sha(data)
        front.write_bytes(canonical(index))
        reject(lambda: run_arm(target, folder, spec, 1, resume=True))
    last.write_bytes(raw)
    front.write_bytes(saved)
    # A matched final generation with mismatching exogenous panel identity.
    row = read_gzip(raw)
    row["worlds"][0]["selection_hash"] = "corrupt"
    data = canonical(row)
    last.write_bytes(gzip.compress(data))
    index = read(front)
    index["records"][-1] = sha(data)
    front.write_bytes(canonical(index))
    reject(lambda: seal(root, "engineering", protocol))
    last.write_bytes(raw)
    front.unlink()
    reject(lambda: analyze(root, "engineering", protocol))
    front.write_bytes(saved)


def read_gzip(raw):
    import json

    return json.loads(gzip.decompress(raw))


def main():
    if len(sys.argv) > 3:
        root, arm, step = sys.argv[3:]
        with Engine(exe, preset, backend) as engine:
            run_arm(
                engine,
                Path(root) / ("0" + arm),
                protocol.manifest("engineering", arm),
                2 if step == "pause" else 1,
                7 if step == "pause" else 3,
                stop=2 if step == "pause" else None,
                resume=step == "resume",
            )
        return
    design()
    with (
        Engine(exe, preset, "reference") as cpu,
        Engine(exe, preset, backend) as target,
        tempfile.TemporaryDirectory() as d,
    ):
        controls(cpu, target)
        root = Path(d)
        for arm in protocol.ARMS:
            spec = protocol.manifest("engineering", arm)
            name = "0" + arm
            full = root / "full" / name
            result = run_arm(cpu, full, spec, 1)
            if arm == "D":
                # Entire engineering history from the Checkpoint 7 reference executable.
                assert (
                    result["history"]
                    == "17f37a0e07587e7c481d837769124903eb2572e238924b0e8d4879f10c6445f3"
                )
            for step in ("pause", "resume", "resume"):
                subprocess.run(
                    [sys.executable, "-B", __file__, exe, backend, root, arm, step], check=True
                )
                latest = read(root / name / "latest.json")
                if step == "pause":
                    assert len(latest["records"]) == 2
                else:
                    assert latest == read(full / "latest.json")
            for row in history(full):
                for w in row["worlds"]:
                    before = canonical(w)
                    contests = shadow(spec, row["generation"], w)
                    assert before == canonical(w)
                    assert sum(contests[k] for k in ("self", "unequal", "tied_slots")) == (
                        7 if "children" in w else 0
                    )
        for e, folder in ((cpu, root / "full"), (target, root)):
            transfer(e, folder, "engineering", protocol)
        data = analyze(root, "engineering", protocol)
        assert data == analyze(root / "full", "engineering", protocol)
        assert table(data["effects"]["rows"]).startswith("replicate,D,P,P-D")
        for arm, state in compact(data)["arms"].items():
            assert len(state["choices"]) == 3 and all(
                sum(x["final_founders"].values()) == 8 for x in state["replicates"].values()
            )
            assert state["counts"]["attempts"] == 84
            for champ in data["batches"]["0" + arm]["winners"]:
                assert champ["choices"][arm] == champ["id"][2]
        corrupt(root, target)
        print("PASS", backend, "permutation, selector, shadows, GET paths, seals and restart")


if __name__ == "__main__":
    main()
