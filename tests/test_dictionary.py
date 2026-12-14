"""Frame-by-frame differential and independent dictionary known-answer checks."""

import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from dictionary_engine import Engine, ROOT, cases, program, directed, order
from dictionary_cases import Stream, trace, training, diagnostic, transfer_case, LOADS

exe, backend = sys.argv[1:]
preset = ROOT / "configs/empty-laptop.json"
d = cases()
b = cases("dictionary-binding-v1")
positive = d["evaluator_only"]
controls = {
    **positive,
    **b["evaluator_only"],
    "zero": program(["OUT", 0]),
    "silent": program(["END"]),
}


def compare(programs, panel, **opts):
    worlds = [dict(id=101, programs=programs, panel=panel)]
    ref = cpu.evaluate(worlds, **opts)
    out = other.evaluate(worlds, **opts)
    assert out == ref, (opts, str(out)[:250], str(ref)[:250])
    return out["worlds"][0], out.get("states")


def prefix(c, f):
    return {**c, "ports": c["ports"][:f], "answers": c["answers"][:f]}


def fixtures():
    supplied = directed()
    for c, source in zip(supplied, d["cases"], strict=True):
        assert c["answers"] == source["outputs"]
    binding = []
    for source in b["cases"]:
        c = trace([x[:3] for x in source["ports"]])
        assert c["answers"][4:] == source["expected_get"]
        binding.append(c)
    # Every prefix is a fresh cold start, including both branches of the fork.
    for slice_size in (1, 7, 64):
        for f in range(1, 1 + max(len(c["ports"]) for c in supplied)):
            panel = [prefix(c, f) for c in supplied + binding]
            rows, states = compare(list(controls.values()), panel, slice=slice_size, audit=True)
            for i, name in enumerate(controls):
                for j, c in enumerate(panel):
                    state = states[i * len(panel) + j]
                    trial = rows[i]["trials"][j]
                    assert state["frame"]["work"] == trial["work"]
                    assert trial["bill"] == trial["work"] + sum(state["touched"])
                    if name in positive:
                        assert trial["status"] == "COMPLETE"
                        assert trial["outputs"] == [x for x in c["answers"] if x is not None]
                        if j < 6 and len(c["ports"]) == len(supplied[j]["ports"]):
                            want = d["cases"][j]["expected"][name]
                            assert (
                                trial["work"] == want["work"]
                                and sum(state["touched"]) == want["touched_words"]
                            )
                            if "memory" in want:
                                assert state["memory"] == want["memory"]
                    if j >= 6 and name in b["cases"][j - 6]["expected"]:
                        want = b["cases"][j - 6]["expected"][name]
                        if f == 4:
                            assert state["memory"] == want["before_get"]
                        if f == 8:
                            assert trial["outputs"] == want["outputs"]
                            assert trial["work"] == want["work"] and trial["bill"] == want["bill"]
                            assert sum(state["touched"]) == want["words"]
    rows, states = compare(list(controls.values()), binding, audit=True)
    assert [r["rank"][1] for r in rows] == [16, 16, 12, 0, 8, 0]
    assert sum(t["present"] + t["absent"] for t in rows[2]["trials"][:2]) == 8
    changed = copy.deepcopy(binding)
    for c in changed:
        c["answers"][4:] = [53] * 4
    mutated, actual = compare(list(controls.values()), changed, audit=True)
    assert states == actual and mutated[0]["rank"][1] == 0
    for a, z in zip(rows, mutated):
        for t, u in zip(a["trials"], z["trials"]):
            assert t["outputs"] == u["outputs"]
    for spec in d["hot_key_prices"]:
        hot = next(c for c in supplied if c["case"] == "hot_key")
        ops = [p[:3] for p in hot["ports"]]
        panel = [trace(ops, spec["word_price"], w) for w in (5120, spec["credits"])]
        rows, _ = compare(list(positive.values()), panel)
        for name, row in zip(positive, rows):
            full, tight = row["trials"]
            assert full["bill"] == spec[name]
            assert tight["frames"] - 4 == spec["get_completions"][name]
            assert row["rank"][3] == full["bill"] + (
                tight["bill"] if tight["status"] == "COMPLETE" else spec["credits"]
            )


