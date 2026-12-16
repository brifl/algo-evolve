"""Read-only reference replay of Checkpoint 14. No contests or new candidates."""

from collections import Counter
from pathlib import Path
import sys

from access_archive import profile
from checkpoint5_summary import canonical, check, read, sha
from dictionary_engine import Engine, ROOT
from memory_cost import controls
from opportunity import fingerprint, founders
from opportunity_run import archive, load_block, score
from replacement_plan import material
from tournament_run import read_selection


def replay(exe, root):
    spec = read(root / "manifest.json")
    seal = read(root / "seal.json")
    cases = read(root / "challenge.json")["cases"]
    check(
        spec["seed"] == 140011
        and len(seal) == 2560
        and sha(canonical(cases)) == spec["challenge_sha256"],
        "measured panel",
    )
    totals = Counter()
    checked = {}
    bank = founders()
    marked = bank["14/consumer_only"]
    counts = archive(root / "counts.gz")

    with Engine(exe, ROOT / "configs/empty-desktop.json", "reference") as engine:

        def compare(programs, logs):
            if programs:
                check(score(engine, programs, cases, 3, 7) == logs, "CPU fresh trials")
            else:
                check(not logs, "empty challenge")
            totals["fresh"] += len(programs) * len(cases)

        compare(list(controls(bank).values()), archive(root / "controls.gz"))
        for i in range(256):
            ids = range(10 * i, 10 * i + 10)
            pairs, panels, choices, requests, _ = read_selection(root, spec, i, ids, seal, bank)
            logs = load_block(root, "challenge", i)
            passed, altered = [], []
            for b, pair in zip(ids, pairs, strict=True):
                for key, record in zip(
                    ("consumer_only/late/T2", "consumer_only/late/T4"), pair, strict=True
                ):
                    # Apply only the recorded edits. No parent draws, policy or selection.
                    result = engine.request(
                        "replay_edits", record=record, start=bank["14/start"], marked=marked
                    )
                    totals["verified_materials"] += result["verified_materials"]
                    totals["edges"] += 15 * 64
                    totals["eligible"] += len(result["parents"])
                    programs = {material(x[-1]) for x in result["parents"]}
                    profiles = record["profiles"]
                    check(len(programs) == len(profiles), "eligible material count")
                    for tag, info in profiles.items():
                        p = info["program"]
                        raw = material(p)
                        check(raw in programs and str(fingerprint(p)) == tag, "eligible program")
                        if raw not in checked:
                            checked[raw] = profile(engine, p, compare=len(checked) % 97 == 0)[:3]
                        sites = info["sites"]
                        check(
                            checked[raw]
                            == (sum(bool(x) for x in sites), sites[1], 10 + bool(p["definitions"])),
                            "profile",
                        )
                    for kind in ("final", "first"):
                        if kind not in record:
                            continue
                        row = counts[b][key]["choices"][kind]
                        if not row["outcome"]["gate"]:
                            continue
                        passed.append(record[kind]["program"])
                        # Replay exactly the archived intervention, never probe other sites.
                        altered.append(dict(passed[-1], main=list(passed[-1]["main"])))
                        site, before, after = row["intervention"]["edit"]
                        check(altered[-1]["main"][site] == before, "original input")
                        altered[-1]["main"][site] = after
                        check(
                            sha(material(altered[-1])) == row["intervention"]["sha256"], "edit pin"
                        )
            compare([c["program"] for c in choices], logs["original"])
            compare([c["prior"] for c in choices], logs["prior"])
            compare(passed, logs["replay"])
            compare(altered, logs["altered"])
            for ((b, g), batch), expected in zip(requests, logs["parents"], strict=True):
                job = dict(id=b, programs=[p for _, _, p in batch], panel=panels[b][g])
                actual = engine.evaluate([job], policy="P", slice=7, breed=False)["worlds"][0]
                for row, comparison in zip(actual, expected, strict=True):
                    check(
                        [
                            row["sha256"],
                            row["rank"],
                            sum(t["work"] for t in row["trials"]),
                            sum(t["bill"] for t in row["trials"]),
                        ]
                        == comparison,
                        "parent replay",
                    )
                    totals["parents"] += 12
            if (i + 1) % 64 == 0:
                print(i + 1, "batches checked", flush=True)
    check(
        totals["fresh"] == 2064192
        and totals["parents"] == 639852
        and totals["edges"] == 4915200
        and totals["eligible"] == 4363 + 8582 + 78485 + 209907,
        "replay coverage",
    )
    print(dict(totals, distinct_profiles=len(checked), binary=sha(Path(exe).read_bytes())))


if __name__ == "__main__":
    replay(sys.argv[1], Path(sys.argv[2]))
