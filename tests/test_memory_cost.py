"""Only engineering inputs. Archived Checkpoint 11 FF baselines, full receipt parity and restores."""

from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from dictionary_engine import Engine, ROOT, program
from memory_cost import (
    ENGINEERING,
    check_block,
    continuity,
    ledger_rows,
    reconcile,
    worlds,
    challenge_cases,
    controls,
)
from memory_run import assess, execute, intervention, limits, manifest, verify
from memory_stats import analyze
from checkpoint5_summary import read
from opportunity import ENGINEERING as OLD, founders, rows
from opportunity_run import score
from dictionary_cases import WALLETS, PRICES, trace

exe, backend = sys.argv[1:]
preset = ROOT / "configs/empty-desktop.json"
bank = founders()
inputs = list(worlds(bank, ENGINEERING, 0))

# Selection block zero of the verified 5702dc3 desktop smoke, reader 14, P only.
baseline = [
    "3e1c09c306caa9dee18372d1d762bfbf6de6d130f25b446e97d362079f84503a",
    "0001c5296853ca62934a26d58ddefbaabf6e9f8fb6c26e2b29a14b50c505b083",
    "078fc7173bf0dad0ff19cdfa4470936a40840b21ba0df86cf4ca9032bec401d6",
    "eb4ca60cc14012ac334c28e4cef1369fc92e8b34a3380c91d316fdc37c7276bf",
    "7b18fce781aba75ba47074fcf59bfc2aab86e978a556b27371dae239c2778fc4",
    "808bdbc7d0c237da59fced9667c68ade940c80c0b5500a5caf0c96becb94811c",
]


def run(e, batch, begin=0, end=16, slice=64, seed=ENGINEERING, width=3):
    return [
        item
        for i in range(0, len(batch), width)
        for item in e.request(
            "contest",
            worlds=batch[i : i + width],
            seed=seed,
            begin=begin,
            end=end,
            pricing=True,
            slice=slice,
        )["worlds"]
    ]


def directed(e):
    # First read buys word zero. Fault after that purchase must charge the opening
    # wallet for ranking in BOTH modes. Actual work and debit stay observable.
    p = program(["IN", 1, 1], ["LD", 2, 0], ["LD", 2, 1])
    panel = [
        trace([[1, a, 9], [1, 1, 7], [0, a, 0], [0, 2, 0], [0, a, 0], [0, 3, 0]], price, wallet)
        for price, wallet, a in product(PRICES, WALLETS, (0, 16))
    ]
    mixed = [
        dict(w, panels=[panel], start=p, marked=program(["OUT", 1], ["IN", 0, 1]))
        for w in inputs[:2]
    ]
    ff, wf = run(e, mixed, end=1)
    costs = ledger_rows(bytes.fromhex(ff["ledger"]), 0)[0][:12]
    assert costs == ledger_rows(bytes.fromhex(wf["ledger"]), 0)[0][:12]
    assert costs[7] >> 28 == 6 and costs[7] & 2047 == 3 and (costs[7] >> 11) & 8191 == 67
    w, b, p, a, n, f, m = reconcile(costs)
    assert (p, a, n) == (0, 0, 6) and f > m and m == sum(WALLETS) * 2 + 6 * 18
    for result, expense in ((ff, f), (wf, m)):
        r = rows(bytes.fromhex(result["history"]), 0)
        assert r[0][5] == expense and r[0][8:10] == (w, b)
    # Equal service with zero weaker class defers both cost and size.
    for p in (program(["OUT", 1]), program(["OUT", 1], ["OUT", 1])):
        w = dict(inputs[0], start=program(["OUT", 0]), marked=p)
        out = run(e, [w], end=1)[0]
        r = rows(bytes.fromhex(out["history"]), 0)
        assert r[0][2:5] == r[63][2:5] == (0, 24, 12)
        assert r[0][10] == min(range(64), key=lambda i: r[i][7])
        for slot in r[1:]:
            assert slot[10] == min(slot[11:13], key=lambda i: r[i][7])


def mark_test():
    # Track through a library deletion, a main edit and a byte restoration.
    def edge(parent, body):
        r = [0] * 28
        r[10], r[15] = parent, body
        return r

    live = continuity({63}, [edge(63, 0)])
    assert live == {0}
    live = continuity(live, [edge(0, 2**32 - 1)])
    assert not continuity(live, [edge(0, 2**32 - 1)])


mark_test()
with Engine(exe, preset, "reference") as e:
    reference = run(e, inputs)
    check_block(ENGINEERING, 0, bank, reference)
with Engine(exe, preset, backend) as e:
    old = list(worlds(bank, OLD, 0))[::4]
    assert [x["digest"] for x in run(e, old, seed=OLD)] == baseline
    directed(e)
    actual = run(e, inputs, slice=7)
    assert actual == reference
    data = check_block(ENGINEERING, 0, bank, actual)
    ff, wf = [data["consumer_only/late/" + key] for key in ("FF", "WF")]
    assert ff["opening"]["elite"] == 63 and wf["opening"]["elite"] != 63
    assert any(
        v["main"] > n for d in data.values() for v, n in zip(d["per_generation"], d["curve"])
    )
    cases = challenge_cases(ENGINEERING)
    c = controls(bank)
    response = score(e, list(c.values()), cases, 3)
    outcomes = [assess(cases, t) for t in response]
    assert all(t["confirmed"] for t in outcomes[:4])
    assert outcomes[4]["original"] == 84 and outcomes[4]["confirmation"] == 48
    assert intervention(c["first"])[0] == c["payload"]
    prefix = run(e, inputs[16:20], end=1, width=2)
with Engine(exe, preset, backend) as e:
    later = run(
        e, [dict(w, **r) for w, r in zip(inputs[16:20], prefix)], begin=1, end=8, width=1, slice=3
    )
with Engine(exe, preset, backend) as e:
    restored = run(
        e, [dict(w, **r) for w, r in zip(inputs[16:20], later)], begin=8, width=3, slice=11
    )
    assert restored == reference[16:20]
for corrupt in (dict(schedule="WF"), dict(ledger="f" * len(prefix[0]["ledger"]))):
    try:
        with Engine(exe, preset, backend) as e:
            run(e, [{**inputs[16], **prefix[0], **corrupt}], begin=1)
    except ValueError as err:
        assert "backend stopped" in str(err)
    else:
        raise AssertionError("accepted corrupt prefix")
assert limits(512)["selection_traces"] == 150994944

# A third engineering key exercises the variable ragged batches used outside
# calibration. Close and reopen the archive before tampering with its seal.
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    spec = manifest(120005, 1)
    execute(root, exe, preset, spec, 3, backend=backend)
    blocks, stats = verify(root, spec)
    assert stats["additional_traces"] < spec["bounds"]["additional_traces"]
    result = analyze(blocks)["effects"]
    for a, b in (
        ("opening_full_later", "later_work_open"),
        ("later_full_open", "opening_work_later"),
    ):
        assert result[a]["mean"] + result[b]["mean"] == result["FF-WW"]["mean"]
    assert read(root / "seal.json")
    (root / "seal.json").write_text("[]")
    try:
        verify(root, spec)
    except ValueError as err:
        assert "seal" in str(err)
    else:
        raise AssertionError("accepted missing seal")
