"""Read sealed final banks once. Keep a standalone, content-addressed election table."""

from collections import Counter
from contextlib import closing
import csv
import gzip
from io import BytesIO
import json

import bank_report
from bank_report import ARMS
import bank_rules as rules
from bank_store import Store, release_material
import campaign
from checkpoint5_summary import canonical, check, read, sha
from dictionary_engine import ROOT
from final_banks import current
from paired_results import digest
from replacement_plan import material

SCHEMA = "algo-evolve.bank-scores/1"
CONFIG = ROOT / "configs/analyses/service-ties-v1.json"
CONFIG_KEY = "759e8a8c1a27ee159b669c0dea0d450eae77e454dc09fbf3d037bb6cb7eaa502"


def configuration():
    config = read(CONFIG)
    check(rules.key(config) == CONFIG_KEY, "unrecognized tie comparison")
    return config


def reference():
    source = configuration()["source"]
    path = ROOT / source["report"]
    check(digest(path) == source["report_sha256"], "changed reference report")
    return read(path)


def archive(root):
    """Validate the measured source only. Engineering cannot substitute its own pins."""
    out = current(root)
    campaign.receipt(out)
    report = reference()
    source = configuration()["source"]
    previous = rules.configuration()
    job, pins = (report["freeze"][k] for k in ("launch", "pins"))
    raw = out / "raw"
    db = root / "data/banks.sqlite"
    wal = db.with_suffix(".sqlite-wal")
    identity = read(raw / "identity.json")
    preset = read(ROOT / "configs/empty-desktop.json")
    preset["physical"]["batch_cap"] = rules.WIDTH
    check(
        digest(out / "report.json") == source["report_sha256"]
        and report["status"] == report["resources"]["status"] == "complete"
        and report["engineering"] is False
        and report["pairs"] == report["verified_pairs"] == pins["pairs"] == source["pairs"]
        and job["mode"] == pins["mode"] == "archive"
        and read(out / "launch.json") == identity["launch"] == job
        and read(out / "status.json") == report["resources"]
        and read(raw / "pins.json") == pins
        and pins["config_sha256"] == job["config_sha256"] == rules.CONFIG_KEY
        and pins["settings"] == previous["analysis"]
        and pins["binary"] == identity["binary_sha256"] == digest(root / "data/engine")
        and read(raw / "preset.json") == preset
        and pins["physical"] == preset["physical"]
        and db.stat().st_size == report["store_bytes"]
        and (not wal.exists() or wal.stat().st_size == 0)
        and digest(db) == report["store_sha256"]
        and digest(raw / "cases.sha256") == report["cases_sha256"],
        "unsealed or mismatched final banks",
    )
    cases, _ = rules.required(pins["settings"])
    seal = report["charges"]["seal"]
    store = Store.readonly(db)
    with closing(store.db):
        check(
            store.get("pins") == pins
            and store.get("seal") == seal
            and seal["required_sha256"] == rules.key(cases)
            and store.get("validation")
            == dict(chain=report["charges"]["validation_sha256"], seal=rules.key(seal)),
            "database seal",
        )
    return db, raw, report


def available(raw, report):
    # Verify the compressed bytes before opening the flags. Retain only sparse rows.
    buf = (raw / "pairs.csv.gz").read_bytes()
    check(sha(buf) == report["flags_sha256"], "pair flags digest")
    selected = {}
    totals = Counter()
    n = 0
    with gzip.open(BytesIO(buf), "rt", newline="") as stream:
        rows = csv.reader(stream)
        fields = ("any", *bank_report.RULES, "slots", "distinct")
        check(next(rows) == ["pair", *[a + "_" + k for a in ARMS for k in fields]], "flag header")
        for row in rows:
            b, *values = map(int, row)
            check(b == n and len(values) == 12, "pair order or length")
            n += 1
            flags = [values[:6], values[6:]]
            for arm, f in zip(ARMS, flags, strict=True):
                check(f[0] in (0, 1) and (f[0] or not any(f)), "invalid skipped bank")
                totals[arm] += f[0]
            if any(f[0] for f in flags):
                selected[b] = flags
    check(
        n == report["pairs"] and all(totals[a] == report["rows"][a]["available"] for a in ARMS),
        "availability coverage",
    )
    return selected


