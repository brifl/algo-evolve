"""Ordered, bounded work on independent batches, each with a persistent VM."""

from collections import deque
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing, ExitStack
from multiprocessing import get_context
from multiprocessing.util import Finalize

from checkpoint5_summary import check
from dictionary_engine import Engine

MAX_WORKERS = 6


def initialize(exe, preset, backend, evaluate):
    global vm, operation
    stack = ExitStack()
    Finalize(None, stack.close, exitpriority=10)
    vm = stack.enter_context(Engine(exe, preset, backend))
    operation = evaluate


def execute(batch):
    result = operation(vm, batch)
    plans = vm.plans[:]
    vm.plans.clear()
    check(vm.backend != "cuda" or plans, "missing device plans")
    return result, plans


def bounded_map(function, batches, workers, *, initializer=None, initargs=()):
    """Resume the input iterator only after a slot is free. Close on early exit."""
    check(1 <= workers <= MAX_WORKERS, "worker count")
    if workers == 1:
        yield from map(function, batches)
        return

    pending = deque()
    pool = ProcessPoolExecutor(
        workers,
        mp_context=get_context("spawn"),
        initializer=initializer,
        initargs=initargs,
    )

    try:
        for batch in batches:
            pending.append(pool.submit(function, batch))
            if len(pending) == workers:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def ordered(engine, evaluate, batches, workers):
    if workers == 1:
        for batch in batches:
            yield evaluate(engine, batch)
        return
    results = bounded_map(
        execute,
        batches,
        workers,
        initializer=initialize,
        initargs=(engine.exe, engine.preset, engine.backend, evaluate),
    )
    with closing(results):
        for result, plans in results:
            for plan in plans:
                engine.record_device(plan)
            yield result
