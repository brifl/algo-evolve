"""Read back synthetic Checkpoint 26 evidence without touching the measured campaign."""

from contextlib import closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from unittest.mock import patch

import test_zero_write as legacy
from checkpoint5_summary import canonical, read, save
from dictionary_engine import Engine, ROOT
from discovery_store import Archive
import spacing_review as review
from test_discovery import noop, rejects
import zero_lineage as zl
import zero_spacing as z


def descent():
    # One final passer descends from the nominee via slot 4 with edited bytes.
    # The other is a byte-identical copy on a different genealogy.
    edges = bytearray(range(64)) * 128
    edges[80 * 64 + 4] = 7 | 64
    edges[115 * 64 + 3] = 4
    banks = [[b"other"] * 64 for _ in range(3)]
    banks[1][7] = banks[2][5] = b"nominee"
    flags = [[(0, 0)] * 64 for _ in banks]
    flags[1][7] = flags[2][3] = flags[2][5] = (7, 7)
    result = review.endpoints(banks, flags, edges, dict(age=1, slot=7))
    assert result == dict(sampled_banks=[64, 128], final_pass=2, final_identical=1, final_descended=1)
    flags[2][3] = flags[2][5] = (7, 3)
    lost = review.endpoints(banks, flags, edges, dict(age=1, slot=7))
    assert lost["sampled_banks"] == [64] and lost["final_pass"] == 0


def main(exe):
    descent()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        science, _, pools = z.resolve(True, 1, 64, noop)
        config = read(ROOT / "configs/empty-laptop.json")
        config["physical"]["batch_cap"] = 2
        preset = root / "test.json"
        save(preset, config)
        with Engine(exe, preset, "reference") as cpu:
            legacy.positive(root, cpu, cpu, science, pools)
        path = root / "positive.sqlite"
        store = Archive(path)
        pins = dict(science=science)
        with closing(store.db):
            study = json.loads(canonical(zl.reduction(store, science, pools, noop, noop)))
            store.bind("freeze", pins)
            store.bind("pools", pools)
            store.db.execute("PRAGMA journal_mode=DELETE")
        store = Archive(path, readonly=True)
        with closing(store.db):
            result = review.collect(store, study, pins)
            assert result["outcomes"]["Spaced"]["terminal_pass"] == [1]
            assert result["outcomes"]["Clustered"]["final_ABC"] == 0
            result.update(
                study_sha256="fixture", profile={"pack_s": 1.0},
                phases={
                    "search": dict(wall_s=5, cpu_s=12),
                    "screen": dict(device={"compute_and_breed_ns": 1000000000}),
                    "confirmation": dict(device={}),
                },
                resources=dict(monitor=dict(cgroup_peak_bytes=1500, tree_peak_bytes=500)),
            )
            text = review.brief(json.loads(canonical(result)))
            assert "Island 1" in text and "Final ABC slots 64/64" in text and "search 2.40" in text
            assert "recorded compute 1.00 s" in text
            assert "IN 3 1" in text and "Ancestor at 0" in text
            out = root / "saved"
            with (
                patch.object(review, "reduce", return_value=(result, "synthetic")),
                patch.object(sys, "argv", ["spacing_review.py", "--out", str(out)]),
                redirect_stdout(StringIO()) as stdout,
            ):
                review.main()
            assert stdout.getvalue() == (out / "review.md").read_text()
            assert canonical(read(out / "review.json")) == canonical(result)
            study["catalog"][1]["leads"][zl.FULL]["boundary_misses"] = [7]
            rejects(lambda: review.collect(store, study, pins))
        print("Spacing review passed on the reference fixture")


if __name__ == "__main__":
    main(sys.argv[1])
