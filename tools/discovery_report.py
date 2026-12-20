"""Compact publication, evidence-only verification and self-contained lineage packages."""

from contextlib import closing

import campaign
import channel_memory as cm
from checkpoint5_summary import canonical, check, inventory, read, save, sha
from dictionary_engine import Engine, ROOT
import discovery_eval as ev
import discovery_lineage as dl
from discovery_store import Archive, WINDOW, STRIDE, bank_bytes, task_for
from history_store import decode
from paired_results import digest
from replacement_plan import material


def brief(report):
    s = report["study"]
    if "policies" in s:
        import association_selection

        return association_selection.brief(report)
    if s["title"] != cm.TITLE:
        if s.get("channel_version") == 3:
            import association_lineage

            return association_lineage.brief(report)
        import zero_lineage
        import zero_write

        if s["title"] == zero_write.TITLE:
            return zero_lineage.brief(s)
        import zero_spacing

        return zero_spacing.brief(report)
    t = s["paired"]
    totals = s["search"]["totals"]
    entries = s["catalog"]
    leads = [e["leads"]["chain"] for e in entries if "chain" in e["leads"]]
    mode = "Engineering fixture only" if s["engineering"] else "Fixed campaign"
    lines = [
        f"# {cm.TITLE} · {mode}",
        "",
        f"{s['pair_hits']} of {s['pairs']} independent starting pairs confirmed accumulation with state dependence.",
        f"{len(leads)} nominated paths, {sum(x['confirmed_gain'] for x in leads)} confirmed behaviorally.",
        f"Campaign milestone met · {s['milestone']}. Only sampled retention was tested.",
        "",
        f"Progressive only {t['right_only']}, Mixed only {t['left_only']}, both {t['both']}, neither {t['neither']}.",
        f"Exploratory difference {t['per_1000']:+.3f} per 1,000. Shared starts count once.",
        "",
        "Final availability | Progressive | Mixed",
        "---|---:|---:",
    ]
    for label, row in s["endpoints"].items():
        end = row["end"]
        lines.append(
            f"{label} | {end['both'] + end['right_only']} | {end['both'] + end['left_only']}"
        )
    lines.extend(
        [
            "",
            f"{totals['island_rounds']:,} scored island rounds, {totals['nonelite_proposals']:,} proposals, {totals['changed']:,} material changes.",
            f"{totals['selection_traces']:,} selection traces, {totals['work']:,} primitive work, {totals['bill']:,} credits.",
            "Assessment traces after reuse · "
            + ", ".join(f"{k} {r['traces']:,}" for k, r in s["validation"].items())
            + ".",
            "",
        ]
    )
    examples = [(e["island"], name, x) for e in entries for name, x in e["leads"].items()]
    examples.sort(
        key=lambda a: (
            not (a[2]["confirmed_gain"] and a[2]["state_dependence"]),
            -dl.prefix(a[2]["confirmation"][-1]),
            a[2]["structure"]["bytes"],
            a[0],
        )
    )
    for i, name, x in examples[:3]:
        lines.append(
            f"Island {i} {name} · generation {x['generation']}, confirmed prefix {dl.prefix(x['confirmation'][-1])}, transfer mask {x['transfer']}, {x['sha256'][:16]}"
        )
    lines.append(
        "See report.json for failures, cohort counts, controls and the executable catalog. Channels are explicit addresses."
    )
    return "\n".join(lines) + "\n"


def publish(out):
    job, status = read(out / "launch.json"), read(out / "status.json")
    check(
        status["status"] == "complete" and status["launch_sha256"] == cm.key(job),
        status.get("error") or "worker failed",
    )
    if (out / "paused.json").exists():
        (out / "summary.md").write_text("Paused at a durable boundary. No scientific result.\n")
        return dict(status="complete")
    report = read(out / "raw/checked.json")
    check(
        report["freeze"]["launch"] == job and report["study"]["track"] == cm.TRACK,
        "publication pins",
    )
    report.update(status="complete", resources=status)
    return campaign.issue(out, report, brief(report))


