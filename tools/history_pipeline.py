"""Bounded repair-history pipeline. Only the parent may claim keys or commit batches."""

from collections import deque
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from multiprocessing import get_context
from multiprocessing.util import Finalize
from time import perf_counter

from bank_store import Store, release_material
from checkpoint5_summary import GIB, check
from dictionary_engine import Engine
import final_banks
from history_store import History, Inputs

MAX_WORKERS = 6


class DeviceLog(final_banks.DeviceLog):
    """Enforce the common budget even if every worker hits its peak together."""

    def __init__(self, physical, stream, workers):
        super().__init__(physical, stream)
        self.workers = workers

    def __call__(self, plan):
        super().__call__(plan)
        check(
            self.peaks["estimated_attributable_peak_bytes"] <= GIB
            and self.workers * self.peaks["estimated_attributable_peak_bytes"]
            <= self.physical["vram_ceiling_bytes"]
            and self.workers * self.peaks["traffic_bytes"] <= self.physical["pinned_staging_bytes"],
            "aggregate history device budget",
        )

    def summary(self):
        bounds = {k: self.workers * v for k, v in self.peaks.items()}
        return dict(**super().summary(), workers=self.workers, aggregate_bounds=bounds)


def initialize(fields, replay_exe, evaluator, preset, backend):
    # Fresh interpreters own their SQLite readers, scalar processes and CUDA contexts.
    global source, replay, engine
    stack = ExitStack()
    Finalize(None, stack.close, exitpriority=10)
    source = Inputs.__new__(Inputs)
    vars(source).update(fields)
    source.old = Store.readonly(source.path)
    stack.callback(source.old.db.close)
    source.old.db.execute("PRAGMA cache_size=-65536")
    replay = stack.enter_context(Engine(replay_exe, preset, "reference"))
    engine = stack.enter_context(Engine(evaluator, preset, backend))


def prepare(start, stop, items):
    programs, required, pending, cost = History.prepare(replay, source, start, stop, items)
    begin = perf_counter()
    passed = History.historical(source, programs, sorted(programs.keys() - source.excluded))
    cost["historical_hits"] = len(passed)
    passed.update(dict.fromkeys(source.excluded, 0))
    check(required <= passed.keys(), "new material at endpoint")
    cost["verdict_s"] = perf_counter() - begin
    release_material()
    return programs, pending, passed, cost


def score(programs):
    begin = perf_counter()
    results, cost = History.classify(engine, source.cases, programs, list(programs))
    plans = engine.plans[:]
    engine.plans.clear()
    check(engine.backend != "cuda" or len(plans) == cost["calls"], "missing CUDA plans")
    release_material()
    cost["verdict_s"] = perf_counter() - begin
    return results, cost, plans


def analyze(
    history, inputs, progress, admit, *, replay_exe, evaluator, preset, backend, workers, device_log
):
    """Overlap independent work while preserving first occurrence order across restarts."""
    check(1 <= workers <= MAX_WORKERS, "history worker count")
    if workers == 1:
        with (
            Engine(replay_exe, preset, "reference") as cpu,
            Engine(evaluator, preset, backend, device_log=device_log) as vm,
        ):
            return history.analyze(cpu, vm, inputs, progress, admit)
    fields = {k: v for k, v in vars(inputs).items() if k != "old"}
    preparing, scoring = deque(), deque()
    reserved = {}
    pool = ProcessPoolExecutor(
        workers,
        mp_context=get_context("spawn"),
        initializer=initialize,
        initargs=(fields, replay_exe, evaluator, preset, backend),
    )

    def dispatch():
        start, stop, future = preparing.popleft()
        programs, pending, passed, cost = future.result()
        admit()
        begin = perf_counter()
        ids = sorted(programs.keys() - passed.keys())
        cached = history.cached(programs, ids)
        passed.update(cached)
        earlier = []
        todo = {}
        for h in ids:
            if h in cached:
                continue
            if h in reserved:
                check(programs[h] == reserved[h], "in-flight material collision")
                earlier.append(h)
            else:
                reserved[h] = todo[h] = programs[h]
        cost["cache_hits"] = len(cached) + len(earlier)
        cost["verdict_s"] += perf_counter() - begin
        scoring.append(
            (start, stop, programs, pending, passed, cost, earlier, todo, pool.submit(score, todo))
        )

    def commit():
        start, stop, programs, pending, passed, cost, earlier, todo, future = scoring.popleft()
        results, charges, plans = future.result()
        admit()
        for plan in plans:
            device_log(plan)
        cost.update(charges)
        # The earlier owners have committed. Recheck their bytes before joining.
        passed.update(history.cached(programs, earlier))
        passed, inserts = history.join(programs, passed, todo, results, cost, inputs.excluded)
        history.commit(inputs, start, stop, pending, passed, inserts, cost)
        for h in todo:
            del reserved[h]
        progress("history", stop, inputs.n)

    try:
        for start, stop, items in history.remaining(inputs, progress, admit):
            preparing.append((start, stop, pool.submit(prepare, start, stop, items)))
            if len(preparing) >= workers:
                dispatch()
            if len(scoring) >= workers:
                commit()
        while preparing:
            dispatch()
            if len(scoring) >= workers:
                commit()
        while scoring:
            commit()
        check(not reserved, "unresolved verdict claims")
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
