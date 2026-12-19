"""Checkpoint 28 — Controlled Research. A constructed path tests the reader only."""

from contextlib import closing, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from struct import unpack
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import sha
from dictionary_engine import Engine, ROOT
from discovery_store import Archive, bank_bytes
from opportunity import ROW, TURN, fingerprint
from replacement_plan import encoded, material
import reread_edits as edits
import spacing_ancestry as a
from test_discovery import noop, rejects


def synthetic():
    # Deliberately chosen edits between the two listings. No claim about actual ancestry.
    first, last = (a.ANCHOR[k] for k in ("prior", "nominee"))
    current = deepcopy(first)
    slots = bytes([0, 2, 5, 3, 4] + [1] * 60)
    raw = bytearray()
    for j in range(64):
        r = [0] * 28
        r[10], r[15] = slots[j], 0xFFFFFFFF
        if j == 0:
            r[14], r[16] = 5, 1
            current = edits.splice(current, "main", 1, 1, [["LD", 7, 0], ["ST", 0, 4]])
        elif j == 1:
            r[14], r[15] = 6, 0
            del current["definitions"]["0"]
        elif j < 5:
            pos = (1, 3, 5)[j-2]
            row = last["main"][pos]
            r[14], r[16] = 2, pos
            r[17], r[18] = unpack("<II", encoded(tuple(row)))
            current = edits.splice(current, "main", pos, 0, [row])
        else:
            r[13], r[14], r[19] = 32, 0, 1
        r[1] = fingerprint(current)
        raw.extend(ROW.pack(*r))
    assert current == last
    return dict(choice=dict(slots=slots.hex(), edits=5), founder=first, program=last,
                records=raw.hex(), evidence=dict(records_sha256=sha(raw), edges=64))


def archive(path, package):
    island = a.ISLAND
    start = package["founder"]
    prefix = [0] * 28
    prefix[1], prefix[13:16], prefix[19] = fingerprint(start), [32, 7, 0xFFFFFFFF], 2
    records = ROW.pack(*prefix) * a.START + bytes.fromhex(package["records"])
    slots = bytes(a.START) + bytes.fromhex(package["choice"]["slots"])
    store = Archive(path)
    with closing(store.db), store.db:
        for g in range(0, 4097, 64):
            p = start if g < a.END else package["program"]
            blob = zlib.compress(bank_bytes([p] * 64))
            store.db.execute("INSERT INTO banks VALUES(?,?,?)", (island, g, blob))
        for g in range(0, a.END, 16):
            log, edges = bytearray(16 * TURN), bytearray(16 * 64)
            for j in range(16):
                birth = g + j
                dest = slots[birth+1]
                pos = TURN * j + ROW.size * dest
                row = records[birth * ROW.size:(birth+1) * ROW.size]
                log[pos:pos+ROW.size] = row
                edges[64*j + dest] = slots[birth] + (0 if ROW.unpack(row)[13] & 32 else 64)
            store.db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)",
                             (island, g, "", "", zlib.compress(log), edges, b"{}", ""))
        banks = store.observations(island, 4096)
        path_info = a.dl.nomination_path(banks, store.edges(island), a.END // 64, slots[-1])
        assert bytes.fromhex(path_info["slots"]) == slots
        choice = dict(**path_info, age=a.END // 64, slot=slots[-1],
                      bits=[[3, 3]] * (a.END // 64) + [[7, 7]])
        proof = dict(records_sha256=sha(records), edges=a.END,
                     samples=list(map(sha, a.dl.materials(banks, choice))))
        store.put("choice", {a.zl.FULL: choice}, island)
        store.put("replay", {a.zl.FULL: proof}, island)
    lead = dict(sha256=path_info["sha256"], verified=True, evidence_sha256=a.z.cm.key(proof))
    entry = dict(island=island, arm="Spaced", leads={a.zl.FULL: lead})
    report = dict(study=dict(catalog=[None] * island + [entry]),
                  freeze=dict(pins=dict(science=dict(rounds=4096))))
    store = Archive(path, readonly=True)
    with closing(store.db):
        extracted = a.extract(store, report)
        assert all(extracted[k] == v for k, v in package.items())
        lead["evidence_sha256"] = "wrong"
        rejects(lambda: a.extract(store, report))
    return extracted


def publication(data, root):
    # Stub the Docker boundary only. Run launch and the ordinary read path.
    out = root / "published"
    def run(args, check):
        assert check and "--network" in args and "none" in args
        assert f"{root}:/archive:ro" in args and f"{ROOT}:/work:ro" in args
        dest = Path(next(s[:-8] for s in args if s.endswith(":/output")))
        a.save(dest / "analysis.json", dict(
            **a.TAG, revision=args[-1], image_id="test", study=a.STUDY, store_sha256=a.sr.ARCHIVE,
            terminal="synthetic terminal", **data,
        ))

    report = dict(freeze=dict(pins=dict(image_id="test")))
    with (patch.object(a.reread, "git", return_value=b""), patch.object(a, "capture", return_value="test"),
          patch.object(a, "source", return_value=report), patch.object(a.subprocess, "run", run),
          redirect_stdout(StringIO()) as printed):
        a.launch(root, out)
        a.display(out)
    assert "2881 inline" in printed.getvalue() and "restore edit 2885" in printed.getvalue()
    (out / "analysis.json").write_bytes(b"changed")
    rejects(lambda: a.display(out))


def main(exe):
    package = synthetic()
    _, _, pools = a.z.resolve(True, 1, 64, noop)
    with TemporaryDirectory() as tmp, Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        package = archive(Path(tmp) / "history.sqlite", package)
        screen = pools["screen"]
        keys = [material(package[k]) for k in ("founder", "program")]
        saved = dict(zip(keys, a.ev.classify(vm, keys, screen, 1, version=2), strict=True))
        result = a.analyze(vm, package, screen, saved)
        publication(result, Path(tmp))
        start, end = result["rows"][0], result["rows"][-1]
        assert (start["alternating"], start["repeated"], end["sensitive"]) == (0, 240, 240)
        gains, losses = a.transitions([start, end, start, end])
        assert gains == dict.fromkeys(("sensitive", "cross", "joint"), [2881, 2883])
        assert losses == dict.fromkeys(("sensitive", "cross", "joint"), [2882])
        assert result["inherited"] == dict(inline=2881, final_rows=[2, 4])
        assert result["events"][0]["changed_trials"]["outputs"] == 0
        assert not any(result["events"][0]["changed_trials"].values())
        assert result["distinct"] == 6
        assert result["gains"]["cross"] == [2885]
        assert [t["birth"] for t in result["tests"]] == [2883, 2885]
        assert result["tests"][0]["endpoint"]["reverted"]["sensitive"] == 0
        assert result["tests"][-1]["mapping"]["status"] == "mapped"
        assert result["tests"][-1]["endpoint"]["reverted"]["cross"] < a.CASES
        assert result["tests"][-1]["endpoint"]["restored"]["cross"] == a.CASES
        bad = deepcopy(package)
        bad["choice"]["slots"] = bytes(65).hex()
        rejects(lambda: edits.reconstruct(vm, bad))
        bad = deepcopy(package)
        bad["evidence"]["records_sha256"] = "bad"
        rejects(lambda: edits.reconstruct(vm, bad))
        programs, actions = edits.reconstruct(vm, package)
        # Row resemblance after a replacement must never restore identity.
        actions[1] = dict(kind="replace", body="main", pos=1, field=None)
        assert a.inheritance(programs, actions)["interrupted"] == 2881
    print(a.TITLE, "synthetic reference PASS")


if __name__ == "__main__":
    main(sys.argv[1])
