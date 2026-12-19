"""Checkpoint 26 — Algorithm Discovery. Small engineering checks only."""

from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import test_zero_write as legacy
from checkpoint5_summary import canonical, read, save
from dictionary_engine import Engine, ROOT
import discovery
from discovery_store import task_for, window
from test_discovery import noop, rejects
import zero_eval as ze
import zero_spacing as z
import zero_write as zw

SEED = z.SEEDS["engineering"]


def scheduling():
    assert not set(zw.SEEDS.values()) & set(z.SEEDS.values())
    assert z.DESIGN["checks"]["nonelite_proposals"] == 264241152
    assert discovery.allow_extension(z) and not discovery.allow_extension(zw)
    assert discovery.destination("campaign", "desktop", z).name == "cp26-d-v1-campaign"
    assert discovery.destination("engineering", "desktop", zw).name == "cp23-d-v1-engineering"
    assert task_for(2, z.KEY) is z and task_for(2, zw.KEY) is zw
    rejects(lambda: task_for(2, "bad"))
    rejects(lambda: z.panel(SEED, 512, 0, 0))
    rejects(lambda: z.panel(zw.SEEDS["engineering"], 0, 0, 0))
    rejects(lambda: z.resolve(False, 1, 64, noop))
    starts = Counter(tuple(z.coordinate(i, a, 0)[1] for a in range(2)) for i in range(512))
    assert len(starts) == 4 and set(starts.values()) == {128}
    for pair in (0, 1, 2, 511):
        for base in (0, 128, 3968):
            indices = range(base, base + 128)
            for a in range(2):
                seq = [z.coordinate(pair, a, g) for g in indices]
                assert sorted(seq) == [(g, int(g >= base + 64)) for g in indices]
                assert sum(x[1] != y[1] for x, y in zip(seq, seq[1:])) == (127 if a else 1)
        blocks = [[z.panel(SEED, pair, a, g) for g in range(128)] for a in range(2)]
        assert sorted(map(zw.cm.key, blocks[0])) == sorted(map(zw.cm.key, blocks[1]))
        counts = Counter()
        for p in blocks[0]:
            for t in p:
                answers, labels = zw.oracle(t["ports"])
                assert answers == t["answers"]
                counts.update(labels)
        assert [counts[i] for i in range(3)] == z.ORDER["read_counts_per_block"]
        seals = z.segment((SEED, pair, 0, 128))[2]
        for a in range(2):
            assert seals[a] == b"".join(
                zw.cm.panel_hash(blocks[a][g:g+16]) for g in range(0, 128, 16)
            )


def retention():
    flags = [[(0, 0)] * 64 for _ in range(6)]
    for j, s in ((1, 5), (2, 24), (3, 25), (5, 1)):
        flags[j][s] = (7, 3)
    edges = bytearray(range(64)) * 320
    edges[80 * 64 + 24] = 5 | 64
    rows = z.transitions(0, 1, flags, edges)
    assert rows["mixed"] == Counter(
        intervals=5, first=1, at_risk=3, lost=1, descendant=1, replacement=1, **{"return": 1}
    )
    rows = z.transitions(0, 0, flags, edges)
    assert rows["ordinary"]["replacement"] == rows["zero"]["descendant"] == 1
    assert rows["ordinary"]["return"] == rows["zero"]["lost"] == 1


def endpoints(cpu, vm, pools):
    traces = pools["diagnostic"]["boundary"]
    assert len(traces) == 128
    for left, right in zip(traces[::2], traces[1::2]):
        assert left == zw.modify(right, 4, 1)
        assert left["answers"][-2:] == [0, 17]
        assert right["answers"][-2:] == [right["ports"][0][2], 17]
    direct = ze.control_programs()["direct_index"]
    for machine in (cpu, vm):
        assert all(ze.correct(r, t) for r, t in zip(ze.detailed(machine, direct, traces), traces, strict=True))
    for i in (256, 511):
        founders = cpu.founders(SEED, i, 64)
        worlds = [dict(id=i, arm=a, programs=founders,
                       panels=[z.panel(SEED, i, a, g) for g in range(4080, 4096)])
                  for a in range(2)]
        args = SEED, 4080, worlds
        expected = window(cpu, *args, version=2, spacing=True)["worlds"]
        assert expected == window(vm, *args, version=2, spacing=True)["worlds"]
    # Pair 511 starts with zero in both arms. A legal ordinary panel at this age must fail.
    wrong = dict(id=511, arm=0, programs=founders, panels=[z.panel(SEED, 511, 0, 64)])
    request = dict(
        action="window", seed=SEED, base=0, rounds=1, slice=64, worlds=[wrong],
        channel_version=2, spacing=True,
    )
    result = subprocess.run(cpu.args, input=canonical(request) + b"\n", capture_output=True)
    assert result.returncode and b"spacing exposure" in result.stderr


def main(exe, backend):
    scheduling()
    retention()
    pins, seals, pools = z.resolve(True, 1, 64, noop)
    assert (pins, seals, pools) == z.resolve(True, 1, 64, noop, workers=2)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        preset = root / "preset.json"
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        save(preset, cfg)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            assert ze.directed(cpu) == ze.directed(vm)
            endpoints(cpu, vm, pools)
            legacy.positive(root, cpu, vm, pins, pools)
            print(z.TITLE, backend, legacy.restart(root, cpu, vm, pins, seals, pools))


if __name__ == "__main__":
    main(*sys.argv[1:])
