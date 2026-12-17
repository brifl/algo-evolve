"""Ordered, transactional discovery windows. A snapshot is always an unscored bank."""

from collections import Counter
from hashlib import sha256
import json
import sqlite3
from time import perf_counter
import zlib

from bank_store import release_material
import channel_memory as cm
from checkpoint5_summary import canonical, check, sha
from history_store import decode
from opportunity import ROW, TURN
from replacement_plan import material

WINDOW = 16
STRIDE = 64
LEDGER = 3592


def bank_bytes(programs):
    check(len(programs) == 64, "population")
    data = canonical([material(p).hex() for p in programs])
    release_material()
    return data


def programs(data):
    out = [decode(bytes.fromhex(v)) for v in json.loads(data)]
    check(bank_bytes(out) == data, "bank round trip")
    return out


def window(engine, seed, base, worlds, slice_work=64):
    n = len(worlds[0]["panels"])
    response = engine.request(
        "window", seed=seed, base=base, rounds=n, slice=slice_work, worlds=worlds
    )
    for src, out in zip(worlds, response["worlds"], strict=True):
        check((src["id"], src["arm"]) == (out["id"], out["arm"]), "island identity")
        for k, size in (("history", TURN), ("ledger", LEDGER), ("parents", 64)):
            raw = out[k] = bytes.fromhex(out[k])
            check(len(raw) == size * n, "window length")
        edges = out["parents"]
        check(
            all(v < 128 for v in edges)
            and sum(v >= 64 for v in edges) == out["changed"]
            and all(v < 64 for v in edges[::64]),
            "parent edges",
        )
    return response


