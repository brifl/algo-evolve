"""Checkpoint 13. Reconstruct saved edits without tournaments, breeding or new inputs."""

from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
from struct import unpack_from
from subprocess import check_output

from checkpoint5_summary import canonical, check, read, sha
from checkpoint12_review import DIGEST, provenance
from dictionary_cases import Stream
from dictionary_engine import ROOT
from library_access import RESULTS, weight
from memory_cost import CELLS, LEDGER, MEASURED, challenge_cases, panels
from memory_run import assess, choices, commitment
from opportunity import STATE, TURN, fingerprint, founders, panel, rows
from opportunity_run import load_block, score
from replacement_plan import apply, material

REV = "aaaf07009bf57b3f56a0a8e466445c5d9a858bf7"
SITES = (8, 9)
Q0 = weight(5, 35, 11)


def verify(folder):
    src, root = folder.parent / "source", folder / "raw"
    check(
        check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip() == REV,
        "pinned checkout",
    )
    compact = read(RESULTS / "experiment.json")
    proof = compact["evidence"]
    seals, cases = provenance(folder, root, proof)
    identity = read(root / "identity.json")
    freeze = src / "configs/memory-cost-v1.json"
    inputs = read(root / "inputs.json")
    check(
        len(inputs) == 118
        and sha(canonical(inputs)) == proof["input_sha256"]
        and all(sha((src / k).read_bytes()) == h for k, h in inputs.items()),
        "pinned inputs",
    )
    spec = read(freeze)["manifest"]
    check(
        sha(freeze.read_bytes())
        == identity["freeze_sha256"]
        == sha((ROOT / "configs/memory-cost-v1.json").read_bytes())
        and spec == read(root / "manifest.json")
        and sha(canonical(spec)) == compact["manifest_sha256"]
        and spec["seed"] == MEASURED
        and spec["cells"] == list(map(list, CELLS))
        and spec["challenge_sha256"] == sha(canonical(challenge_cases(MEASURED)))
        and identity["binary_sha256"] == proof["binary_sha256"]
        and identity["launch"]["revision"] == REV,
        "manifest",
    )
    seal_hash = sha(canonical(seals))
    check(seal_hash == read(RESULTS / "audit.json")["seal_sha256"], "original seal")
    return (
        seals,
        cases,
        spec,
        dict(
            revision=REV,
            summary=DIGEST,
            inventory=proof["inventory"],
            inputs=proof["input_sha256"],
            manifest=sha(canonical(spec)),
            freeze=identity["freeze_sha256"],
            seal=seal_hash,
            tables={
                f: sha((RESULTS / f).read_bytes())
                for f in ("blocks.csv", "generations.csv", "audit.json", "experiment.json")
            },
        ),
    )


def reference(engine, p, counts):
    sites = engine.request("sites", program=p)
    check(counts == {k: len(v) for k, v in sites.items()}, "reference sites")
    return sites


def profile(engine, p, compare=False):
    probes = [dict(pos=i, port=j, replace=False) for i in SITES for j in (0, 2)]
    result = engine.request("edit_access", program=p, probes=probes)
    counts = result["counts"]
    defs = p["definitions"]
    k = sum(bool(n) for n in counts.values())
    n = counts["INSERT"]
    o = 10 + bool(defs)
    check(
        n == 20 + sum(len(d) + 1 for d in defs.values() if len(d) < 8) and 4 <= k <= 6,
        "eligible positions",
    )
    if compare:
        ref = reference(engine, p, counts)
        check(all([-1, i] in ref["INSERT"] for i in SITES), "insertion masks")
    for probe, child in zip(probes, result["probes"], strict=True):
        rebuilt = apply(p, [("INSERT", probe["pos"], ["IN", 4, probe["port"]])])
        check(
            material(child) == material(rebuilt)
            and [r[2] for r in child["main"] if r[0] == "JNZ"] == [12, 12],
            "branch rebasing",
        )
    # Policy P samples one of four IN ports uniformly after selecting a destination.
    for port in (0, 2):
        legal = sum(probe["port"] == port for probe in probes)
        check(Fraction(6 * legal, 7 * k * n * o * 8 * 4) == weight(k, n, o), "port weights")
    return (
        k,
        n,
        o,
        len(defs),
        sum(map(len, defs.values())),
        len(material(p)) - 4 - len(p["main"]) * 8,
    )


