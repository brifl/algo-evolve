"""Recovery and evaluation rules for sealed final populations. No breeding."""

from collections import Counter, defaultdict
from time import perf_counter

import campaign
import bank_preflight as preflight
from checkpoint5_summary import canonical, check, read, sha
from dictionary_engine import ROOT
from memory_cost import challenge_cases, controls, ledger_rows, reconcile
from opportunity import founders, panel as panel, rank, rows
from bank_preflight import elections
from paired_results import digest
from replacement_plan import material
import tournament_run as run

CONFIG = ROOT / "configs/analyses/final-banks-v2.json"
CONFIG_KEY = "e6a73f1d5c928f3a441edac6990479a588f393bc7ac9963c3d42bd1a2b9dd314"
WIDTH = 8
FIRST = 4


def key(obj):
    return sha(canonical(obj))


def configuration():
    amendment = read(CONFIG)
    config = read(preflight.V1)
    check(
        key(amendment) == CONFIG_KEY
        and key(config) == amendment["base_sha256"] == preflight.V1_KEY,
        "unrecognized final-bank protocol",
    )
    config.update(amendment)
    for field in ("challenge_seed", "required_cases_sha256"):
        config["analysis"][field] = amendment["preflight"][field]
    return config


def required(settings):
    cases = preflight.validation(settings["challenge_seed"])
    ports = {canonical(c["ports"]) for c in cases}
    check(
        len(ports) == len(cases) == 160
        and key(cases) == settings["required_cases_sha256"]
        and sum(c["group"] == "confirmation" for c in cases) == 64,
        "required case identity",
    )
    return cases, ports


def source_receipt(out, expected, config):
    campaign.receipt(out)
    report = read(out / "report.json")
    job, status = read(out / "launch.json"), read(out / "status.json")
    raw = out / "raw"
    identity, frozen = read(raw / "identity.json"), read(raw / "freeze.json")
    result = raw / "study/results"
    study = report["study"]
    check(
        job == frozen["launch"] == identity["launch"]
        and job["campaign"] == expected["campaign"]
        and job["revision"] == expected["revision"]
        and job["mode"] == "experiment"
        and job["machine"] == "desktop"
        and job["image_id"] == config["image_id"]
        and job["seconds"] == config["seconds"]
        and frozen == report["freeze"]
        and frozen["campaign"] == config
        and all(frozen[k] == identity[k] for k in ("binary_sha256", "input_sha256"))
        and status == report["resources"]
        and status["status"] == "complete"
        and status["launch_sha256"] == key(job)
        and status["raw"]["sha256"] == expected["archive_sha256"]
        and study == read(result / "review.json")
        and study["sha256"] == expected["pair_sha256"] == digest(result / "pairs.csv")
        and study["recipe_sha256"] == expected["recipe_sha256"]
        and study["arms"] == expected["arms"]
        and study["pairs"] == expected["pairs"]
        and study["manifest_sha256"]
        == frozen["manifest_sha256"]
        == key(read(raw / "study/manifest.json")),
        "wrong source campaign",
    )
    return digest(out / "summary.sha256")