def verify_store(store, freeze, progress, admit):
    pins = freeze["science"]
    task = task_for(pins.get("channel_version", 1), pins["design"])
    check(store.get("freeze") == freeze and pins["design"] == task.KEY, "scientific identity")
    check(pins.get("selection") == getattr(task, "selection", None), "selection policy")
    if hasattr(task, "selection"):
        task.validate(pins)
        task.validate_origins(pins, store.get("origins"))
    pools = store.get("pools")
    check(
        cm.key(store.get("schedule")) == pins["schedules"]
        and {k: cm.key(x) for k, x in pools.items()} == pins["pools"],
        "input commitments",
    )
    count, chain, totals = store.verify(pins, progress)
    effort = store.get("search")["totals"]
    check(
        all(effort[k] == v for k, v in totals.items())
        and effort["selection_traces"] == count * WINDOW * 768
        and effort["nonelite_proposals"] == count * WINDOW * 63,
        "coverage totals",
    )
    check(
        count * WINDOW == 2 * pins["pairs"] * pins["rounds"]
        and chain.hexdigest() == store.get("search")["root"],
        "search commitment",
    )
    if task is not cm:
        import zero_lineage

        progress("reduction", 0, 2 * pins["pairs"])
        if pins.get("channel_version") == 3:
            import association_lineage

            return association_lineage.reduction(store, pins, pools, progress, admit)
        return zero_lineage.reduction(store, pins, pools, progress, admit)
    return dl.reduction(store, pins, pools, progress, admit)


def verify_archive(path, report):
    check(
        digest(path) == report["store_sha256"] and not path.with_suffix(".sqlite-wal").exists(),
        "archive identity",
    )
    store = Archive(path, True)
    with closing(store.db):
        study = verify_store(store, report["freeze"]["pins"], lambda *a: None, lambda: None)
        check(canonical(study) == canonical(report["study"]), "offline reduction")
    return dict(
        verified=study["search"]["totals"]["island_rounds"],
        search=study["search"]["root"],
        nominations=study["nominations"],
        study=cm.key(study),
    )


def verify(root, out, report):
    check(
        inventory(out / "raw") == report["resources"]["raw"]
        and brief(report) == campaign.receipt(out),
        "publication evidence",
    )
    return verify_archive(root / "data/history.sqlite", report)


def artifact_lineage(store, report, island, name):
    """Authenticate the selected path without looking up assessment verdicts."""
    entry = report["study"]["catalog"][island]
    check(entry["island"] == island and name in entry["leads"], "lead unavailable")
    item = store.get("choice", island)[name]
    banks = store.observations(island, report["freeze"]["pins"]["science"]["rounds"])
    samples = dl.materials(banks, item)
    evidence = store.get("replay", island)[name]
    check(
        entry["leads"][name]["sha256"] == sha(samples[-1])
        and evidence["samples"] == list(map(sha, samples)),
        "material identity",
    )
    records, receipt = store.path_records(island, item["slots"])
    check(
        cm.key(evidence) == entry["leads"][name]["evidence_sha256"]
        and receipt["records_sha256"] == evidence["records_sha256"],
        "export commitments",
    )
    return item, samples, records, evidence


