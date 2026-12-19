"""Checkpoint 25 — Controlled Research. Engineering keys and constructed controls only."""

from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read, sha
from dictionary_engine import Engine
from opportunity import ROW
from replacement_plan import material
import zero_write as zw
import zero_loss as z
import zero_loss_results as results
from test_discovery import rejects


def controls(cpu):
    fixture = z.controls()
    plan = fixture["panels"]
    assert plan["seed"] == zw.SEEDS["engineering"] and plan["policy"] == "P" and not plan["breed"]
    cases = fixture["cases"]
    programs = {k: v["program"] for k, v in cases.items()}
    examples = {c["id"]: c for c in read(zw.VECTORS)["panel"]}
    twins = [examples[k] for k in fixture["read_examples"]["ids"]]
    for name, p in programs.items():
        # The archive decoder caches tuple instructions. The edit path needs
        # exact JSON comparisons and must be able to rebase jumps in place.
        assert z.assembly(material(p)) == p
        assert (
            sha(material(p)) == cases[name]["sha256"] and len(material(p)) == cases[name]["bytes"]
        )
    actions = []
    for e in fixture["edits"]:
        action = {k: e[k] for k in ("kind", "body", "pos", "field")}
        actions.append(action)
        a, b = (z.assembly(material(programs[e[k]])) for k in ("parent", "child"))
        v = z.variants(a, b, action)
        assert a == v["reverted_child"] and b == v["restored_child"] == v["sham_child"]
    rejects(lambda: z.variants(programs["base_1984"], programs["remove_reload"], actions[0]))
    rows_by_arm = {k: [] for k in z.ARMS}
    for g in plan["generations"]:
        for arm, panel in zip(plan["arms"], zw.panels(plan["seed"], plan["pair"], g), strict=True):
            first = None
            for size in plan["slice_sizes"]:
                rows = results.batch(cpu, list(programs.values()), panel, size)
                assert first is None or rows == first
                first = rows
                measured = {
                    k: results.panel_result(row, panel) for k, row in zip(cases, rows, strict=True)
                }
                for name, v in measured.items():
                    assert v["complete"] and v["bill"] == cases[name][arm.lower() + "_credits"]
                if arm == "Nonzero":
                    for e in fixture["edits"]:
                        before, after = (measured[e[k]] for k in ("parent", "child"))
                        assert before["outputs"] == after["outputs"]
                        assert before["bill"] - after["bill"] == e["nonzero_credits_saved"]
            rows_by_arm[arm].append(measured)
    for size in plan["slice_sizes"]:
        for case, row in zip(
            cases.values(), results.batch(cpu, list(programs.values()), twins, size), strict=True
        ):
            assert all(t["status"] == "COMPLETE" for t in row["trials"])
            assert [t["outputs"][-2:] for t in row["trials"]] == case["B_last_two"]
    return programs, actions, rows_by_arm


