"""Checkpoint 29.1 — Algorithm Discovery. Two isolated archives in a fixed sequence."""

from collections import Counter
from contextlib import closing
from functools import lru_cache

import association as a
import campaign
from checkpoint5_summary import canonical, check, inventory, read, save
from dictionary_engine import ROOT
import discovery as d
import discovery_report as report
from discovery_store import Archive
from paired_results import digest
import selection_metrics as metrics

TITLE = metrics.TITLE
TRACK = a.TRACK
SPEC = read(ROOT / "configs/discovery/association-selection-v1.json")
KEY = "ffa0ed9e2f711a2c44f5e61d97fb8c6ed9890ba1cee082b8506f2cdd946d16f3"
check(a.cm.key(SPEC) == KEY and SPEC["extends"] == a.KEY, "selection contract")
DESIGN = {**a.DESIGN, **SPEC}
VECTOR_KEY = a.VECTOR_KEY
GROUPED_CONFIRMATION = True
ALLOW_RESUME_EXTENSION = True
ENGINEERING_TEST = "tests/test_selection.py"
POLICIES = SPEC["policies"]


@lru_cache(maxsize=1)
def baseline():
    data = read(ROOT / "docs/results/checkpoint-29-1/baseline.json")
    check(
        a.cm.key(data) == "22c970ee52c77a54c83cdbfc81f14611e8c7aab31520b938014a218544417aa5"
        and data["source"] == {k: metrics.BASE[k] for k in data["source"]}
        and dict(policy=data["policy"], **data["source"]) == SPEC["baseline"]
        and data["fields"] == metrics.FIELDS
        and len(data["rows"]) == 2 * DESIGN["pairs"],
        "archived baseline identity",
    )
    return data


def launch_pins(engineering):
    return dict(policies=POLICIES, baseline=None if engineering else a.cm.key(baseline()))


class Policy:
    TITLE, TRACK, DESIGN = TITLE, TRACK, DESIGN
    GROUPED_CONFIRMATION = GROUPED_CONFIRMATION
    VERSION, ARMS, SCHEDULE = a.VERSION, a.ARMS, a.SCHEDULE
    panel = staticmethod(a.panel)
    panel_hash = staticmethod(a.panel_hash)
    control = staticmethod(a.control)
    check_founders = staticmethod(a.check_founders)
    directed = staticmethod(a.directed)

    def __init__(self, name):
        check(name in POLICIES, "unknown selection")
        self.selection = name
        self.KEY = a.cm.key([KEY, name])

    def resolve(self, *args, **options):
        pins, seals, pools = a.resolve(*args, **options)
        pins.update(title=TITLE, design=self.KEY, selection=self.selection)
        self.validate(pins)
        return pins, seals, pools

    def validate(self, pins):
        check(
            pins["design"] == self.KEY
            and pins["selection"] == self.selection
            and pins["title"] == TITLE
            and pins["channel_version"] == 3,
            "policy mismatch",
        )
        if not pins["engineering"]:
            original = {**pins, "design": a.KEY, "title": a.TITLE}
            del original["selection"]
            check(original == metrics.BASE["pins"]["science"], "unmatched schedules or assessments")

    def validate_origins(self, pins, origins):
        if not pins["engineering"]:
            check(a.cm.key(origins) == baseline()["origins_sha256"], "unmatched founder banks")


MEMBERS = tuple(map(Policy, POLICIES))


def policy_for(design):
    for member in MEMBERS:
        if member.KEY == design:
            return member
    raise ValueError("unknown association design")


def projection(ref, reserve):
    check(ref["study"]["engineering"], "calibrate only on engineering")
    parts = {}
    for name in POLICIES:
        member = ref["members"][name]
        parts[name] = a.projection(member, reserve if not parts else 0)
        check(
            parts[name]["disk_with_margin_bytes"]
            <= ref["freeze"]["pins"]["physical"]["disk_quota_bytes"] // 2,
            "policy disk projection",
        )
    return {
        k: sum(v[k] for v in parts.values())
        for k in ("typical_s", "conservative_s", "store_bytes", "disk_with_margin_bytes")
    } | dict(members=parts)


