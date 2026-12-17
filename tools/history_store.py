"""Stream sealed births, reuse verified material, and commit one complete paired batch."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from struct import Struct, unpack_from
from time import perf_counter

import bank_report
import bank_rules as rules
import bank_scores
import bank_store
from bank_store import Store, release_material
import campaign
from checkpoint5_summary import check, read, save, sha
import final_banks
import lineage
from opportunity import rows
from paired_results import digest
from replacement_plan import material, OPCODES
import tournament_run as run

CONFIG_KEY = "674ad7c42f2aa4595f0f814d7e559f53055df8ce4cde45ae34d8620ca867c3f4"
ROW = Struct("<4BI")
VERDICT = Struct("<32sBBQQ")
WIDTH = 4096


def configuration():
    config = read(lineage.CONFIG)
    check(rules.key(config) == CONFIG_KEY, "repair history protocol changed")
    return config


@lru_cache(maxsize=65536)
def instruction(op, x, y, z, k):
    name = OPCODES[op]
    if name == "CALL":
        return (name, k >> 8, x, y, z, k & 255)
    if name in ("IMM", "IN", "JNZ"):
        return (name, x, k)
    return (name, x, y, z)[: (2, 4, 4, 4, 3, 3, 2, 2, 2, 1)[op]]


def decode(raw):
    # Only cache misses need assembly for the pinned JSON-lines evaluator.
    length, defs = unpack_from("<HH", raw)
    pos = 4

    def body(n):
        nonlocal pos
        start = pos
        pos += 8 * n
        return [instruction(*r) for r in ROW.iter_unpack(raw[start:pos])]

    p = dict(main=body(length), definitions={})
    for _ in range(defs):
        i, n = raw[pos : pos + 2]
        pos += 4
        p["definitions"][str(i)] = body(n)
    check(material(p) == raw, "material round trip")
    return p


def measured(selection, banks):
    """Only compact identities here. Selection blocks are checked as consumed."""
    db, raw, report = bank_scores.archive(banks)
    pins = report["freeze"]["pins"]
    config = configuration()["source"]
    original = rules.configuration()["source"]
    campaign_config, recipe = campaign.configuration(config["campaign"])
    check(
        rules.source_receipt(selection, original, campaign_config) == pins["source"]
        and bank_scores.configuration()["source"]["report_sha256"] == config["report_sha256"]
        and pins["settings"]["required_cases_sha256"] == config["required_cases_sha256"],
        "source receipts",
    )
    root = selection / "raw/study"
    spec, seals = read(root / "manifest.json"), read(root / "seal.json")
    check(
        rules.key(spec) == pins["manifest_sha256"]
        and rules.key(seals) == pins["source_seal"]
        and spec["recipe"] == recipe
        and sorted(spec["starts"].values()) == sorted(config["excluded_material_sha256"])
        and len(seals) == len(spec["panel_sha256"]) == config["pairs"],
        "manifest or ordered seals",
    )
    return Inputs(root, db, raw, report, spec, seals)


def fixture(engine, folder, n):
    """Generate a separate CP17-shaped source and endpoint on engineering keys only."""
    root = folder / "study"
    db = folder / "banks.sqlite"
    if not folder.exists():
        folder.mkdir()
        final_banks.fixture(engine, root, n)
        source = rules.Source(root, fixture_pairs=n)
        store = Store(db, dict(pairs=n))
        try:
            bank_store.run(store, engine, source, lambda *args: None, lambda: None)
            report = bank_report.reduce(
                store, folder / "pairs.csv.gz", lambda *args: None, lambda: None
            )
        finally:
            store.db.close()
        report.update(
            flags_sha256=digest(folder / "pairs.csv.gz"),
            cases_sha256=digest(folder / "cases.sha256"),
            store_sha256=digest(db),
            freeze=dict(pins=dict(settings=source.settings)),
        )
        save(folder / "report.json", report)
    report = read(folder / "report.json")
    check(report["pairs"] == n and report["store_sha256"] == digest(db), "engineering endpoint")
    return Inputs(root, db, folder, report, read(root / "manifest.json"), read(root / "seal.json"))


class Inputs:
    def __init__(self, root, db, raw, report, spec, seals):
        self.root, self.spec, self.seals = root, spec, seals
        self.n = len(seals)
        self.cases, _ = rules.required(report["freeze"]["pins"]["settings"])
        self.bank = rules.founders()
        self.starts = [material(self.bank["14/" + kind]) for kind in ("start", "consumer_only")]
        self.excluded = {sha256(v).digest() for v in self.starts}
        check(
            {h.hex() for h in self.excluded} == set(spec["starts"].values()), "supplied materials"
        )
        self.flags = bank_scores.available(raw, report)
        self.proofs = (raw / "cases.sha256").read_bytes()
        check(
            len(self.proofs) == 32 * self.n and sha(self.proofs) == report["cases_sha256"],
            "endpoint index",
        )
        self.identity = dict(
            manifest=rules.key(spec),
            seal=rules.key(seals),
            validation=rules.key(self.cases),
            cases=report["cases_sha256"],
            flags=report["flags_sha256"],
            store=report["store_sha256"],
        )
        self.old = Store.readonly(db)
        self.path = db
        self.old.db.execute("PRAGMA cache_size=-262144")

    def endpoint(self, item, b):
        outcomes = self.old.outcomes(item)
        case = bank_report.case(item, outcomes)
        flags = [case["arms"][a]["flags"] for a in bank_report.ARMS]
        check(
            item["pair"] == b
            and item["source"] == self.seals[b]
            and rules.key(case) == self.proofs[32 * b : 32 * b + 32].hex()
            and flags == self.flags.get(b, [[0] * 6] * 2),
            "saved bank source, case or flags",
        )
        return outcomes


def recover(replay, source, record, programs):
    log = bytes.fromhex(record["history"])
    check(sha(log) == record["digest"], "history digest")
    reply = replay.request(
        "replay_edits",
        lineage=True,
        record=record,
        start=source.bank["14/start"],
        marked=source.bank["14/consumer_only"],
    )
    hashes = []
    for v in [*source.starts, *map(bytes.fromhex, reply["changed"])]:
        h = sha256(v).digest()
        check(programs.setdefault(h, v) == v, "material collision")
        hashes.append(h)
    refs = reply["refs"]
    check(
        len(refs) == 16 and refs[0] == [0] * 63 + [1] and all(len(row) == 64 for row in refs),
        "generation export",
    )
    return [[hashes[i] for i in row] for row in refs], log, reply["rejected"]


def mask(slots, passed):
    return sum(1 << i for i, h in enumerate(slots) if passed[h])


def evidence(history, log, passed, bank, outcomes):
    masks = [mask(v, passed) for v in history]
    check(
        [h.hex() for h in history[-1]] == bank["slots"]
        and [r[7] for r in rows(log, 15)] == bank["priority"]
        and masks[-1] == sum(outcomes[h][0] << i for i, h in enumerate(bank["slots"])),
        "final materials, priorities or pass mask",
    )
    edges = bytearray()
    ranks = {}
    for g in range(15):
        turn = rows(log, g)
        if masks[g]:
            ranks[str(g)] = [list(r[2:10]) for r in turn]
        for s, r in enumerate(turn):
            parent = r[10]
            same = bool(r[13] & 32)
            check(same == (history[g][parent] == history[g + 1][s]), "edge material mismatch")
            edges.append(parent + 64 * same)
    return dict(
        masks=masks,
        edges=edges.hex(),
        ranks=ranks,
        material_sha256=sha(b"".join(h for generation in history for h in generation)),
    )


def cache_digest(rows):
    digest = sha256()
    for h, raw, ok, n, w, b in rows:
        check(
            sha256(raw).digest() == h and ok in (0, 1) and 4 <= n <= 160 and (not ok or n == 160),
            "invalid cached material or verdict",
        )
        digest.update(VERDICT.pack(h, ok, n, w, b))
    return digest.hexdigest()


class History(Store):
    def __init__(self, path, pins):
        super().__init__(path, pins)
        self.db.execute("PRAGMA cache_size=-524288")
        self.db.execute("""CREATE TABLE IF NOT EXISTS cache(
            id INTEGER PRIMARY KEY, hash BLOB UNIQUE, raw BLOB, ok INTEGER, n INTEGER, work INTEGER, bill INTEGER)""")

    def cached(self, programs, ids):
        passed = {}
        for start in range(0, len(ids), 512):
            part = ids[start : start + 512]
            query = " IN (" + ",".join("?" for _ in part) + ")"
            for h, raw, ok in self.db.execute(
                "SELECT hash,raw,ok FROM cache WHERE hash" + query, part
            ):
                check(programs[h] == raw, "verdict cache bytes")
                passed[h] = ok
        return passed

    @staticmethod
    def historical(source, programs, ids):
        passed = {}
        missing = [h.hex() for h in ids]
        for start in range(0, len(missing), 512):
            part = missing[start : start + 512]
            query = (
                "SELECT h,body,pass,traces FROM programs JOIN verdicts USING(h) WHERE h IN ("
                + ",".join("?" for _ in part)
                + ")"
            )
            for key, body, ok, n in source.old.db.execute(query, part):
                h = bytes.fromhex(key)
                check(
                    programs[h] == material(json.loads(body)) and n and (not ok or n == 160),
                    "historical verdict bytes",
                )
                passed[h] = ok
        return passed

    @staticmethod
    def classify(engine, cases, programs, todo):
        charges = Counter()
        results = []
        for start in range(0, len(todo), WIDTH):
            part = todo[start : start + WIDTH]
            verdicts, cost = rules.classify(
                engine, [(h.hex(), decode(programs[h])) for h in part], cases
            )
            charges.update(cost)
            for h in part:
                ok, n, w, b = verdicts[h.hex()]
                results.append((h, int(ok), n, w, b))
        return results, charges

    @staticmethod
    def join(programs, passed, todo, results, charges, excluded):
        inserts = []
        for h, (key, ok, n, w, b) in zip(todo, results, strict=True):
            check(h == key and h not in passed, "verdict order or double scoring")
            passed[h] = ok
            inserts.append((h, programs[h], ok, n, w, b))
        ids = programs.keys() - excluded
        charges.update(new=len(inserts), unique_batch=len(ids))
        check(
            ids == passed.keys() - excluded
            and len(ids) == charges["historical_hits"] + charges["cache_hits"] + len(inserts),
            "cache coverage",
        )
        return passed, inserts

    def verdicts(self, engine, source, programs, required, charges):
        ids = sorted(programs.keys() - source.excluded)
        passed = self.cached(programs, ids)
        old = self.historical(source, programs, [h for h in ids if h not in passed])
        charges.update(cache_hits=len(passed), historical_hits=len(old))
        passed.update(old)
        passed.update(dict.fromkeys(source.excluded, 0))
        check(required <= passed.keys(), "new material at endpoint")
        todo = [h for h in ids if h not in passed]
        results, cost = self.classify(engine, source.cases, programs, todo)
        charges.update(cost)
        return self.join(programs, passed, todo, results, charges, source.excluded)

    @staticmethod
    def prepare(replay, source, start, stop, items):
        begin = perf_counter()
        pairs = run.load_block(source.root, "selection", start // run.BATCH)
        programs, required, pending = {}, set(), []
        costs = Counter()
        check(len(pairs) == len(items) == stop - start, "selection batch geometry")
        for b, (pair, item) in enumerate(zip(pairs, items, strict=True), start):
            check(
                len(pair) == 2 and run.commitment(source.spec, b, pair) == source.seals[b],
                "selection commitment",
            )
            outcomes = source.endpoint(item, b)
            for record, bank in zip(pair, item["banks"], strict=True):
                history, log, rejected = recover(replay, source, record, programs)
                required.update(history[-1])
                pending.append((history, log, bank, outcomes))
                costs.update(
                    rejected=rejected,
                    bank_slots=1024,
                    nonelite_proposals=945,
                    intermediate_slots=896,
                )
        costs["replay_s"] = perf_counter() - begin
        return programs, required, pending, costs

    def commit_batch(self, replay, engine, source, start, stop, items):
        programs, required, pending, costs = self.prepare(replay, source, start, stop, items)
        recovered = perf_counter()
        passed, inserts = self.verdicts(engine, source, programs, required, costs)
        costs["verdict_s"] = perf_counter() - recovered
        self.commit(source, start, stop, pending, passed, inserts, costs)

    def commit(self, source, start, stop, pending, passed, inserts, costs):
        cells = []
        for history, log, bank, outcomes in pending:
            costs["excluded_intermediate_slots"] += sum(
                h in source.excluded for generation in history[1:-1] for h in generation
            )
            entry = evidence(history, log, passed, bank, outcomes)
            lineage.follow(entry)
            cells.append(entry)
        values = [[b, cells[i : i + 2]] for b, i in enumerate(range(0, len(cells), 2), start)]
        with self.db:
            self.db.executemany(
                "INSERT INTO cache(hash,raw,ok,n,work,bill) VALUES(?,?,?,?,?,?)", inserts
            )
            self.append(
                "history",
                start,
                stop,
                values,
                dict(counts=dict(costs), cache=cache_digest(inserts)),
            )
        release_material()

    def scan(self, n, progress, admit):
        """Check the committed prefix and its append-only verdict ranges before any reuse."""
        end = offset = 0
        for start, end, values, cost, proof in self.batches("history"):
            admit()
            count = cost["counts"]["new"]
            rows = self.db.execute(
                "SELECT hash,raw,ok,n,work,bill FROM cache WHERE id>? AND id<=? ORDER BY id",
                (offset, offset + count),
            )
            check(
                end == min(start + run.BATCH, n)
                and [b for b, _ in values] == list(range(start, end))
                and cache_digest(rows) == cost["cache"],
                "history checkpoint",
            )
            offset += count
            progress(end, n)
        check(
            self.db.execute("SELECT count(*) FROM cache").fetchone()[0] == offset,
            "uncommitted verdicts",
        )
        return end

    def remaining(self, source, progress, admit):
        n = source.n
        done = self.scan(n, lambda i, n: progress("checking", i, n), admit)
        for start, stop, items, _, _ in source.old.batches("election"):
            if stop <= done:
                continue
            check(start == done and stop == min(n, start + run.BATCH), "source batch order")
            admit()
            yield start, stop, items
            done = stop
        check(done == n, "truncated archive")

    def analyze(self, replay, engine, source, progress, admit):
        for start, stop, items in self.remaining(source, progress, admit):
            self.commit_batch(replay, engine, source, start, stop, items)
            progress("history", stop, source.n)

    def reduce(self, n, checks, progress, admit):
        totals = Counter()
        chain = sha256()
        proofs = bytearray()

        def records():
            for start, end, items, cost, proof in self.batches("history"):
                admit()
                totals.update(cost["counts"])
                chain.update(bytes.fromhex(rules.key([items, cost["cache"]])))
                proofs.extend(bytes.fromhex(proof))
                yield from items
                progress("reduction", end, n)

        study = lineage.summarize(records(), n, checks)
        check(
            totals["new"] == self.db.execute("SELECT count(*) FROM cache").fetchone()[0],
            "cache count",
        )
        for field, multiplier in (
            ("bank_slots", 2048),
            ("nonelite_proposals", 1890),
            ("intermediate_slots", 1792),
        ):
            check(
                totals[field] == n * multiplier and (not checks or totals[field] == checks[field]),
                "workload coverage",
            )
        totals["reused_intermediate_slots"] = (
            totals["intermediate_slots"] - totals["new"] - totals["excluded_intermediate_slots"]
        )
        totals["skipped_cases"] = 160 * totals["new"] - totals["traces"]
        return dict(
            study=study,
            charges=dict(totals),
            science_sha256=chain.hexdigest(),
            index_sha256=sha(proofs),
        ), bytes(proofs)