class Source:
    def __init__(self, folder, *, fixture_pairs=None, progress=None):
        config = configuration()
        source = config["source"]
        campaign_config, recipe = campaign.configuration(source["campaign"])
        fixture = fixture_pairs is not None
        self.receipt = "engineering" if fixture else source_receipt(folder, source, campaign_config)
        self.root = folder if fixture else folder / "raw/study"
        self.n = fixture_pairs if fixture else source["pairs"]
        self.settings = config["engineering" if fixture else "analysis"]
        self.recipe, self.bank = recipe, founders()
        self.cases, self.ports = required(self.settings)
        seed = recipe["engineering_seed" if fixture else "measurement_seed"]
        self.spec = read(self.root / "manifest.json")
        self.seals = read(self.root / "seal.json")
        previous = challenge_cases(seed)
        # Check static fields, including both founders, using the original manifest builder.
        # The full input pass below binds every panel, including any recovered prefix.
        expected = run.manifest(recipe["engineering_seed"], 1, recipe)
        expected.update(
            seed=seed,
            bounds=run.limits(self.n, maximum=recipe["target_pairs"]),
            challenge_seeds=[seed + 1, seed + 2],
            challenge_sha256=key(previous),
            panel_sha256=self.spec["panel_sha256"],
        )
        check(
            self.spec == expected
            and self.spec["recipe_sha256"] == source["recipe_sha256"]
            and len(self.seals) == len(self.spec["panel_sha256"]) == self.n
            and read(self.root / "challenge.json") == dict(cases=previous, seal=key(self.seals)),
            "archive identity or seal",
        )
        self.disjoint(previous)
        if fixture:
            proof, training, fresh = preflight.scan(
                recipe,
                seed,
                self.settings["panel_seed"],
                self.n,
                [self.settings["challenge_seed"]],
                progress=progress,
            )
        else:
            proof, training, fresh = preflight.corrected(progress=progress)
            check(proof == config["preflight"], "frozen preflight drift")
        check(
            training == self.spec["panel_sha256"]
            and proof["previous_sha256"] == key(previous)
            and proof["required_cases_sha256"] == key(self.cases),
            "panel or case drift",
        )
        self.fresh = fresh

    def disjoint(self, cases):
        check(all(canonical(c["ports"]) not in self.ports for c in cases), "validation overlap")

    def read(self, index, ids):
        batch = run.load_block(self.root, "selection", index)
        for b, pair in zip(ids, batch, strict=True):
            check(
                len(pair) == 2 and run.commitment(self.spec, b, pair) == self.seals[b],
                f"source selection seal {b}",
            )
            fresh = elections(self.settings["panel_seed"], b, self.recipe)
            check(list(map(key, fresh)) == self.fresh[b], "election panel drift")
            for group in fresh:
                self.disjoint(group)
            yield b, pair, fresh


def recover(engine, record, bank):
    programs = engine.request(
        "replay_edits",
        record=record,
        final_bank=True,
        start=bank["14/start"],
        marked=bank["14/consumer_only"],
    )["bank"]
    log = bytes.fromhex(record["history"])
    final = rows(log, 15)
    priority = [r[7] for r in final]
    check(
        sha(log) == record["digest"]
        and len(programs) == 64
        and sorted(priority) == list(range(64)),
        "generation 15 bank",
    )
    for r, costs in zip(final, ledger_rows(bytes.fromhex(record["ledger"]), 15), strict=True):
        w, b, p, a, n, expense, _ = reconcile(costs[:12])
        check(r[2:6] == (p, a, n, expense) and r[8:10] == (w, b), "archived rank or charges")
    winner = min(range(64), key=lambda i: rank(final[i]))
    choice = record["final"]
    check(
        choice["g"] == 15
        and winner == choice["slot"]
        and material(programs[winner]) == material(choice["program"])
        and sha(material(programs[winner])) == choice["sha256"],
        "original winner",
    )
    return programs, priority, winner


def evaluate(engine, requests, costs, width=WIDTH):
    """Exact-size worlds, up to 64 programs x 16 traces. Never pad or draw priorities."""
    check(1 <= width <= WIDTH, "evaluation width")
    groups = defaultdict(list)
    for tag, programs, cases in requests:
        for start in range(0, len(programs), 64):
            chunk = programs[start : start + 64]
            groups[len(chunk), len(cases)].append((tag, chunk, cases))
    scores = {}
    for group in groups.values():
        for i in range(0, len(group), width):
            jobs = group[i : i + width]
            worlds = [
                dict(id=j, programs=[p for _, p in items], panel=cases)
                for j, (_, items, cases) in enumerate(jobs)
            ]
            reply = engine.evaluate(worlds, policy="D", compact=True)
            costs["calls"] += 1
            for (tag, items, cases), rows_ in zip(jobs, reply["worlds"], strict=True):
                limit = sum(c["wallet"] for c in cases)
                for (h, _), row in zip(items, rows_, strict=True):
                    check(
                        row[0] == h
                        and (tag, h) not in scores
                        and 0 <= row[6] <= row[7] <= limit
                        and row[6] <= 4096 * len(cases)
                        and type(row[8]) is bool,
                        "score order, duplicate or bill",
                    )
                    costs.update(traces=len(cases), work=row[6], bill=row[7])
                    scores[tag, h] = row
    return scores