def fixtures(engine, p):
    # Include the VM limits even if the measured population never visits them.
    for defs in (
        {},
        {"0": [["ADD", 0, 1, 2]] * 8},
        {"0": [["CALL", 1, 0, 1, 2, 3], ["MUL", 3, 0, 2]], "1": [["LD", 0, 1], ["SLT", 0, 1, 0]]},
    ):
        profile(engine, dict(p, definitions=defs), True)


def example(engine, p, cases):
    # Recover the position from the fixed domain-4 stream. No selection or new child bank.
    audit = read(RESULTS / "reader-229.json")["choices"]["first"]
    variants = [p]
    for key in ("3", "1"):
        prev = deepcopy(variants[-1])
        del prev["definitions"][key]
        variants.append(prev)
    last = deepcopy(variants[-1])
    last["definitions"]["4"].append(["ADD", 0, 0, 1])
    variants.append(last)
    check(sha(material(last)) == audit["prior"], "recorded parent")
    logs = score(engine, variants, cases, 4, 7)
    check(all(log == logs[0] for log in logs), "unused definitions changed execution")
    out = []
    for v in variants:
        sites = engine.request("sites", program=v)
        stream = Stream(MEASURED, 229, 4, 39, 4)
        kinds = [
            name
            for name in ("REPLACE", "INSERT", "DELETE", "FACTOR", "INLINE", "DROP_DEF")
            if sites.get(name)
        ]
        check(
            stream.uniform(7) != 0 and len(kinds) == 5 and kinds[stream.uniform(5)] == "INSERT",
            "recorded draw",
        )
        n = len(sites["INSERT"])
        body, pos = sites["INSERT"][stream.uniform(n)]
        op = stream.uniform((10 if body == -1 else 6) + 1)
        if body == -1:
            check((op, stream.uniform(8), stream.uniform(4)) == (6, 4, 0), "operation row")
        else:
            check(op == 1, "library ADD")
        out.append(
            dict(
                N=n,
                body=body,
                pos=pos,
                row="IN 4,0" if body == -1 else "ADD",
                q=str(weight(5, n, 11)),
            )
        )
    check(
        out[-1]["pos"] == 9
        and sha(material(apply(last, [("INSERT", 9, ["IN", 4, 0])]))) == audit["sha256"],
        "example hit",
    )
    return dict(
        block=229,
        generation=4,
        destination=39,
        parents=out,
        shared_execution=assess(cases, logs[0]),
    )


def correction(engine, p, cases, original):
    i = p["main"].index(["IN", 4, 2])
    fields = engine.request("fields", program=p, pos=i)
    check(len(fields) == 2 and fields[1] == [0, 1, 3], "port alternatives")
    trial = engine.request("edit_access", program=p, probes=[dict(pos=i, port=0, replace=True)])
    sites = reference(engine, p, trial["counts"])
    check([-1, i] in sites["REPLACE"] and p["definitions"], "shortcut site")
    fixed = deepcopy(p)
    fixed["main"][i][-1] = 0
    check(material(fixed) == material(trial["probes"][0]), "field vs whole row")
    k = sum(bool(v) for v in sites.values())
    r = len(sites["REPLACE"])
    base = Fraction(6, 7 * k * r * 2)
    local = base / (len(fields) * len(fields[1]))
    full = base / (11 * 8 * 4)
    before, after = score(engine, [p, fixed], cases, 4, 7)
    a, b = assess(cases, before), assess(cases, after)
    check(
        before == original
        and (a["original"], a["confirmation"]) == (84, 48)
        and b["confirmed"]
        and all(x[:3] == y[:3] for x, y in zip(before, after, strict=True)),
        "shortcut intervention",
    )
    return fixed, dict(
        row=i,
        K=k,
        R=r,
        local=str(local),
        whole_row=str(full),
        q=str(local + full),
        before=a,
        edited_copy=b,
        edited_sha256=sha(material(fixed)),
    )


