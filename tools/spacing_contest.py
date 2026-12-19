"""Checkpoint 28 — Controlled Research. Read the tournament that produced birth 2928."""

from contextlib import closing
from pathlib import Path
import zlib

from checkpoint5_summary import check, read, sha
from dictionary_cases import Stream
from dictionary_engine import ROOT
from discovery import destination
from discovery_store import Archive, LEDGER, WINDOW
from opportunity import ROW, TURN, rank, rows
from paired_results import digest
from spacing_ancestry import ISLAND, START, STUDY, TITLE
import spacing_review as sr
import zero_spacing as z

G = 2927
FIRST = G // WINDOW * WINDOW
EVENT = G - START
EXPECTED = read(ROOT / "docs/results/checkpoint-28/operator.json")


def verify(bank, g, seed, pair):
    # A destination records its incoming parent. Its own score belongs to the pre-birth bank.
    ranks = list(map(rank, bank))
    check(sorted(r[7] for r in bank) == list(range(64)), "priority permutation")
    check(bank[0][10] == min(range(64), key=ranks.__getitem__), "elite")
    draws = {}
    for slot, r in enumerate(bank[1:], 1):
        rng = Stream(seed, pair, g, slot, 3)
        draw = tuple(rng.uniform(64) for _ in range(4))
        first = min(draw[:2], key=ranks.__getitem__)
        check(draw[:2] == r[11:13] and r[21] == 4
              and r[27] == (draw[2] | draw[3] << 6 | first << 12)
              and r[10] == min(draw, key=ranks.__getitem__), "four-way result")
        draws[slot] = draw
    return draws


def contest(bank, package, seed):
    draws = verify(bank, G, seed, ISLAND // 2)
    slots = bytes.fromhex(package["choice"]["slots"])
    path = list(ROW.iter_unpack(bytes.fromhex(package["records"])))
    parent, child = slots[EVENT:EVENT+2]
    check(path[EVENT] == bank[child] and path[EVENT][10] == parent
          and path[EVENT-1][1] == bank[parent][0] and child in draws, "different path")
    draw = draws[child]
    flat = path[2925 - START - 1][1]
    peers = [i for i, r in enumerate(bank) if r[0] == flat]
    winners = [s for s in draws if bank[s][10] == parent]
    quality = rank(bank[parent])[:-1]
    better = sum(rank(r)[:-1] < quality for r in bank)
    tied = sum(rank(r)[:-1] == quality for r in bank)
    priority = sum(rank(r) < rank(bank[parent]) for r in bank)
    return dict(
        parent=parent, child=child, draw=list(draw), flat_slots=peers,
        better=better, tied=tied, ordinal=priority + 1,
        appearances=sum(parent in d for d in draws.values()), winners=winners,
        changes=sum(not (bank[s][13] & 32) for s in winners),
        same_score=sum(rank(bank[s])[:-1] == quality for s in set(draw) - {parent}),
        rivals=[(s, *bank[s][2:8]) for s in draw],
    )


def snapshot(store, package, *, seed):
    row = store.db.execute("SELECT * FROM turns WHERE island=? AND g=?", (ISLAND, FIRST)).fetchone()
    check(row is not None, "missing window")
    i, g, before, after, log, edges, cost, proof = row
    check(proof == z.cm.key([i, g, before, after, sha(log), sha(edges), sha(cost)]), "window hash")
    raw = zlib.decompress(log)
    check(len(raw) == WINDOW * (TURN + LEDGER), "window length")
    return contest(rows(raw, G - FIRST), package, seed)


def brief(r):
    lines = [
        f"# {TITLE} · Island {ISLAND}, selection at {G}",
        f"Parent slot {r['parent']} → child {r['child']}. Draw {r['draw']}. "
        f"Matches reconstructed draw {r['child'] == 59 and r['draw'] == [36, 33, 25, 26]}.",
        "Slot | nonzero hits | zero hits | completed | expense | bytes | priority",
        *[" | ".join(map(str, row)) for row in r["rivals"]],
        f"Bank of 64 · strictly better {r['better']}, tied including parent {r['tied']}, "
        f"rank including priority {r['ordinal']}. Other tied slots in this draw {r['same_score']}.",
        f"Exact slot appeared in {r['appearances']}/63 nonelite tournaments, "
        f"won {len(r['winners'])}, produced {r['changes']} changes.",
        f"Slots matching flat 2925 fingerprint {r['flat_slots']}.",
    ]
    return "\n".join(lines)


def main():
    path = Path.home() / "cp28-review/analysis.json"
    check(digest(path) == EXPECTED["analysis_sha256"], "expected original 307 analysis")
    data = read(path)
    check(data["study"] == STUDY and data["store_sha256"] == sr.ARCHIVE
          and data["revision"] == EXPECTED["reader"] and data["island"] == ISLAND,
          "unexpected analysis")
    db = destination("campaign", "desktop", z) / "data/history.sqlite"
    check(not any(db.parent.glob("history.sqlite-*")), "expected a sealed archive")
    store = Archive(db, readonly=True)
    with closing(store.db):
        pins = store.get("freeze")
        check(pins["revision"] == sr.SOURCE and pins["science"]["design"] == z.KEY
              and pins["science"]["seed"] == z.SEEDS["search"], "wrong archive")
        print(brief(snapshot(store, data["package"], seed=pins["science"]["seed"])))


if __name__ == "__main__":
    main()