def artifact(root, report, island, name, out):
    pins = report["freeze"]["pins"]
    version = pins["science"].get("channel_version", 1)
    task = task_for(version, pins["science"]["design"])
    check(pins["science"].get("selection") == getattr(task, "selection", None), "export policy")
    if hasattr(task, "selection"):
        task.validate(pins["science"])
    store = Archive(root / "data/history.sqlite", True)
    with closing(store.db):
        if hasattr(task, "selection"):
            check(store.get("freeze") == pins, "wrong policy archive")
        item, samples, records, evidence = artifact_lineage(store, report, island, name)
        pools = store.get("pools")
        scope = task.ARMS[island % 2] + "." if version == 3 else ""
        checks = {
            pool: ev.lookup(store, pool, [samples[-1]], version=version, scope=scope)[samples[-1]]
            for pool in ("screen", "confirmation", "transfer")
        }
        package = dict(
            title=task.TITLE,
            track=task.TRACK,
            pins=pins,
            island=island,
            lead=name,
            choice=item,
            origin=report["study"]["catalog"][island]["origin"],
            founder=decode(samples[0]),
            program=decode(samples[-1]),
            records=records,
            checks=checks,
            pools=pools,
            evidence=evidence,
            replay="python3 -B tools/discovery.py replay ARTIFACT.json --exe build/algo-evolve",
        )
        if version == 2:
            package["replay"] = package["replay"].replace("discovery.py", "discovery_zero.py")
        if version == 3:
            package["replay"] = package["replay"].replace(
                "discovery.py", "discovery_association.py"
            )
            if hasattr(task, "selection"):
                package["replay"] = package["replay"].replace(
                    "discovery_association.py replay",
                    f"discovery_selection.py replay --policy {task.selection}",
                )
        if name == "chain":
            package["earlier"] = decode(samples[item["start"]])
        check(not out.exists(), "export already exists")
        save(out, dict(artifact=package, sha256=cm.key(package)))
        return dict(path=str(out), sha256=digest(out), program=sha(samples[-1]))


def replay(path, exe, *, selection=None):
    data = read(path)
    p = data["artifact"]
    check(cm.key(p) == data["sha256"], "package digest")
    pins = p["pins"]["science"]
    version = pins.get("channel_version", 1)
    task = task_for(version, pins["design"])
    check(pins.get("selection") == selection == getattr(task, "selection", None), "replay policy")
    if selection:
        task.validate(pins)
    item = p["choice"]
    pools = p["pools"]
    check(
        pins["design"] == task.KEY and {k: cm.key(x) for k, x in pools.items()} == pins["pools"],
        "test contract",
    )
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as cpu:
        founders = cpu.founders(pins["seed"], p["island"] // 2, 64)
        check(sha(bytes.fromhex(p["records"])) == p["evidence"]["records_sha256"], "receipt digest")
        check(
            sha(bank_bytes(founders)) == p["origin"]
            and material(founders[item["origin"]]) == material(p["founder"]),
            "origin",
        )
        result = cpu.request("replay_path", founder=p["founder"], records=p["records"])
        raw = material(result["program"])
        check(
            result["samples"] == p["evidence"]["samples"]
            and raw == material(p["program"])
            and sha(raw) == item["sha256"],
            "export path",
        )
        if version == 3:
            pools = pools[task.ARMS[p["island"] % 2]]
        scalar = ev.scalar_check(cpu, raw, pools, p["checks"], version=version)
        if version == 3:
            import association_eval as ae

            evidence = p["evidence"]
            ev.scalar_check(
                cpu,
                material(p["founder"]),
                pools,
                dict(confirmation=evidence["founder"]),
                version=version,
            )
            check(
                scalar == evidence["scalar"]
                and ae.probes(cpu, raw, pools["diagnostic"]) == evidence["probes"],
                "association export checks",
            )
        if version == 2:
            from zero_eval import boundary_trials, probes

            check(
                scalar == p["evidence"]["scalar"]
                and probes(cpu, raw, pools["diagnostic"]) == p["evidence"]["probes"],
                "export probes",
            )
            if "boundary" in pools["diagnostic"] and p["lead"] == "first_joint_ABC":
                check(
                    boundary_trials(cpu, raw, pools["diagnostic"]) == p["evidence"]["boundary"],
                    "boundary replay",
                )
        if p["lead"] == "chain":
            for program, w in zip(
                (p["earlier"], p["program"]), p["evidence"]["witnesses"], strict=True
            ):
                r = material(program)
                check(sha(r) == w["sha256"] == result["samples"][w["age"]], "witness")
                ev.scalar_check(cpu, r, pools, w["replay"])
                check(
                    ev.intervention(cpu, r, pools, w["intervention"]["task"]) == w["intervention"],
                    "intervention replay",
                )
    return dict(verified=sha(raw), births=(len(result["samples"]) - 1) * STRIDE)
