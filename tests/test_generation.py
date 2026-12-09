"""Exercise population publication and replay through the operator entry points."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

exe, fixtures = map(Path, sys.argv[1:3])
backend = sys.argv[3]

def load(path):
    return json.loads(path.read_text())

def invoke(*args):
    return json.loads(subprocess.run([exe, *args], check=True, capture_output=True, text=True).stdout)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    cfg = root / "config.json"
    vectors = load(fixtures / "platform-v1.json")
    def run(manifest, name, device):
        cfg.write_text(json.dumps(manifest))
        dest = root / name
        result = invoke("run", "--config", cfg, "--backend", device, "--out", dest)
        l = manifest["logical"]
        n = l["population"]
        ids = l["replicate_ids"]
        generations = l["evaluated_generations"]
        assert result["births"] == len(ids) * n * (generations - 1)
        assert result["episodes"] == len(ids) * n * generations * 8
        records = {}
        for rep in ids:
            previous = []
            for gen in range(generations):
                saved = load(dest / f"replicate-{rep}" / f"generation-{gen}.json")
                rows = saved["slots"]
                assert [row["id"] for row in rows] == [[rep, gen, s] for s in range(n)]
                for row in rows:
                    if gen:
                        parent = previous[row["parent_id"][2]]
                        assert row["parent_id"] == parent["id"]
                        assert row["parent_sha256"] == parent["sha256"]
                        if row["result"] != "APPLIED":
                            assert row["sha256"] == parent["sha256"]
                records[rep, gen] = saved
                previous = rows
        if generations > 1:
            replay = invoke("replay", "--candidate", dest / "child.json")
            rep, gen, s = replay["id"]
            assert replay["score"] == records[rep, gen]["slots"][s]["score"]
        return records, result

    manifest = load(fixtures / "recall-run-v1.json")
    l, p = manifest["logical"], manifest["physical"]
    l["founders"]["catalog"] = str(fixtures / "platform-v1.json")
    golden, _ = run(manifest, "golden", backend)
    for row, expected in zip(golden[0, 1]["slots"], vectors["generation"]["seed1_children"]):
        assert row["sha256"] == expected["sha256"] and row["op"] == expected["op"]
        assert row["parent_id"] == [0, 0, expected["parent"]]
        assert all(row["score"][key] == expected[key] for key in ("work","correct","completed","bytes"))
    assert golden[0, 1]["slots"][0]["id"] != golden[0, 1]["slots"][2]["id"]
    l["evaluated_generations"] = 1
    run(manifest, "founders-only", backend)

    l.update(replicate_ids=[40,7,52,3], evaluated_generations=4, population=8)
    for profile in ("vm32-v1","ring-lut-v1"):
        l.update(profile=profile, founders={"generator":"lab-v1"})
        if profile == "ring-lut-v1":
            del l["private_words"]
            l["max_ring_length"] = 11  # capacity exceeds the five physical recall sites
        p.update(batch_cap=1, slice_work=64)
        scalar, reference = run(manifest, profile + "-ref", "reference")
        for cap, slice_work in [(1,64),(3,5)]:
            p.update(batch_cap=cap, slice_work=slice_work)
            actual, result = run(manifest, profile + str(cap), backend)
            assert result["logical_sha256"] == reference["logical_sha256"]
            assert actual == scalar
            if backend == "cuda":
                assert [x["batch"] for x in result["device_plans"]] == ([1]*4 if cap==1 else [3,1])
    # Supplied sites override a normal domain-1 draw; neutral slot zero also draws a parent.
    l.update(selection="neutral",founders={"generator":"lab-v1","pattern":[{"site":1,"table":255,"initial":1}]})
    neutral, _ = run(manifest, "neutral-ring", backend)
    for rep in l["replicate_ids"]:
        for row in neutral[rep,0]["slots"]:
            assert row["founder_material"]["tables"][1] == 255
            assert row["founder_material"]["initial"][1] == 1
    assert any(neutral[rep,1]["slots"][0]["parent_id"][2] != neutral[rep,0]["best_slot"]
               for rep in l["replicate_ids"])
    if backend == "cuda":
        p["vram_ceiling_bytes"] = 1
        cfg.write_text(json.dumps(manifest))
        dest = root / "refused"
        refused = subprocess.run([exe,"run","--backend","cuda","--config",cfg,"--out",dest],
                                 capture_output=True,text=True)
        assert refused.returncode and "one_world_minimum_bytes=" in refused.stderr
        assert not dest.exists()