def elect(slots, priorities, scores, tag):
    # The archived receipt rank defers expense and size when min(hits) is zero.
    return min(
        range(len(slots)), key=lambda i: rank([0, 0, *scores[tag, slots[i]][1:6], priorities[i]])
    )


def election_batch(engine, source, index, ids, register):
    begin = perf_counter()
    cache, requests, data = {}, {}, []
    costs = Counter()
    for b, pair, panels in source.read(index, ids):
        banks = []
        for rec in pair:
            programs, priority, original = recover(engine, rec, source.bank)
            slots = []
            for p in programs:
                raw = material(p)
                h = sha(raw)
                if h in cache:
                    check(cache[h][0] == raw, "material collision")
                else:
                    register(h, raw, p)
                    cache[h] = raw, p
                slots.append(h)
            banks.append(dict(slots=slots, priority=priority, winners=[original]))
        tags = [key(group) for group in panels]
        for tag, group in zip(tags, panels, strict=True):
            panel_, table = requests.setdefault(tag, (group, {}))
            check(group == panel_, "panel digest collision")
            for bank in banks:
                for h in bank["slots"]:
                    table[h] = cache[h][1]
        data.append(dict(pair=b, source=source.seals[b], panels=tags, banks=banks))
    scoring = perf_counter()
    scores = evaluate(
        engine,
        [(tag, list(items.items()), cases) for tag, (cases, items) in requests.items()],
        costs,
    )
    for item in data:
        for bank in item["banks"]:
            slots = bank["slots"]
            for tag in item["panels"]:
                bank["winners"].append(elect(slots, bank["priority"], scores, tag))
                for h in slots:
                    row = scores[tag, h]
                    costs.update(logical_traces=12, logical_work=row[6], logical_bill=row[7])
            bank["winner_ids"] = [slots[i] for i in bank["winners"]]
    costs.update(recover_s=scoring - begin, evaluate_s=perf_counter() - scoring)
    return data, costs


def classify(engine, programs, cases, *, exhaustive=False, width=WIDTH):
    check(len(cases) == 160, "validation length")
    active = list(programs)
    verdict = {h: [True, 0, 0, 0] for h, _ in programs}
    check(len(verdict) == len(programs), "duplicate classification")
    costs = Counter()
    for start in [0, *range(FIRST, len(cases), 16)]:
        if not active:
            break
        group = cases[start : start + 16] if start else cases[:FIRST]
        scores = evaluate(engine, [(start, active, group)], costs, width)
        survivors = []
        for h, p in active:
            row = scores[start, h]
            result = verdict[h]
            result[0] &= row[8]
            result[1] += len(group)
            result[2] += row[6]
            result[3] += row[7]
            if result[0] or exhaustive:
                survivors.append((h, p))
        active = survivors
    check(all(not v[0] or v[1] == 160 for v in verdict.values()), "short confirmation")
    return verdict, costs


def verify_controls(engine, source):
    examples = controls(source.bank)
    programs = [(sha(material(p)), p) for p in examples.values()]
    verdict, charges = classify(engine, programs, source.cases, exhaustive=True)
    for name, (h, _) in zip(examples, programs, strict=True):
        check(verdict[h][1] == 160 and verdict[h][0] == (name != "payload"), "control " + name)
    check(len(programs) == 5 and charges["traces"] == 800, "control coverage")
    return charges