def member_report(root, combined, policy):
    folder = root / "data" / policy
    file = folder / "result.json"
    check(digest(file) == combined["members"][policy]["result_sha256"], "member receipt")
    entry = read(file)
    policy_for(entry["freeze"]["pins"]["science"]["design"]).validate(
        entry["freeze"]["pins"]["science"]
    )
    check(
        entry["study"]["selection"] == entry["freeze"]["pins"]["science"]["selection"] == policy,
        "wrong member",
    )
    return folder, entry


def member_summary(path, entry):
    study = entry["study"]
    return dict(
        result_sha256=digest(path),
        study_sha256=a.cm.key(study),
        study={
            k: study[k]
            for k in (
                "search",
                "nominations",
                "pairs",
                "engineering",
                "opaque_origins",
                "milestone",
                "arms",
                "validation",
                "paired",
            )
        },
        **{k: entry[k] for k in ("phases", "profile", "store_bytes", "store_sha256", "device")},
    )


def combine(job, base, reports, summaries):
    engineering = job["mode"] != "campaign"
    check(all(job[k] == v for k, v in launch_pins(engineering).items()), "baseline or policy order")
    groups = {} if engineering else {metrics.RAW: baseline()}
    totals = Counter()
    peaks, bounds = Counter(), Counter()
    first = reports[POLICIES[0]]["freeze"]["pins"]
    for policy in MEMBERS:
        name = policy.selection
        entry = reports[name]
        pins, study = entry["freeze"]["pins"], entry["study"]
        science = pins["science"]
        policy.validate(science)
        check(
            pins == {**first, "science": dict(first["science"], selection=name, design=policy.KEY)}
            and science["engineering"] == engineering
            and study["selection"] == name
            and study["engineering"] == engineering,
            "policy inputs",
        )
        groups[name] = metrics.extract(study, study["effort"], lambda e: e["screen"])
        totals.update(study["search"]["totals"])
        peaks |= Counter(entry["device"]["peaks"])
        bounds |= Counter(entry["device"]["aggregate_bounds"])
    study = dict(
        title=TITLE,
        track=TRACK,
        engineering=engineering,
        pairs=first["science"]["pairs"],
        policies=POLICIES,
        exploratory=True,
        search=dict(totals=dict(totals)),
        comparison=metrics.comparison(groups),
        origins_sha256=groups[POLICIES[0]]["origins_sha256"],
    )
    # Keep the combined receipt short. The two individually sealed catalogs stay on the operator host.
    return dict(
        title=TITLE,
        track=TRACK,
        study=study,
        members=summaries,
        freeze=dict(
            launch=job,
            pins=dict(
                **base,
                grouped=True,
                directed=first["directed"],
                nvcc=first["nvcc"],
                science=dict(
                    design=KEY,
                    vectors=VECTOR_KEY,
                    schedules=first["science"]["schedules"],
                    **launch_pins(engineering),
                ),
            ),
        ),
        device=dict(peaks=dict(peaks), aggregate_bounds=dict(bounds)),
    )