def reason(winner, loser):
    def service(r):
        return min(r[2:4]), sum(r[2:4]), r[4]

    if service(winner) != service(loser):
        return "service"
    if min(winner[2:4]) == 0:
        return "priority"
    for name, i in (("expense", 5), ("size", 6)):
        if winner[i] != loser[i]:
            return name
    return "priority"


def shortcut(engine, b, key, record, cases, original):
    first = record["first"]
    p = first["program"]
    fixed, meta = correction(engine, p, cases, original)
    tag = fingerprint(p)
    log = bytes.fromhex(record["history"])
    live = set()
    panels = []
    draws = []
    corrected = []
    for g in range(16):
        bank = rows(log, g)
        if g == first["g"]:
            live = {first["slot"]}
        check(live == {s for s, r in enumerate(bank) if r[0] == tag}, "unique continuous shortcut")
        if not live:
            continue
        # Same 12 selection cases for the shortcut and the edited copy, with no births.
        cases_g = panel(MEASURED, b, g, False)
        pair = engine.evaluate([dict(id=b, panel=cases_g, programs=[p, fixed])], policy="P")[
            "worlds"
        ][0]
        rec = bank[min(live)]
        check(pair[0]["rank"][:3] == [min(rec[2:4]), sum(rec[2:4]), rec[4]], "selection scores")
        zero = any(
            c["ports"][0][2] and c["ports"][1][2] == 0 and c["ports"][0][1] == c["ports"][1][1]
            for c in cases_g
        )
        gap = pair[1]["rank"][1] - pair[0]["rank"][1]
        check(zero == (gap > 0), "zero-update exposure")
        info = dict(
            g=g,
            copies=len(live),
            exposed=zero,
            correct=pair[0]["rank"][1],
            edited=pair[1]["rank"][1],
            proposals=0,
        )
        panels.append(info)
        if g == 15:
            break
        elite = bank[0][10]
        info["elite"] = "held" if elite in live else reason(bank[elite], rec)
        losses = Counter()
        unchanged = set()
        for s, r in enumerate(bank):
            if s and r[10] not in live and live.intersection(r[11:13]):
                losses[reason(bank[r[10]], rec)] += 1
            if r[10] not in live:
                continue
            if r[13] & 32:
                unchanged.add(s)
            if not s:
                continue
            draws.append([g, s])
            info["proposals"] += 1
            if r[1] == fingerprint(fixed):
                check(r[14:20] == (1, 0xFFFFFFFF, meta["row"], 1030, 0, 0), "correction receipt")
                corrected.append([g, s, "field" if r[13] & 8 else "row"])
        info.update(tournament_losses=losses, transmitted=len(unchanged))
        live = unchanged
    return dict(
        block=b,
        cell=key,
        original=first["sha256"],
        birth=[first["g"], first["slot"]],
        **meta,
        panels=panels,
        draws=draws,
        corrections=corrected,
        C=len(draws),
        S=float(len(draws) * Fraction(meta["q"])),
    )


def direct_edge(r):
    kind, body, pos, word, port, result = r[14:20]
    if (kind, body, word) == (2, 0xFFFFFFFF, 1030) and pos in SITES and port in (0, 2):
        check(result == 0, "rejected direct insertion")
        return "operation" if port == 0 else "payload"
    return ""


def lost(history, ledger, out):
    """Partition the 14 x 63 destinations. Read masks only after byte replay verified them."""
    for g in range(1, 15):
        (main,) = unpack_from("<Q", ledger, g * LEDGER - 8)
        family = STATE.unpack_from(history, g * TURN - STATE.size)[1]
        if g == 1:
            opening = main
        if not main:
            why = (
                "lost_opening" if not opening else "only_changed_main" if family else "family_gone"
            )
            out[why] += 63
            continue
        bank = rows(history, g)
        for edge in bank[1:]:
            parent, left, right = edge[10:13]
            if main >> parent & 1:
                out["selected"] += 1
            elif not (main & ((1 << left) | (1 << right))):
                out["absent_from_pair"] += 1
            else:
                other = right if left == parent else left
                out[reason(bank[parent], bank[other])] += 1