class Archive:
    def __init__(self, path, readonly=False):
        if readonly:
            self.db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
            return
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;
        PRAGMA cache_size=-65536;
        CREATE TABLE IF NOT EXISTS evidence(
          kind TEXT,id TEXT,value BLOB,proof TEXT,PRIMARY KEY(kind,id));
        CREATE TABLE IF NOT EXISTS turns(
          island INTEGER,g INTEGER,prior TEXT,after TEXT,log BLOB,edges BLOB,cost BLOB,proof TEXT,
          PRIMARY KEY(island,g));
        CREATE INDEX IF NOT EXISTS turn_order ON turns(g,island);
        CREATE TABLE IF NOT EXISTS banks(
          island INTEGER,g INTEGER,body BLOB,PRIMARY KEY(island,g));
        CREATE TABLE IF NOT EXISTS cache(
          pool TEXT,h TEXT,raw BLOB,result BLOB,proof TEXT,PRIMARY KEY(pool,h));
        """)

    def get(self, kind, i=0):
        row = self.db.execute(
            "SELECT value,proof FROM evidence WHERE kind=? AND id=?", (kind, str(i))
        ).fetchone()
        if row is None:
            return None
        value, proof = row
        check(sha(value) == proof, "damaged " + kind)
        return json.loads(zlib.decompress(value))

    def put(self, kind, obj, i=0):
        data = zlib.compress(canonical(obj), 1)
        self.db.execute("INSERT INTO evidence VALUES(?,?,?,?)", (kind, str(i), data, sha(data)))

    def bind(self, kind, obj, i=0):
        if self.get(kind, i) is None:
            with self.db:
                self.put(kind, obj, i)
        check(self.get(kind, i) == obj, "changed " + kind)

    def bank(self, island, g):
        row = self.db.execute(
            "SELECT body FROM banks WHERE island=? AND g=?", (island, g)
        ).fetchone()
        check(row is not None, "missing bank")
        return zlib.decompress(row[0])

    def founders(self, engine, pins):
        if self.get("origins") is not None:
            return
        origins = []
        with self.db:
            for pair in range(pins["pairs"]):
                data = bank_bytes(engine.founders(pins["seed"], pair, 64))
                origins.append(sha(data))
                for arm in range(2):
                    self.db.execute(
                        "INSERT INTO banks VALUES(?,?,?)",
                        (2 * pair + arm, 0, zlib.compress(data, 1)),
                    )
            self.put("origins", origins)

    def record(self, i, g, before, out):
        after = bank_bytes(out.pop("programs"))
        log = zlib.compress(out.pop("history") + out.pop("ledger"), 1)
        edges = out.pop("parents")
        cost = canonical(out)
        a, b = sha(before), sha(after)
        proof = cm.key([i, g, a, b, sha(log), sha(edges), sha(cost)])
        self.db.execute(
            "INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)", (i, g, a, b, log, edges, cost, proof)
        )
        self.db.execute("INSERT INTO banks VALUES(?,?,?)", (i, g + WINDOW, zlib.compress(after, 1)))
        # Keep all observation anchors plus the two latest restart banks.
        if (g - WINDOW) % STRIDE:
            self.db.execute("DELETE FROM banks WHERE island=? AND g=?", (i, g - WINDOW))
        return proof

    def verify(self, pins, progress):
        origins = self.get("origins")
        n = pins["pairs"] * 2
        check(len(set(origins)) == len(origins) == n // 2, "founders or duplicate origin")
        hashes = [origins[i // 2] for i in range(n)]
        for i in range(n):
            check(sha(self.bank(i, 0)) == hashes[i], "founder bytes")
        ends = [0] * n
        totals = Counter()
        chain = sha256(canonical([pins, origins]))
        count = 0
        for i, g, a, b, log, edges, cost, proof in self.db.execute(
            "SELECT * FROM turns ORDER BY g,island"
        ):
            check(
                (i, g) == (count % n, count // n * WINDOW)
                and g < pins["rounds"]
                and hashes[i] == a
                and proof == cm.key([i, g, a, b, sha(log), sha(edges), sha(cost)]),
                "damaged window or cursor",
            )
            hashes[i] = b
            ends[i] = g + WINDOW
            if not ends[i] % STRIDE:
                check(sha(self.bank(i, ends[i])) == b, "observation anchor")
            totals.update({k: v for k, v in json.loads(cost).items() if k not in ("id", "arm")})
            chain.update(bytes.fromhex(proof))
            count += 1
            if count % 32 == 0:
                progress("checking", count * WINDOW, n * pins["rounds"])
        for i, g in enumerate(ends):
            check(sha(self.bank(i, g)) == hashes[i], "restart bytes")
            if g:
                a = self.db.execute(
                    "SELECT prior FROM turns WHERE island=? AND g=?", (i, g - WINDOW)
                ).fetchone()[0]
                check(sha(self.bank(i, g - WINDOW)) == a, "previous snapshot")
        cursor = self.get("cursor")
        check(
            (cursor is None and not count)
            or cursor == dict(windows=count, root=chain.hexdigest(), totals=dict(totals)),
            "incomplete prefix",
        )
        if count:
            restart = self.get("restart")
            check(
                restart and restart["windows"] == count and restart["next_generation"] == ends,
                "island resume positions",
            )
        return count, chain, totals

    def observations(self, i, rounds):
        return [
            [bytes.fromhex(v) for v in json.loads(self.bank(i, g))]
            for g in range(0, rounds + 1, STRIDE)
        ]

    def edges(self, i):
        return b"".join(
            r[0] for r in self.db.execute("SELECT edges FROM turns WHERE island=? ORDER BY g", (i,))
        )

    def records(self, i, slots, totals=None):
        records = bytearray()
        for g, log in self.db.execute(
            "SELECT g,log FROM turns WHERE island=? AND g<? ORDER BY g", (i, len(slots) - 1)
        ):
            raw = zlib.decompress(log)
            for j in range(WINDOW):
                if totals is not None:
                    # Rank and expense belong to the scored parent, not the destination.
                    src = ROW.unpack_from(raw, j * TURN + slots[g + j] * ROW.size)
                    totals.update(
                        selection_work=src[8], selection_bill=src[9], adjusted_expense=src[5]
                    )
                pos = j * TURN + slots[g + j + 1] * ROW.size
                r = raw[pos : pos + ROW.size]
                check(ROW.unpack(r)[10] == slots[g + j], "lineage parent")
                records.extend(r)
        check(len(records) == (len(slots) - 1) * ROW.size, "path coverage")
        return records.hex()


def search(store, engine, pins, seals, width, progress, admit, profile, elapsed=lambda: 0):
    n = 2 * pins["pairs"]
    rounds = pins["rounds"]
    start = perf_counter()
    store.founders(engine, pins)
    count, chain, totals = store.verify(pins, progress)
    profile["prefix_s"] += perf_counter() - start
    check(1 <= width <= 8 and cm.key(seals) == pins["schedules"], "schedule pins")
    while count * WINDOW < n * rounds:
        admit()
        start = perf_counter()
        g = count // n * WINDOW
        islands = range(count % n, min(n, count % n + width))
        before = [store.bank(i, g) for i in islands]
        worlds = []
        for i, bank in zip(islands, before, strict=True):
            p = [cm.panel(pins["seed"], i // 2, i % 2, g + j) for j in range(WINDOW)]
            off = g // WINDOW * 64
            check(cm.panel_hash(p).hex() == seals[str(i)][off : off + 64], "training schedule")
            worlds.append(dict(id=i // 2, arm=i % 2, programs=programs(bank), panels=p))
        profile["prepare_s"] += perf_counter() - start
        start = perf_counter()
        reply = window(engine, pins["seed"], g, worlds)
        profile["window_s"] += perf_counter() - start
        profile["genetic_check_s"] += reply["verify_ns"] / 1e9
        start = perf_counter()
        with store.db:
            for i, bank, out in zip(islands, before, reply["worlds"], strict=True):
                proof = store.record(i, g, bank, out)
                chain.update(bytes.fromhex(proof))
                totals.update({k: v for k, v in out.items() if k not in ("id", "arm")})
                count += 1
            store.db.execute("DELETE FROM evidence WHERE kind='cursor'")
            store.put("cursor", dict(windows=count, root=chain.hexdigest(), totals=dict(totals)))
            store.db.execute("DELETE FROM evidence WHERE kind='restart'")
            store.put(
                "restart",
                dict(
                    elapsed_s=elapsed(),
                    windows=count,
                    next_generation=[WINDOW * (count // n + (i < count % n)) for i in range(n)],
                ),
            )
        profile["commit_s"] += perf_counter() - start
        progress("search", count * WINDOW, n * rounds)
    check(count * WINDOW == n * rounds, "search coverage")
    slots = count * WINDOW * 64
    totals.update(
        island_rounds=count * WINDOW,
        selection_slots=slots,
        selection_traces=12 * slots,
        scheduled_queries=48 * slots,
        nonelite_proposals=slots - count * WINDOW,
        sampled_slots=n * (rounds // STRIDE + 1) * 64,
    )
    totals["copies"] = totals["nonelite_proposals"] - totals["changed"] - totals["rejected"]
    if not pins["engineering"]:
        check(
            all(totals[k] == v for k, v in cm.DESIGN["checks"].items() if not k.startswith("max_")),
            "fixed effort",
        )
    store.bind("search", dict(root=chain.hexdigest(), totals=dict(totals)))