def ledger():
    op = [[1, 0, 0]]

    def check(g, wallet, status, work, bill, **opts):
        rows, states = compare([g], [trace(op, 3, wallet)], audit=True, **opts)
        t = rows[0]["trials"][0]
        assert (t["status"], t["work"], t["bill"], t["wallet"]) == (
            status,
            work,
            bill,
            wallet - bill,
        )
        return states[0]

    # Pay one setup IMM and verify the synthetic 8-credit frontier, then
    # the 4-credit ST, 1-credit LD, and denied ST at a new address.
    g = program(["IMM", 2, 1], ["ST", 0, 1], ["LD", 1, 0], ["ST", 2, 1])
    for taken, bill in ((1, 1), (2, 5), (3, 6)):
        check(g, 9, "YIELD", taken, bill, slice=taken, one_slice=True)
    v = check(g, 9, "CREDIT_LIMIT", 3, 6)
    assert v["root_next"] == 3 and v["touched"][:2] == [True, False]
    store = program(["ST", 0, 1])
    check(store, 4, "COMPLETE", 1, 4)
    check(store, 3, "CREDIT_LIMIT", 0, 0)
    check(program(["IMM", 0, 16], ["LD", 1, 0]), 2, "FAULT", 2, 2)
    check(program(["IMM", 0, 16], ["LD", 1, 0]), 1, "CREDIT_LIMIT", 1, 1)
    nested = cases("platform-v1")["genomes"]["nested"]
    nested["definitions"]["0"][0] = ["ST", 0, 1]
    v = check(nested, 6, "CREDIT_LIMIT", 3, 3)
    assert v["root_next"] == 3 and not v["stack"] and not any(v["touched"])
    v = check(nested, 7, "CREDIT_LIMIT", 4, 7)
    assert v["memory"][3] == 4 and len(v["stack"]) == 2
    check(nested, 3, "FRAME_LIMIT", 3, 3, frame=3)
    check(nested, 3, "LIFETIME_LIMIT", 3, 3, frame=3, lifetime=3)
    check(nested, 3, "YIELD", 3, 3, slice=3, one_slice=True)
    # A first touch on frame 1 remains purchased after a price change.
    panel = trace([[1, 3, 2], [0, 3, 0]], 3, 5)
    panel["ports"][1][3] = 64
    rows, _ = compare([store], [panel])
    assert rows[0]["trials"][0]["wallet"] == 0


def edits():
    e = cases("dictionary-edits-v1")
    masks = cpu.request("sites", program=e["material"])
    assert masks == {k: [[-1, p] for p in v] for k, v in e["main_sites"].items()}
    panel = training(606, 101, 0, 4)["cases"] + diagnostic(606, 101)["cases"]
    for policy in ("baseline", "eligible"):
        rows, _ = compare([e["material"]] * 10, panel, breed=True, policy=policy)
        for vector in e["vectors"]:
            if policy not in vector:
                continue
            slot = vector["slot"]
            rng = Stream(606, 101, 0, slot, 4)
            assert [rng.uniform(2**32) for _ in vector["words"]] == vector["words"]
            r = rows[slot]["child"]["receipt"]
            assert [r[k] for k in ("kind", "body", "pos", "edit_draws", "result")] == vector[policy]
        rows, _ = compare(cpu.founders(606, 101, 64), panel, breed=True, policy=policy)
        for i, row in enumerate(rows):
            r = row["child"]["receipt"]
            rng = Stream(606, 101, 0, i, 3)
            pair = [rng.uniform(64), rng.uniform(64)] if i else range(64)
            if i:
                assert r["pair"] == pair
            assert r["parent"] == min(pair, key=lambda x: (order(rows[x]), x))
            if i and policy == "eligible":
                assert r["kind"] == "COPY" or r["structural"]
    nested = cases("platform-v1")["genomes"]["nested"]
    masks = cpu.request("sites", program=nested)
    assert masks["DROP_DEF"] == [] and [1, 0] in masks["INLINE"] and [-1, 3] in masks["INLINE"]
    assert [0, 0] not in masks["DELETE"] and [0, 2] in masks["INSERT"]
    rows, _ = compare([nested] * 32, panel, breed=True, policy="eligible")
    assert all(t["child"]["receipt"]["result"] for t in rows)


def families():
    from dictionary_cases import STAGES, VERSION, panel_id

    pinned = cases("dictionary-panels-v1")
    assert pinned["schema"] == VERSION and pinned["load_by_generation"] == STAGES
    for name, seed, rep, gen, load, draws, digest in pinned["dummy_vectors"]:
        if name == "train":
            panel = training(seed, rep, gen, load)
        elif name == "probe":
            panel = diagnostic(seed, rep)
        else:
            panel = transfer_case(seed, rep, LOADS.index(load), gen, 2)
        assert panel_id(panel) == digest and panel["stream"]["draws"] == draws
        if rep == 1975:
            assert panel["stream"]["rejected"] == [pinned["duplicate_rejection"]]
    for load in (1, 2, 4):
        training_panel = training(606, 101, 1, load)["cases"]
        rows, _ = compare(list(positive.values()), training_panel)
        for row in rows:
            for t, c in zip(row["trials"], training_panel):
                if c["wallet"] == 5120:
                    assert t["present"] == t["absent"] == 2
    for i, load in enumerate(LOADS):
        panel = [transfer_case(606, 101, i, j, 2) for j in range(8)]
        rows, _ = compare(list(positive.values()), panel)
        for row in rows:
            assert all(
                t["status"] == "COMPLETE" and t["present"] == t["absent"] == 4
                for t in row["trials"]
            )


with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as other:
    fixtures()
    ledger()
    edits()
    families()
print(
    "PASS",
    backend,
    "dictionary ledger, witnesses, binding controls, parent draws and edit policies",
)
