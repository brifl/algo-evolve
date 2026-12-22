"""Ordered, transactional discovery windows. A snapshot is always an unscored bank."""

from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from time import perf_counter
import zlib

from bank_store import release_material
import channel_memory as cm
from checkpoint5_summary import canonical, check, sha
from engine_pool import MAX_WORKERS, ordered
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


def window(engine, seed, base, worlds, slice_work=64, *, version=1, spacing=False, selection=None):
    n = len(worlds[0]["panels"])
    response = engine.request(
        "window",
        seed=seed,
        base=base,
        rounds=n,
        slice=slice_work,
        worlds=worlds,
        channel_version=version,
        spacing=spacing,
        **({"selection": selection} if selection is not None else {}),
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


def pack(i, g, before, out):
    after = bank_bytes(out.pop("programs"))
    log = zlib.compress(out.pop("history") + out.pop("ledger"), 1)
    edges = out.pop("parents")
    cost = canonical(out)
    a, b = sha(before), sha(after)
    proof = cm.key([i, g, a, b, sha(log), sha(edges), sha(cost)])
    return (i, g, a, b, log, edges, cost, proof), zlib.compress(after, 1)


def task_for(version, design=None):
    if version == 1:
        return cm
    if version == 3:
        import association

        if design == association.KEY:
            return association
        from association_selection import policy_for

        return policy_for(design)
    check(version == 2, "unknown discovery version")
    import zero_write

    if design is None or design == zero_write.KEY:
        return zero_write
    import zero_spacing

    check(design == zero_spacing.KEY, "unknown discovery design")
    return zero_spacing


def evaluate(engine, batch):
    seed, g, inputs, version, design = batch
    task = task_for(version, design)
    start = perf_counter()
    worlds = []
    for i, bank, seal in inputs:
        p = [task.panel(seed, i // 2, i % 2, g + j) for j in range(WINDOW)]
        check(getattr(task, "panel_hash", cm.panel_hash)(p).hex() == seal, "training schedule")
        worlds.append(dict(id=i // 2, arm=i % 2, programs=programs(bank), panels=p))
    ready = perf_counter()
    reply = window(
        engine,
        seed,
        g,
        worlds,
        version=version,
        spacing="ordering" in task.DESIGN,
        selection=getattr(task, "selection", None),
    )
    returned = perf_counter()
    rows = [
        pack(i, g, bank, out) for (i, bank, _), out in zip(inputs, reply["worlds"], strict=True)
    ]
    return rows, dict(
        prepare_s=ready - start,
        window_s=returned - ready,
        genetic_check_s=reply["verify_ns"] / 1e9,
        pack_s=perf_counter() - returned,
    )


class Archive:
    accounting_s = None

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
                if pins.get("channel_version") == 3:
                    task_for(3, pins["design"]).check_founders(data)
                origins.append(sha(data))
                for arm in range(2):
                    self.db.execute(
                        "INSERT INTO banks VALUES(?,?,?)",
                        (2 * pair + arm, 0, zlib.compress(data, 1)),
                    )
            self.put("origins", origins)

    def record(self, row, bank):
        i, g = row[:2]
        self.db.execute("INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)", row)
        self.db.execute("INSERT INTO banks VALUES(?,?,?)", (i, g + WINDOW, bank))
        # Keep all observation anchors plus the two latest restart banks.
        if (g - WINDOW) % STRIDE:
            self.db.execute("DELETE FROM banks WHERE island=? AND g=?", (i, g - WINDOW))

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

    def path_records(self, island, slots_hex):
        """Return VM input and its receipt together for one nominated slot path."""
        slots = bytes.fromhex(slots_hex)
        records = bytearray()
        cost = Counter()
        for g, log in self.db.execute(
            "SELECT g,log FROM turns WHERE island=? AND g<? ORDER BY g", (island, len(slots) - 1)
        ):
            raw = zlib.decompress(log)
            for j in range(WINDOW):
                # The parent row pays for selection. The destination row carries the edit.
                parent, destination = slots[g + j], slots[g + j + 1]
                scored = ROW.unpack_from(raw, j * TURN + parent * ROW.size)
                cost.update(
                    selection_work=scored[8], selection_bill=scored[9], adjusted_expense=scored[5]
                )
                pos = j * TURN + destination * ROW.size
                edit = raw[pos : pos + ROW.size]
                check(ROW.unpack(edit)[10] == parent, "lineage parent")
                records.extend(edit)
        check(len(records) == (len(slots) - 1) * ROW.size, "path coverage")
        return records.hex(), dict(
            edges=len(records) // ROW.size, path_cost=dict(cost), records_sha256=sha(records)
        )


def search(
    store,
    engine,
    pins,
    seals,
    width,
    progress,
    admit,
    profile,
    elapsed=lambda: 0,
    *,
    workers=1,
    timing_sink=None,
):
    n = 2 * pins["pairs"]
    rounds = pins["rounds"]
    version = pins.get("channel_version", 1)
    task = task_for(version, pins["design"])
    check(pins["design"] == task.KEY, "wrong discovery adapter")
    check(pins.get("selection") == getattr(task, "selection", None), "selection policy")
    if hasattr(task, "selection"):
        check(store.get("freeze")["science"] == pins, "cross-policy restart")
        task.validate(pins)
    # No more than one batch per island in flight, even on a partially filled
    # final batch or when resuming in the middle of a generation.
    check(
        1 <= width <= 8 and 1 <= workers <= min(MAX_WORKERS, max(1, n // width)),
        "independent batch capacity",
    )
    check(cm.key(seals) == pins["schedules"], "schedule pins")
    start = perf_counter()
    store.founders(engine, pins)
    if hasattr(task, "selection"):
        task.validate_origins(pins, store.get("origins"))
    count, chain, totals = store.verify(pins, progress)
    profile["prefix_s"] += perf_counter() - start

    def batches():
        issued = count
        while issued * WINDOW < n * rounds:
            admit()
            start = perf_counter()
            g = issued // n * WINDOW
            islands = range(issued % n, min(n, issued % n + width))
            check(issued + len(islands) <= count + n, "uncommitted predecessor")
            off = g // WINDOW * 64
            inputs = [(i, store.bank(i, g), seals[str(i)][off : off + 64]) for i in islands]
            profile["read_s"] += perf_counter() - start
            issued += len(inputs)
            yield pins["seed"], g, inputs, version, pins["design"]

    with closing(ordered(engine, evaluate, batches(), workers)) as results:
        for rows, timing in results:
            admit()
            profile.update(timing)
            start = perf_counter()
            with store.db:
                check(len(rows) == min(width, n - count % n), "batch length")
                for row, bank in rows:
                    check(row[:2] == (count % n, count // n * WINDOW), "batch order")
                    store.record(row, bank)
                    chain.update(bytes.fromhex(row[-1]))
                    totals.update(
                        {k: v for k, v in json.loads(row[-2]).items() if k not in ("id", "arm")}
                    )
                    count += 1
                store.db.execute("DELETE FROM evidence WHERE kind='cursor'")
                store.put(
                    "cursor", dict(windows=count, root=chain.hexdigest(), totals=dict(totals))
                )
                store.db.execute("DELETE FROM evidence WHERE kind='restart'")
                store.put(
                    "restart",
                    dict(
                        elapsed_s=elapsed(),
                        windows=count,
                        next_generation=[WINDOW * (count // n + (i < count % n)) for i in range(n)],
                    ),
                )
            commit = perf_counter() - start
            profile["commit_s"] += commit
            if timing_sink is not None:
                timing_sink(dict(**timing, commit_s=commit))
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
            all(
                totals[k] == v for k, v in task.DESIGN["checks"].items() if not k.startswith("max_")
            ),
            "fixed effort",
        )
    store.bind("search", dict(root=chain.hexdigest(), totals=dict(totals)))