def load_pair(store, proofs, b, flags, seed, recipe):
    item = store.bank(b)
    outcomes = store.outcomes(item)
    case = bank_report.case(item, outcomes)
    proofs.seek(b * 32)
    check(
        case["pair"] == b
        and proofs.read(32).hex() == rules.key(case)
        and [case["arms"][a]["flags"] for a in ARMS] == flags,
        "case or flag mismatch",
    )
    panels = rules.elections(seed, b, recipe)
    check(
        list(map(rules.key, panels)) == item["panels"] and all(len(p) == 12 for p in panels),
        "election panel identity",
    )
    banks = {a: bank for a, bank, f in zip(ARMS, item["banks"], flags, strict=True) if f[0]}
    ids = sorted({h for bank in banks.values() for h in bank["slots"]})
    programs = {}
    for h, body in store.db.execute(
        "SELECT h,body FROM programs WHERE h IN (" + ",".join("?" for _ in ids) + ")", ids
    ):
        p = json.loads(body)
        check(sha(material(p)) == h, "program digest")
        programs[h] = p
    check(len(programs) == len(ids), "missing program")
    return dict(pair=b, panels=item["panels"], banks=banks), programs, panels, outcomes


def collect(engine, db, raw, report, path, binding, progress, *, batch=16):
    selected = available(raw, report)
    config = rules.configuration()
    campaign_config, recipe = campaign.configuration(config["source"]["campaign"])
    check(campaign_config["recipe_sha256"] == config["source"]["recipe_sha256"], "election recipe")
    seed = report["freeze"]["pins"]["settings"]["panel_seed"]
    founders = rules.founders()
    excluded = {sha(material(founders["14/" + k])) for k in ("start", "consumer_only")}
    ids = list(selected)
    costs = Counter()
    store = Store.readonly(db)
    # At most one row per logical panel and slot. Priorities stay bank-local.
    cache = {}
    with (
        closing(store.db),
        (raw / "cases.sha256").open("rb") as proofs,
        gzip.GzipFile(filename=str(path), mode="wb", compresslevel=1, mtime=0) as stream,
    ):
        stream.write(canonical(dict(schema=SCHEMA, binding=binding, pairs=report["pairs"])) + b"\n")
        for i in range(0, len(ids), batch):
            pending, requests = [], {}
            for b in ids[i : i + batch]:
                data, programs, panels, outcomes = load_pair(
                    store, proofs, b, selected[b], seed, recipe
                )
                for tag, panel in zip(data["panels"], panels, strict=True):
                    group, unique = requests.setdefault(tag, (panel, {}))
                    check(group == panel, "panel collision")
                    for h, p in programs.items():
                        if (tag, h) not in cache:
                            unique[h] = p
                pending.append((data, programs, outcomes))
            cache.update(
                rules.evaluate(
                    engine,
                    [
                        (tag, sorted(unique.items()), panel)
                        for tag, (panel, unique) in requests.items()
                    ],
                    costs,
                )
            )
            for data, programs, outcomes in pending:
                rows = {}
                for h, p in programs.items():
                    ok, n, _, _ = outcomes[h]
                    check(
                        (n == 0) == (h in excluded) and (not ok or n == 160),
                        "eligibility or verdict",
                    )
                    # Compact row[8] covers one panel only. The verdict comes from the sealed store.
                    scores = [cache[tag, h][1:8] for tag in data["panels"]]
                    check(
                        all(r[4] == len(material(p)) and r[6] <= r[3] for r in scores),
                        "size or expense",
                    )
                    rows[h] = [ok, *scores]
                stream.write(canonical(dict(**data, programs=rows)) + b"\n")
            release_material()
            progress(min(i + batch, len(ids)), len(ids))
    check(costs["traces"] == 12 * len(cache), "duplicate score execution")
    return dict(costs)


def records(path, binding, pairs):
    with gzip.open(path, "rb") as stream:
        check(
            json.loads(next(stream)) == dict(schema=SCHEMA, binding=binding, pairs=pairs),
            "score table binding",
        )
        last = -1
        for line in stream:
            row = json.loads(line)
            check(
                last < row["pair"] < pairs
                and row["banks"]
                and set(row["banks"]) <= set(ARMS)
                and set(row["programs"])
                == {h for bank in row["banks"].values() for h in bank["slots"]}
                and len(row["panels"]) == 2,
                "score pair order or shape",
            )
            last = row["pair"]
            yield row