def checks(programs, actions, rows):
    gpu = {"B": dict(calls=None, digest="trial", passes=1)}
    scalar = {"B": dict(calls=0, digest="trial", passes=1)}
    z.compare_rows(gpu, scalar)
    rejects(lambda: z.compare_rows(gpu, {"B": dict(scalar["B"], digest="changed")}))
    transient = [[3, 3], [3, 0], [3, 3], [0, 0]]
    assert z.select(transient) == z.FIRST + 3
    assert z.transitions(transient, 1)["exits"] == [z.FIRST + 1, z.FIRST + 3]
    assert not z.transitions([[3, 3]] * 65, 1)["exits"]
    rejects(lambda: z.select([[3, 3]] * 65))
    # Corrupt parent and path digest must fail before replay.
    record = [0] * 28
    record[10] = 4
    record[13] = 32
    raw = ROW.pack(*record)
    z.check_records(raw, [4, 0], bytes([4]))
    rejects(lambda: z.check_records(raw, [3, 0], bytes([3])))
    rejects(
        lambda: z.edits.reconstruct(
            None,
            dict(
                choice=dict(slots="0400"),
                records=raw.hex(),
                evidence=dict(records_sha256="bad", edges=1),
            ),
        )
    )
    left = rows["Nonzero"][0]["base_1984"]
    right = deepcopy(left)
    # Change an already wrong C answer, leaving both validity and hits unchanged.
    panel = zw.panel(230001, 0, 0, 0)
    i, j = next(
        (i, j)
        for i, t in enumerate(panel)
        if t["ports"][0][0] == 1
        for j, want in enumerate(v for v in t["answers"] if v is not None)
        if left["outputs"][i][j] != want
    )
    right["outputs"][i][j] = 65536
    assert results.contrast([left], [right])["changed_panels"] == 1
    assert (
        results.interpretation(
            dict(selective=True, ordinary=True), results.contrast([left], [right])
        )
        == "ordinary_service_changed"
    )
    mixed = results.contrast([left, dict(left, bill=755)], [dict(left, bill=757), left])
    assert results.interpretation(dict(selective=True, ordinary=True), mixed) == "mixed"
    assert results.interpretation(dict(selective=False), mixed) == "selective_loss_unconfirmed"
    # Reconcile a delayed saving across 64 births without an evaluator.
    names = ["base_1984", "test_payload", "store_from_test"] + ["remove_reload"] * 62
    keys = [material(programs[k]).hex() for k in names]
    bank = {
        arm: {
            key: [r[name] for r in rotations for _ in range(10)] + [rotations[0][name]] * 4
            for name, key in zip(names[:4], keys[:4], strict=True)
        }
        for arm, rotations in rows.items()
    }
    record[10] = 0
    path = dict(
        materials=keys,
        slots=[0] * 65,
        records=(ROW.pack(*record) * 64).hex(),
        edits=[None, *actions[:3]] + [None] * 61,
        bits=[[3, 3]] + [[3, 0]] * 64,
    )
    ledger = results.ledger(path, bank, z.FIRST + 1, 241)
    assert ledger["split"]["at"]["Nonzero"] == 0 and ledger["split"]["after"]["Nonzero"] == 2048
    assert ledger["bytes"] == 8 and ledger["ledger"][2]["Nonzero"]["cheaper"] == 64


def diagnoses(cpu, programs, actions):
    pools, _ = zw.assessment(True)
    tests = {k: pools["confirmation"][k] for k in z.TEST["confirmation"]}
    tests.update(operation=pools["diagnostic"]["twins"]["B"], boundary=z.boundary())
    cases = zw.panels(230001, 0, 0)
    inputs = dict(tests=tests, panels={a: [p] * 64 for a, p in zip(z.ARMS, cases, strict=True)})
    for a, b, e, decision in (
        ("base_1984", "test_payload", actions[0], "no_immediate_saving"),
        ("immediate_parent", "immediate_loss", actions[-1], "immediate_saving"),
    ):
        variants = z.variants(programs[a], programs[b], e)
        keys = [material(programs[k]).hex() for k in (a, b)]
        obs = results.observe(cpu, [dict(materials=keys)], inputs, dict(programs=variants))
        summary = results.confirm(tests, obs["checks"], variants)
        assert summary["selective"] and summary["operation_supported"]
        assert summary["child"]["boundary"]["stale"] == 64
        bank = results.panel_bank(obs, inputs)["Nonzero"]
        assert results.interpretation(summary, results.contrast(*bank.values())) == decision
        obs["checks"]["B"]["restored_child"][0]["bill"] += 1
        rejects(lambda: results.confirm(tests, obs["checks"], variants))


if __name__ == "__main__":
    with Engine(sys.argv[1], z.reread.PRESET, "reference") as cpu:
        programs, actions, rows = controls(cpu)
        diagnoses(cpu, programs, actions)
    checks(programs, actions, rows)
    print(z.TITLE, "engineering controls passed")
