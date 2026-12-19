"""Checkpoint 26 — Algorithm Discovery. Inspect archived nominations without a VM."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

import campaign
from checkpoint5_summary import canonical, check, read, sha
from discovery import current, destination
import discovery_eval as ev
import discovery_lineage as dl
from discovery_store import Archive, STRIDE
from paired_results import digest
from replacement_plan import material
import zero_eval as ze
import zero_lineage as zl
import zero_review as review
import zero_spacing as z

SOURCE = "31739266caa92d1bea81aa84eee37910bbd49761"
ARCHIVE = "00ba653f6a28836c62f9d9a87208290d32ae854371fd377e80afda35e0ba1cab"
POOLS = ("confirmation", "transfer")


def endpoints(banks, flags, edges, choice):
    """Separate population availability, descent from this slot and byte identity."""
    passing = [s for s, bits in enumerate(flags[-1]) if zl.serves(bits, zl.FULL)]
    birth = choice["age"] * STRIDE
    slot = choice["slot"]
    first = banks[choice["age"]][slot]
    ages = [j for j, bank in enumerate(flags) if any(zl.serves(v, zl.FULL) for v in bank)]
    check(choice["age"] in ages, "missing first ABC")
    return dict(
        sampled_banks=[j * STRIDE for j in ages],
        final_pass=len(passing),
        final_descended=sum(
            dl.path(edges, len(banks) - 1, s)[birth] == slot for s in passing
        ),
        final_identical=sum(banks[-1][s] == first for s in passing),
    )


def inspect(store, entry, rounds, diagnostic):
    i = entry["island"]
    data = review.detail(entry, store, rounds)
    banks = store.observations(i, rounds)
    plan, flags, screen = zl.screen_plan(store, i, banks)
    check(plan == store.get("choice", i), "nomination mismatch")
    edges = store.edges(i)
    data["transitions"] = z.transitions(i // 2, i % 2, flags, edges)
    check(data["transitions"] == entry["transitions"], "interval mismatch")
    # Recheck every selected endpoint against the archived screen, holdouts and interventions.
    c, t = dl.requested(banks, plan)
    confirmed = ev.lookup(store, "confirmation", c, version=2)
    shifted = ev.lookup(store, "transfer", t, version=2)
    receipts = store.get("replay", i)
    for role, item in plan.items():
        lead = zl.lead(role, item, banks, receipts[role], confirmed, shifted, screen, diagnostic)
        check(canonical(lead) == canonical(entry["leads"][role]), "changed lead")
    for role, name in ((zl.PARTIAL, "AB"), (zl.FULL, "ABC")):
        counts = [sum(zl.serves(bits, role) for bits in bank) for bank in flags]
        data[name + "_slots"] = counts
    if zl.FULL in plan:
        item = plan[zl.FULL]
        age = item["age"]
        data["prior"] = dict(**review.sampled(banks, item, age - 1), bits=item["bits"][-2])
        data["retention"] = endpoints(banks, flags, edges, item)
        data["preceding_interval"] = (
            "mixed" if i % 2 else ("ordinary", "zero")[z.coordinate(i // 2, 0, (age - 1) * STRIDE)[1]]
        )
    return data


def terminal_pass(lead):
    # Terminal slot 0 has independent checks, but no founder exclusion or extra boundary bank.
    return all(lead[k + "_flags"][1] == 7 for k in POOLS) and all(
        lead["probes"][t][key] for t in "BC" for key in ("state", "operation")
    )


def collect(store, study, pins):
    science = pins["science"]
    entries = study["catalog"]
    pairs = science["pairs"]
    origins = store.get("origins")
    check(
        store.get("freeze") == pins and store.get("search") == study["search"]
        and store.get("nominations") == study["nominations"]
        and store.get("controls") == study["controls"]
        and len(set(origins)) == len(origins) == pairs
        and len(entries) == 2 * pairs
        and all((v["pair"], v["island"], v["arm"], v["origin"])
                == (i // 2, i, z.ARMS[i % 2], origins[i // 2]) for i, v in enumerate(entries)),
        "archive and report disagree",
    )
    pools = store.get("pools")
    check({k: z.cm.key(v) for k, v in pools.items()} == science["pools"], "assessment inputs")
    for role in zl.CLAIMS:
        ok = [v["leads"].get(role, {}).get("verified", False) for v in entries]
        check(dl.table(ok[::2], ok[1::2]) == study["contrasts"][role], "paired counts")
    selected = [
        inspect(store, v, science["rounds"], pools["diagnostic"])
        for v in entries if len(v["leads"]) > 1 or any(v["lucky"].values())
    ]
    direct = study["controls"]["direct_index"]
    code = ze.control_programs()["direct_index"]
    check(sha(material(code)) == direct["sha256"], "direct control changed")
    reference = dict(program=code, bytes=direct["bytes"], sha256=direct["sha256"])
    for name in POOLS:
        reference[name] = review.service(direct[name])
    outcomes = {}
    for a, arm in enumerate(z.ARMS):
        cohort = study["cohorts"][arm]
        outcomes[arm] = dict(
            initial_AB=cohort[0][zl.PARTIAL + "_islands"],
            final_AB=cohort[-1][zl.PARTIAL + "_islands"],
            final_ABC=cohort[-1][zl.FULL + "_islands"],
            terminal_pass=[v["island"] for v in entries[a::2] if terminal_pass(v["leads"][zl.TERMINAL])],
        )
        for goal, key in (("AB", zl.PARTIAL), ("ABC", zl.FULL)):
            for j, bank in enumerate(cohort):
                slots = [v[goal + "_slots"][j] for v in selected if v["arm"] == arm]
                check(sum(slots) == bank[key + "_slots"] and
                      sum(bool(n) for n in slots) == bank[key + "_islands"], "screen totals")
    return dict(
        title=z.TITLE, track=z.TRACK, pairs=pairs, direct=reference, selected=selected,
        outcomes=outcomes, contrasts=study["contrasts"], nominations=study["nominations"],
        search=study["search"], validation=study["validation"],
    )


def reduce(root):
    out = current(root)
    summary = campaign.receipt(out)
    r = read(out / "report.json")
    pins, job = r["freeze"]["pins"], r["freeze"]["launch"]
    science, study = pins["science"], r["study"]
    archive = root / "data/history.sqlite"
    check(
        job == read(out / "launch.json") and pins["revision"] == job["revision"] == SOURCE
        and pins["mode"] == job["mode"] == "campaign" and not study["engineering"]
        and not science["engineering"] and science["design"] == z.KEY
        and science["seed"] == z.SEEDS["search"] and science["rounds"] == 4096
        and study["paired"] == study["contrasts"][zl.FULL]
        and study["pair_hits"] == study["pairs"] - study["paired"]["neither"] == 4
        and study["milestone"]
        and science["pairs"] == study["pairs"] == z.DESIGN["pairs"]
        and all(study["search"]["totals"][k] == v for k, v in z.DESIGN["checks"].items())
        and z.brief(r) == summary and r["store_sha256"] == ARCHIVE
        and archive.stat().st_size == r["store_bytes"]
        and not archive.with_suffix(".sqlite-wal").exists(),
        "expected the completed Checkpoint 26 campaign",
    )
    print("Checking the 14 GiB archive once, then reading selected paths.", file=sys.stderr)
    check(digest(archive) == ARCHIVE, "archive checksum")
    store = Archive(archive, readonly=True)
    with closing(store.db):
        data = collect(store, study, pins)
    data.update(
        study_sha256=z.cm.key(study), report_sha256=digest(out / "report.json"),
        **{k: r[k] for k in ("store_sha256", "freeze", "phases", "profile", "device", "resources")},
    )
    return data, summary


def listing(p):
    def body(rows):
        return " / ".join(" ".join(map(str, row)) for row in rows)
    return body(p["main"]) + "".join(
        f" | def {k} = {body(rows)}" for k, rows in sorted(p["definitions"].items())
    )


def cost(row):
    return " and ".join(f"{row[k]['work']}/{row[k]['bill']}" for k in POOLS)


def brief(data):
    ref = data["direct"]
    lines = [
        f"# {z.TITLE} · Archived solutions",
        "Work/bill on confirmation and transfer",
        f"Direct index · {ref['bytes']} bytes · {cost(ref)}",
        listing(ref["program"]),
    ]
    for arm, v in data["outcomes"].items():
        lines.append(
            f"{arm} · AB islands at start/end {v['initial_AB']}/{v['final_AB']} · "
            f"final ABC islands {v['final_ABC']} · terminal ABC checks passed on {v['terminal_pass']}"
        )
    for goal in (zl.PARTIAL, zl.ORDINARY):
        d = data["contrasts"][goal]
        lines.append(f"{goal} · Clustered only {d['left_only']}, Spaced only {d['right_only']}, "
                     f"both {d['both']}, neither {d['neither']}")
    lines.append("AB losses / intervals starting with AB by island")
    for arm in z.ARMS:
        for key in (("ordinary", "zero") if arm == z.ARMS[0] else ("mixed",)):
            counts = []
            for v in data["selected"]:
                r = v["transitions"].get(key, {})
                if r.get("at_risk"):
                    counts.append(f"{v['island']}={r.get('lost', 0)}/{r['at_risk']}")
            lines.append(f"{arm} {key} · " + (", ".join(counts) or "none"))
    for v in data["selected"]:
        lead = v["leads"].get(zl.FULL)
        if not lead or not lead["verified"]:
            continue
        term = v["leads"][zl.TERMINAL]
        r = v["retention"]
        prior = v["prior"]
        lines += [
            "",
            f"Island {v['island']} · {v['arm']} · bank {lead['generation']} after "
            f"{v['preceding_interval']} · {lead['structure']['bytes']} bytes · {cost(lead)}",
            listing(lead["program"]),
            f"Ancestor at {prior['bank']} · ordinary/joint masks {prior['bits']} · "
            + listing(prior["program"]),
            f"ABC in {len(r['sampled_banks'])} sampled banks, last {r['sampled_banks'][-1]}. "
            f"Final ABC slots {r['final_pass']}/64, descended from nominee {r['final_descended']}, "
            f"identical {r['final_identical']}. Terminal checks {terminal_pass(term)}.",
        ]
    m = data["resources"]["monitor"]
    lines += [
        "",
        f"RAM peak MiB · cgroup {m['cgroup_peak_bytes']/2**20:.1f}, "
        f"process tree {m['tree_peak_bytes']/2**20:.1f}",
        "CPU cores by phase · " + ", ".join(
            f"{k} {v['cpu_s']/v['wall_s']:.2f}" for k, v in data["phases"].items()
            if v.get("wall_s", 0) > 0 and "cpu_s" in v
        ),
    ]
    for phase in ("screen", "confirmation"):
        device = data["phases"][phase]["device"]
        lines.append(
            f"{phase} · {data['validation'][phase]['unique']:,} distinct programs · "
            f"recorded compute {device.get('compute_and_breed_ns', 0)/1e9:.2f} s, "
            f"blocking copies {device.get('blocking_copy_ns', 0)/1e9:.2f} s"
        )
    lines.append(
        "Search worker seconds (overlap) · " + ", ".join(
            f"{k} {data['profile'][k]:.1f}" for k in
            ("prepare_s", "window_s", "genetic_check_s", "pack_s", "commit_s")
            if k in data["profile"]
        )
    )
    lines.append(f"Study {data['study_sha256']}")
    return "\n".join(lines) + "\n"


def terminals(data):
    """Read the compact operator export only. This is separate from the engineering benchmark."""
    check(data["store_sha256"] == ARCHIVE and data["study_sha256"] ==
          "6c261b1e4bdfa90487816b3af4b8b2540a09aa27b2776368f0a63933e0d52669", "wrong review")
    lines = [f"# {z.TITLE} · Terminal champions", "Work/bill on confirmation and transfer"]
    winners = []
    for v in data["selected"]:
        term = v["leads"][zl.TERMINAL]
        if not terminal_pass(term):
            continue
        winners.append(v["island"])
        p = term["program"]
        check(term["generation"] == 4096 and sha(material(p)) == term["sha256"], "terminal bytes")
        first = v["leads"][zl.FULL]
        lines += [
            f"Island {v['island']} · terminal {len(material(p))} bytes · {cost(term)}",
            listing(p),
            f"Nominee {cost(first)} · paths shared through birth {first['terminal_shared_through']}",
        ]
    check(winners == [307, 699], "terminal coverage")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="new folder for compact review files")
    mode.add_argument("--terminals", type=Path, help="read the saved review.json only")
    args = parser.parse_args()
    try:
        if args.terminals:
            print(terminals(read(args.terminals)))
            return
        root = destination("campaign", "desktop", z)
        if args.out:
            check(not args.out.exists() and not args.out.resolve().is_relative_to(root.resolve()),
                  "choose a new directory outside the campaign")
        data, summary = reduce(root)
        text = brief(data)
        if args.out:
            args.out.mkdir()
            (args.out / "summary.md").write_text(summary)
            (args.out / "review.md").write_text(text)
            (args.out / "review.json").write_bytes(canonical(data) + b"\n")
        print(text, end="")
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