def sequence(job, live, base, log):
    check(
        all(job[k] == v for k, v in launch_pins(job["mode"] != "campaign").items()),
        "sequence identity",
    )
    completed = 0
    reports, summaries = {}, {}
    for member in MEMBERS:
        name = member.selection
        live.context = dict(policy=name, prior_rounds=completed)
        live.step("opening", 0, 1, {})
        folder = d.DATA / name
        data = folder / "data"
        data.mkdir(parents=True, exist_ok=True)
        result, seal = folder / "result.json", folder / "seal.json"
        if seal.exists():
            check(digest(result) == read(seal)["result_sha256"], "damaged completed member")
            entry = read(result)
            pins = entry["freeze"]["pins"]
            member.validate(pins["science"])
            check(
                all(pins[k] == v for k, v in base.items())
                and read(data / "identity.json") == pins
                and digest(data / "history.sqlite") == entry["store_sha256"],
                "changed completed member",
            )
        else:
            store = Archive(data / "history.sqlite")
            try:
                with closing(store.db):
                    entry = d.run(
                        job,
                        live,
                        base.copy(),
                        store,
                        log,
                        member,
                        data=data,
                        prior_rounds=completed,
                    )
            except d.Pause:
                with closing(Archive(data / "history.sqlite", readonly=True).db) as db:
                    windows = db.execute("SELECT count(*) FROM turns").fetchone()[0]
                save(
                    d.OUT / "paused.json",
                    dict(
                        title=TITLE,
                        track=TRACK,
                        selection=name,
                        rounds=completed + windows * base["window"],
                    ),
                )
                return
            save(result, entry)
            save(seal, dict(result_sha256=digest(result)))
        completed += entry["study"]["search"]["totals"]["island_rounds"]
        reports[name] = entry
        summaries[name] = member_summary(result, entry)
    save(d.RAW / "checked.json", combine(job, base, reports, summaries))


def verify(root, out, r):
    check(
        inventory(out / "raw") == r["resources"]["raw"] and brief(r) == campaign.receipt(out),
        "published sequence",
    )
    reports, summaries, verified = {}, {}, {}
    for name in POLICIES:
        folder, entry = member_report(root, r, name)
        verified[name] = report.verify_archive(folder / "data/history.sqlite", entry)
        reports[name] = entry
        summaries[name] = member_summary(folder / "result.json", entry)
    pins = r["freeze"]["pins"]
    base = {k: v for k, v in pins.items() if k not in ("science", "grouped", "directed", "nvcc")}
    rebuilt = combine(r["freeze"]["launch"], base, reports, summaries)
    check(
        canonical(rebuilt) == canonical(read(out / "raw/checked.json"))
        and canonical({k: r[k] for k in rebuilt}) == canonical(rebuilt),
        "combined reduction",
    )
    return verified


def brief(r):
    s = r["study"]
    lines = [
        "# " + TITLE,
        "",
        "Engineering only"
        if s["engineering"]
        else "Exploratory comparison on previously examined starts",
        f"{s['pairs']} paired starts · {s['search']['totals']['nonelite_proposals']:,} new proposals",
        "Screen columns show ever / terminal islands. C counts only verified ABF origins.",
        "",
    ]
    for arm in a.ARMS:
        group = s["comparison"][arm]
        lines += [
            arm,
            "",
            "Policy | A | AB | ABF | Nominated | Verified | Joint C | No nonzero hit | Decoy errors",
            "---|---:|---:|---:|---:|---:|---:|---:|---:",
        ]
        for name in ([metrics.RAW] if not s["engineering"] else []) + POLICIES:
            v = group["policies"][name]
            stages = [
                f"{v['screen'][k]['ever']}/{v['screen'][k]['terminal']}" for k in metrics.PREFIXES
            ]
            lines.append(
                " | ".join(
                    [
                        name,
                        *stages,
                        str(v["nominated"]),
                        str(v["verified"]),
                        f"{v['verified_C']}/{v['verified']}",
                        str(v["no_nonzero"]),
                        str(v["false_hits"]),
                    ]
                )
            )
        lines.append("")
        for pair in group["contrasts"]:
            c = pair["outcomes"]["verified"]
            lines.append(
                f"{pair['before']} → {pair['after']} · verified gains {c['gained']}, losses {c['lost']}, both {c['both']}, neither {c['neither']}"
            )
        lines.append("")
    for name in POLICIES:
        v = r["members"][name]["study"]
        t = v["search"]["totals"]
        lines.append(
            f"{name} · Opaque recurrence {v['milestone']} · {t['work']:,} work · {t['bill']:,} credits"
        )
    return "\n".join(lines) + "\n"