def extract(engine, folder):
    root = folder / "raw"
    seals, cases, spec, binding = verify(folder)
    bank = founders()
    start = bank["14/start"]
    slt = bank["14/consumer_only"]
    check(not any(r[0] == "CALL" for r in slt["main"]), "main depends on library")
    fixtures(engine, slt)
    audit = dict(binding=binding, draw=example(engine, slt, cases))
    near = read(RESULTS / "audit.json")["first_materials"]
    selected = {
        (v["block"], key): h
        for h, v in near.items()
        if (v["original"], v["confirmation"]) == (84, 48)
        for key in v["cells"]
    }
    counts = Counter()
    losses = defaultdict(Counter)
    profiles = {}
    opportunities = {}
    hits = {}
    shortcuts = []
    for b, seal in enumerate(seals):
        check(sha(canonical(panels(MEASURED, b))) == spec["panel_sha256"][b], "selection panel")
        records = load_block(root, "selection", b)
        check(commitment(records) == seal, "block seal")
        for cell, rec in zip(CELLS, records, strict=True):
            name, t, s = cell
            key = "/".join(cell)
            check(sha(bytes.fromhex(rec["history"])) == rec["digest"], "history hash")
            mask = int(s[0] == "W") + 2 * int(s[1] == "W")
            check(
                sha(
                    canonical(
                        [
                            rec["digest"],
                            sha(bytes.fromhex(rec["ledger"])),
                            mask,
                            b,
                            fingerprint(bank["14/pair"]),
                            MEASURED,
                            16,
                        ]
                    )
                )
                == rec["checkpoint"],
                "ledger binding",
            )
            args = {} if name == "start" else dict(marked=bank["14/" + name])
            reply = engine.request("replay_edits", record=rec, start=start, **args)
            counts.update({k: reply[k] for k in ("verified_materials", "rejected")})
            counts["worlds"] += 1
            if name != "consumer_only":
                continue
            proposals = opportunities[b, t, s] = []
            history = bytes.fromhex(rec["history"])
            lost(history, bytes.fromhex(rec["ledger"]), losses[t + "/" + s])
            for g, d, exact, p in reply["parents"]:
                check(
                    canonical(p["main"]) == canonical(slt["main"]) and 0 <= g < 15 and 1 <= d < 64,
                    "parent",
                )
                raw = material(p)
                if raw not in profiles:
                    sample = len(profiles) % 97 == 0
                    profiles[raw] = profile(engine, p, sample)
                    counts["reference_samples"] += sample
                r = rows(history, g)[d]
                check(r[10] < 64 and rows(history, g)[r[10]][0] == fingerprint(p), "parent receipt")
                hit = direct_edge(r)
                proposals.append((g, d, exact, profiles[raw], hit))
                if hit:
                    child = apply(p, [("INSERT", r[16], ["IN", 4, r[18]])])
                    check(fingerprint(child) == r[1], "direct child")
                    h = sha(material(child))
                    event = hits.setdefault(
                        (b, g, d, h),
                        dict(
                            block=b,
                            g=g,
                            destination=d,
                            kind=hit,
                            row=r[16],
                            parent=sha(raw),
                            child=h,
                            cells=[],
                            sealed=[],
                        ),
                    )
                    event["cells"].append(key)
                    for kind in ("first", "final"):
                        if rec.get(kind, {}).get("sha256") == h:
                            event["sealed"].append([key, kind])
            if (b, key) in selected:
                check(rec["first"]["sha256"] == selected[b, key], "shortcut identity")
                ix = next(
                    i
                    for i, c in enumerate(choices(records))
                    if c["cell"] == key and c["kind"] == "first"
                )
                original = load_block(root, "challenge", b)["original"][ix]
                shortcuts.append(shortcut(engine, b, key, rec, cases, original))
    check(
        len(shortcuts) == len(selected) == 6
        and counts["worlds"] == 12288
        and counts["rejected"] == 38611,
        "archive coverage",
    )
    check(Q0 == weight(*profiles[material(slt)][:3]), "original weight")
    audit.update(
        counts=counts,
        distinct_parents=len(profiles),
        direct_events=list(hits.values()),
        destinations=losses,
    )
    return opportunities, audit, shortcuts
