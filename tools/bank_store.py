"""Transactional bank maps, global election seal and material-level validation."""

from collections import Counter
import json
import sqlite3
from time import perf_counter

from bank_rules import classify, election_batch, key, verify_controls
from checkpoint5_summary import canonical, check, sha
from replacement_plan import encoded, library, material
from tournament_run import BATCH

CHUNK = 1024


def release_material():
    # The shared encoder memoizes rows and whole libraries. Keep its working
    # set to one batch even if every restored program has a different library.
    library.cache_clear()
    encoded.cache_clear()


class Store:
    @classmethod
    def readonly(cls, path):
        obj = cls.__new__(cls)
        obj.db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        return obj

    def __init__(self, path, pins):
        self.db = db = sqlite3.connect(path)
        db.execute("PRAGMA cache_size=-65536")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA wal_autocheckpoint=8192")
        db.execute("PRAGMA synchronous=FULL")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS state(name TEXT PRIMARY KEY, data BLOB);
            CREATE TABLE IF NOT EXISTS programs(id INTEGER PRIMARY KEY, h TEXT NOT NULL UNIQUE, body BLOB);
            CREATE TABLE IF NOT EXISTS batches(phase TEXT, start INTEGER, stop INTEGER,
                payload BLOB, costs BLOB, digest TEXT, PRIMARY KEY(phase,start));
            CREATE TABLE IF NOT EXISTS verdicts(h TEXT PRIMARY KEY, pass INTEGER, traces INTEGER,
                work INTEGER, bill INTEGER) WITHOUT ROWID;
        """)
        self.pins = pins
        with db:
            self.bind("pins", pins)

    def get(self, name):
        row = self.db.execute("SELECT data FROM state WHERE name=?", (name,)).fetchone()
        return json.loads(row[0]) if row else None

    def bind(self, name, value):
        self.db.execute("INSERT OR IGNORE INTO state VALUES(?,?)", (name, canonical(value)))
        check(self.get(name) == value, "checkpoint mismatch: " + name)

    def register(self, h, raw, p):
        row = self.db.execute("SELECT body FROM programs WHERE h=?", (h,)).fetchone()
        if row:
            check(material(json.loads(row[0])) == raw, "stored material collision")
        else:
            body = canonical(p)
            check(len(body) <= 4096, "program storage bound")
            self.db.execute("INSERT INTO programs(h,body) VALUES(?,?)", (h, body))

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM programs").fetchone()[0]

    def append(self, phase, start, stop, values, costs):
        data = canonical(values)
        proof = key([phase, start, stop, sha(data), costs])
        self.db.execute(
            "INSERT INTO batches VALUES(?,?,?,?,?,?)",
            (phase, start, stop, data, canonical(costs), proof),
        )

    def batches(self, phase):
        cursor = self.db.execute(
            "SELECT start,stop,payload,costs,digest FROM batches WHERE phase=? ORDER BY start",
            (phase,),
        )
        end = 0
        for start, stop, data, costs, proof in cursor:
            costs = json.loads(costs)
            check(
                start == end
                and start < stop
                and key([phase, start, stop, sha(data), costs]) == proof,
                "damaged batch checkpoint",
            )
            end = stop
            yield start, stop, json.loads(data), costs, proof

    def prefix(self, phase, plan, progress):
        totals = Counter()
        chain = key(self.pins)
        end = 0
        for start, end, values, costs, proof in self.batches(phase):
            step = BATCH if phase == "election" else CHUNK
            check(end == min(start + step, plan) and len(values) == end - start, "batch geometry")
            if phase == "election":
                check([r["pair"] for r in values] == list(range(start, end)), "bank coverage")
            else:
                stored = self.db.execute(
                    "SELECT h,pass,traces,work,bill FROM programs JOIN verdicts USING(h) "
                    "WHERE id>? AND id<=? ORDER BY id",
                    (start, end),
                )
                check(values == [list(r) for r in stored], "verdict coverage")
            # The scientific seal is independent of timing and invocation boundaries.
            chain = key([chain, start, end, values])
            totals.update(costs)
            if start % (step * 100) == 0:
                progress("checking " + phase, end, plan)
        if phase == "validation":
            check(
                self.db.execute("SELECT count(*) FROM verdicts").fetchone()[0] == end,
                "uncommitted verdicts",
            )
        return end, chain, totals

    def bank(self, b):
        start = b // BATCH * BATCH
        row = self.db.execute(
            "SELECT stop,payload,costs,digest FROM batches WHERE phase='election' AND start=?",
            (start,),
        ).fetchone()
        check(row is not None, "missing pair")
        stop, data, costs, proof = row
        check(key(["election", start, stop, sha(data), json.loads(costs)]) == proof, "bank digest")
        return json.loads(data)[b - start]

    def outcomes(self, item):
        ids = sorted({h for bank in item["banks"] for h in bank["slots"]})
        data = self.db.execute(
            "SELECT * FROM verdicts WHERE h IN (" + ",".join("?" for _ in ids) + ")", ids
        )
        scores = {h: (ok, n, w, b) for h, ok, n, w, b in data}
        check(len(ids) == len(scores), "missing program verdict")
        return scores


def run(store, engine, source, progress, admit):
    """Stop only between transactions. Never open validation on a partial seal."""
    db = store.db
    n = source.n
    excluded = set(source.spec["starts"].values())
    start, _, _ = store.prefix("election", n, progress)
    seal = store.get("seal")
    if start < n:
        check(seal is None and not store.get("controls"), "premature validation")
        for first in range(start, n, BATCH):
            admit()
            now = perf_counter()
            ids = range(first, min(first + BATCH, n))
            with db:
                data, costs = election_batch(engine, source, first // BATCH, ids, store.register)
                costs["seconds"] = perf_counter() - now
                store.append("election", first, ids.stop, data, costs)
            release_material()
            progress("election", ids.stop, n)
    end, chain, elections = store.prefix("election", n, progress)
    count = store.count()
    check(
        end == n and elections["logical_traces"] == n * 128 * 24 and 0 < count <= n * 128,
        "election coverage",
    )
    binding = dict(chain=chain, pairs=n, programs=count, required_sha256=key(source.cases))
    with db:
        store.bind("seal", binding)
    check(store.get("seal") == binding, "seal persistence")

    if not store.get("controls"):
        admit()
        with db:
            store.bind("controls", dict(verify_controls(engine, source)))
    start, _, _ = store.prefix("validation", count, progress)
    for first in range(start, count, CHUNK):
        admit()
        now = perf_counter()
        end = min(first + CHUNK, count)
        candidates, keys = [], []
        for i, h, body in db.execute(
            "SELECT * FROM programs WHERE id>? AND id<=? ORDER BY id", (first, end)
        ):
            p = json.loads(body)
            check(i == first + 1 + len(keys) and sha(material(p)) == h, "content address")
            keys.append(h)
            if h not in excluded:
                candidates.append((h, p))
        check(len(keys) == end - first, "program table gap")
        passed, costs = classify(engine, candidates, source.cases)
        costs.update(eligible=len(candidates), seconds=perf_counter() - now)
        data = []
        for h in keys:
            ok, traces, work, bill = (False, 0, 0, 0) if h in excluded else passed[h]
            data.append([h, int(ok), traces, work, bill])
        with db:
            db.executemany("INSERT INTO verdicts VALUES(?,?,?,?,?)", data)
            store.append("validation", first, end, data, costs)
        release_material()
        progress("validation", end, count)

    end, proof, validation = store.prefix("validation", count, progress)
    check(end == count, "validation incomplete")
    with db:
        store.bind("validation", dict(chain=proof, seal=key(binding)))
    return dict(
        seal=binding,
        validation_sha256=proof,
        election=elections,
        validation=validation,
        controls=store.get("controls"),
    )
