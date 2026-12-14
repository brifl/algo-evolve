"""Bounded cohorts, all-arm seal, and one-use evaluation of final champions."""

import gzip
import json

from checkpoint5_summary import check, read, sha
from dictionary_cases import LOADS, panel_id, transfer_case
from dictionary_engine import directed, winner
from dictionary_run import commit, history, sealed, u64
from dictionary_summary import answers, verify_trial
from pressure import ARMS, design, exposure


def name(spec):
    return str(spec["cohort"]) + spec["arm"]


def champions(worlds, spec):
    values = []
    for r, w in zip(spec["replicates"], worlds, strict=True):
        j = winner(w["slots"], spec["deferred"])
        check(w["id"] == r and j == w["winner"], "wrong champion")
        row = w["slots"][j]
        values.append(
            dict(
                id=[r, len(spec["loads"]) - 1, j],
                material=w["bank"][j],
                sha256=row["sha256"],
                rank=row["rank"],
            )
        )
    return values


def seal(root, scope):
    banks = {a: [] for a in ARMS}
    histories = {}
    for spec in design(scope):
        key = name(spec)
        f = root / key
        check(read(f / "manifest.json") == spec, "bank manifest")
        front = read(f / "latest.json")
        check(front["traces"] == spec["trace_cap"] and front["diagnostics"], "short exposure")
        for row in history(f):
            last = row
        histories[key] = panel_id(front)
        banks[spec["arm"]].extend(champions(last["worlds"], spec))
    record = dict(scope=scope, banks=banks, histories=histories)
    sealed(root / "winners.json", record)
    return record


def transfer(engine, root, scope):
    frozen = seal(root, scope)
    target = root / "transfer"
    target.mkdir()  # No repeated evaluation of a bank.
    t = design(scope)[0]["transfer"]
    files = {}
    for idx, first in enumerate(frozen["banks"]["A"]):
        r = first["id"][0]
        winners = [frozen["banks"][a][idx] for a in ARMS]
        check(all(w["id"][0] == r for w in winners), "unmatched block")
        cases = directed() + [
            transfer_case(t["seed"], r, i, j, t["domain"]) for i in range(5) for j in range(64)
        ]
        results = {a: [] for a in ARMS}
        for start in range(0, len(cases), 16):
            rows = engine.evaluate(
                [
                    dict(
                        id=r,
                        programs=[w["material"] for w in winners],
                        panel=cases[start : start + 16],
                    )
                ]
            )["worlds"][0]
            for a, row, w in zip(ARMS, rows, winners, strict=True):
                check(row["sha256"] == w["sha256"], "transfer program changed")
                results[a].extend(row["trials"])
        files[str(r)] = commit(
            target / f"{r}.json.gz", dict(cases=cases, results=results, replicate=r)
        )
    sealed(target / "index.json", dict(winners=panel_id(frozen), files=files))


def verify_transfer(root, scope, frozen):
    index = read(root / "transfer/index.json")
    check(index["winners"] == panel_id(frozen), "winner digest")
    specs = design(scope)
    t = specs[0]["transfer"]
    result = {a: [] for a in ARMS}
    ids = [w["id"][0] for w in frozen["banks"]["A"]]
    check(set(index["files"]) == set(map(str, ids)), "incomplete bank")
    for r in ids:
        raw = gzip.decompress((root / "transfer" / f"{r}.json.gz").read_bytes())
        check(sha(raw) == index["files"][str(r)], "transfer checksum")
        record = json.loads(raw)
        bank = record["cases"]
        check(
            record["replicate"] == r and len(bank) == 326 and bank[:6] == directed(),
            "transfer cases",
        )
        for j, c in enumerate(bank[6:]):
            check(
                c["stream"]["key"] == [t["seed"], r, 0, j, t["domain"]]
                and c["load"] == LOADS[j // 64]
                and len(answers(c)) == 8
                and answers(c).count(0) == 4,
                "transfer identity",
            )
        for a in ARMS:
            trials = record["results"][a]
            for case, trial in zip(bank, trials, strict=True):
                verify_trial(trial, case)
            direct = sum(
                t["status"] == "COMPLETE" and t["outputs"] == answers(c)
                for c, t in zip(bank[:6], trials[:6])
            )
            loads = {}
            for i, load in enumerate(LOADS):
                group = trials[6 + 64 * i : 70 + 64 * i]
                p, q = [sum(z[k] for z in group) for k in ("present", "absent")]
                done = sum(z["status"] == "COMPLETE" for z in group)
                loads[load] = dict(
                    present=p, absent=q, complete=done, passed=min(p, q) >= 244 and done == 64
                )
            result[a].append(
                dict(
                    replicate=r,
                    directed=direct,
                    loads=loads,
                    passed=direct == 6 and all(row["passed"] for row in loads.values()),
                    work=u64(sum(z["work"] for z in trials)),
                    bill=u64(sum(z["bill"] for z in trials)),
                )
            )
    check(
        sum(len(v) * 326 for v in result.values()) == exposure(specs)["transfer"], "transfer count"
    )
    return result
