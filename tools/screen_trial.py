"""Checkpoint 30 — Engineering and Optimization. One post-search engineering trial."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager, ExitStack
import gzip
from hashlib import sha256
from pathlib import Path
import shutil
import sqlite3
import sys
import time
from time import perf_counter

import association_selection as task
from campaign_progress import CGROUP, Live
from checkpoint5 import OUT, ROOT
from checkpoint5_summary import GIB, MIB, check, read, save, sha
from dictionary_engine import Engine
from discovery import PooledDeviceLog, cpu_time
import discovery_report
from discovery_store import Archive
from paired_results import digest
import zero_lineage as lineage

TAG = dict(
    title="Checkpoint 30 — Engineering and Optimization", track="Engineering and Optimization"
)
QUOTA = 4 * GIB
FIXTURE = Path("/fixture")
ENGINE = Path("/tmp/screen-engine")
KEEP = ("freeze", "schedule", "pools", "origins", "search", "cursor", "restart")


def reference(machine):
    return read(ROOT / f"docs/results/checkpoint-29-1/{machine}.json")


def identity(freeze, ref, policy):
    pins = freeze["science"]
    check(
        policy in task.POLICIES
        and pins["selection"] == policy
        and pins["engineering"]
        and pins["seed"] == 290001
        and (pins["pairs"], pins["rounds"])
        == ((24, 1024) if ref["machine"] == "desktop" else (1, 64))
        and freeze["mode"] == "engineering"
        and freeze["grouped"]
        and all(freeze[k] == v for k, v in ref["pins"].items() if k != "science")
        and pins["schedules"] == ref["pins"]["science"]["schedules"],
        "wrong post-search fixture",
    )
    task.policy_for(pins["design"]).validate(pins)


def evidence(store):
    # Scope, exact bytes and proof all matter. Compare against the old release,
    # including cold scalar replay, without relying on SQLite page layout.
    caches = {}
    for pool, h, raw, data, proof in store.db.execute("SELECT * FROM cache ORDER BY pool,h"):
        check(h == sha(raw) and proof == sha(pool.encode() + raw + data), "cache proof")
        caches.setdefault(pool, sha256()).update(bytes.fromhex(proof))
    n = 2 * store.get("freeze")["science"]["pairs"]
    replays = [store.get("replay", i) for i in range(n)]
    check(len(caches) == 6 and all(replays), "assessment coverage")
    return dict(
        caches={k: v.hexdigest() for k, v in caches.items()},
        replay=task.a.cm.key(replays),
        nominations=store.get("nominations"),
        cursor=task.a.cm.key(store.get("cursor")),
    )


def prepare(folder, ref, policy):
    src = FIXTURE / policy / "data/history.sqlite"
    check(
        not any(src.parent.glob("history.sqlite-*"))
        and digest(src) == ref["policies"][policy]["store_sha256"],
        "engineering input seal",
    )
    original = Archive(src, readonly=True)
    with closing(original.db):
        identity(original.get("freeze"), ref, policy)
        expected = evidence(original)
    target = folder / "fixed.sqlite"
    shutil.copyfile(src, target)
    with closing(sqlite3.connect(target)) as db:
        with db:
            db.execute("DELETE FROM cache")
            db.execute("DELETE FROM evidence WHERE kind NOT IN (?,?,?,?,?,?,?)", KEEP)
        db.execute("VACUUM")
    return dict(expected=expected, fixed=digest(target))


def io():
    values = Counter()
    for row in (CGROUP / "io.stat").read_text().splitlines():
        for field in row.split()[1:]:
            name, value = field.split("=")
            if name in ("rbytes", "wbytes", "rios", "wios"):
                values[name] += int(value)
    return values


class Meter:
    """Exclusive host intervals. CUDA events and copies are nested in vm_exchange."""

    def __init__(self):
        self.times = Counter()
        self.phase = "other"
        self.requests = self.programs = self.worlds = self.traces = 0
        self.last = perf_counter()

    def __call__(self, phase):
        now = perf_counter()
        self.times[self.phase] += now - self.last
        self.phase, self.last = phase, now

    def request(self, worlds):
        self.requests += 1
        self.worlds += len(worlds)
        for w in worlds:
            self.programs += len(w["programs"])
            self.traces += len(w["panel"]) * len(w["programs"])
        self("serialize")

    def report(self, width):
        return dict(
            seconds=dict(self.times),
            requests=self.requests,
            worlds=self.worlds,
            program_blocks=self.programs,
            fill=self.programs / (self.requests * width * 64),
            traces=self.traces,
        )


class TrialStore(Archive):
    meter = None

    def observations(self, i, rounds):
        if self.meter:
            self.meter("bank_decode")
        result = super().observations(i, rounds)
        if self.meter:
            self.meter("other")
        return result


def seal(store):
    store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    check(store.db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "open journal")


@contextmanager
def paired_blocks(vm):
    """One outstanding peer block at most. Only the coordinator publishes plans."""
    with Engine(vm.exe, vm.preset, vm.backend) as peer, ThreadPoolExecutor(1) as worker:

        def ordered(blocks, evaluate):
            for first in blocks:
                second = next(blocks, None)
                if second:
                    pending = worker.submit(evaluate, peer, second)
                yield first, evaluate(vm, first)
                if second:
                    result = pending.result()
                    for plan in peer.plans:
                        vm.record_device(plan)
                    peer.plans.clear()
                    yield second, result

        vm.screen_blocks = ordered
        try:
            yield
        finally:
            del vm.screen_blocks


def trial(name, policy):
    job = read(OUT / "job.json")
    ref = reference(job["machine"])
    cfg = ref["pins"]
    fixed = OUT / policy / "fixed.sqlite"
    source = read(OUT / policy / "fixture.json")
    folder = OUT / policy / name
    folder.mkdir()
    resume = name == "resume"
    path = OUT / policy / ("pause" if resume else name) / "trial.sqlite"
    if not resume:
        shutil.copyfile(fixed, path)
        check(digest(path) == source["fixed"], "changed trial input")
    live = Live(OUT)
    live.context = dict(trial=name, policy=policy)
    live.step("opening", 0, 1, {})
    store = TrialStore(path)
    with closing(store.db), gzip.open(folder / "plans.gz", "wb", compresslevel=1) as log:
        freeze = store.get("freeze")
        identity(freeze, ref, policy)
        pins, pools = freeze["science"], store.get("pools")
        check(task.a.cm.key(store.get("cursor")) == source["expected"]["cursor"], "search position")
        if resume:
            check(
                read(path.parent / "paused.json")["cursor"] == source["expected"]["cursor"]
                and not (path.parent / "sealed.json").exists(),
                "invalid pause",
            )
        else:
            check(
                store.db.execute("SELECT count(*) FROM cache").fetchone() == (0,)
                and set(k for (k,) in store.db.execute("SELECT kind FROM evidence")) == set(KEEP),
                "assessment evidence leaked",
            )
        candidate = name.startswith("candidate") or name in ("pause", "resume")
        devices = PooledDeviceLog(cfg["physical"], log, 2 if candidate else 1)
        phases = {}
        metrics = {}
        phase = "screen"

        def admit():
            if time.time() >= job["deadline"] - 5:
                raise TimeoutError("screen benchmark deadline")
            check(
                sum(p.stat().st_size for p in path.parent.glob("trial.sqlite*")) < 512 * MIB,
                "trial disk ceiling",
            )

        def progress(stage, done, n):
            nonlocal phase, begin
            if stage == "confirmation" and phase == "screen":
                screen.close()
                if store.meter:
                    store.meter("other")
                    metrics["profile"] = store.meter.report(cfg["width"])
                    store.meter = vm.screen_meter = None
                metrics.update(
                    cpu_s=cpu_time() - screen_cpu,
                    io=dict(io() - screen_io),
                    device=devices.summary(),
                )
                # Snapshot counters before confirmation updates the log.
                metrics["device"]["totals"] = dict(devices.totals)
                metrics["device"]["peaks"] = dict(devices.peaks)
                phases["screen"] = perf_counter() - begin
                begin = perf_counter()
                phase = stage
            live.step(
                stage,
                done,
                n,
                devices.bounds(),
                unit={"accounting": "verified verdicts", "checking": "island rounds"}.get(
                    stage, "islands"
                ),
            )
            admit()
            if name == "pause" and stage == "accounting" and 0 < done < n:
                save(
                    folder / "paused.json",
                    dict(
                        **TAG,
                        done=done,
                        total=n,
                        cursor=task.a.cm.key(store.get("cursor")),
                        device=devices.summary(),
                        screen_calls=metrics["device"]["calls"],
                    ),
                )
                raise InterruptedError

        post_cpu, post_io = cpu_time(), io()
        start = perf_counter()
        with (
            Engine(ENGINE, OUT / "preset.json", "reference") as cpu,
            Engine(ENGINE, OUT / "preset.json", "cuda", device_log=devices) as vm,
            ExitStack() as screen,
        ):
            screen_cpu, screen_io = cpu_time(), io()
            begin = perf_counter()
            if name == "profile":
                store.meter = vm.screen_meter = Meter()
            if candidate:
                screen.enter_context(paired_blocks(vm))
            lineage.assess(store, vm, cpu, pins, pools, cfg["width"], progress, admit, grouped=True)
        phases["confirmation"] = perf_counter() - begin
        begin = perf_counter()
        try:
            result = discovery_report.verify_store(store, freeze, progress, admit)
        except InterruptedError:
            check(name == "pause" and (folder / "paused.json").exists(), "unexpected pause")
            return
        check(name != "pause", "missed interruption")
        phases["verify_reduce"] = perf_counter() - begin
        phases["accounting"] = store.accounting_s
        live.step("publication", 0, 1, devices.bounds())
        seal(store)
        check(digest(ENGINE) == cfg["binary"], "engine drift")
        if resume:
            check(devices.calls == 0, "unexpected evaluation on accounting resume")
        else:
            check(devices.nvcc == cfg["nvcc"], "toolkit drift")
        actual = dict(
            study=task.a.cm.key(result),
            search=result["search"]["root"],
            verified=result["search"]["totals"]["island_rounds"],
            nominations=result["nominations"],
        )
        check(actual == ref["verified"][policy], "canonical study drift")
        admit()
        save(folder / "study.json", result)
        publication = dict(
            **TAG, archive=digest(path), study=digest(folder / "study.json"), verified=actual
        )
        save(folder / "sealed.json", publication)
        check(
            read(folder / "sealed.json") == publication
            and task.a.cm.key(read(folder / "study.json")) == actual["study"],
            "publication",
        )
        post = perf_counter() - start
        cpu_used, traffic = cpu_time() - post_cpu, dict(io() - post_io)
        parity = evidence(store)
        check(parity == source["expected"], "verdict or replay drift")
        unique = sum(v["screen"]["unique"] for v in result["validation"].values())
        traces = sum(v["screen"]["traces"] for v in result["validation"].values())
        if "profile" in metrics:
            check(
                metrics["profile"]["traces"] == traces
                and metrics["profile"]["requests"] == metrics["device"]["calls"],
                "profile coverage",
            )
        save(
            folder / "trial.json",
            dict(
                **TAG,
                name=name,
                policy=policy,
                verified=actual,
                parity=parity,
                charges=result["validation"],
                post_s=post,
                phases_s=phases,
                cpu_s=cpu_used,
                io=traffic,
                device=devices.summary(),
                screen=dict(
                    **metrics,
                    unique=unique,
                    traces=traces,
                    unique_per_s=unique / phases["screen"],
                    traces_per_s=traces / phases["screen"],
                ),
            ),
        )


if __name__ == "__main__":
    trial(*sys.argv[1:])
