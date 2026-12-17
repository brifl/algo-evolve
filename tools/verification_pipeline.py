"""A single fresh interpreter checks sealed files. Only indices cross the queue."""

from multiprocessing import get_context
from pathlib import Path
from queue import Full
from tempfile import TemporaryDirectory
from time import perf_counter as clock

from checkpoint5_summary import canonical, check, read, save, sha
from experiment import export
from tournament_run import Verifier


def verify_worker(root, stage, manifest_key, seal_key, label, pending, events):
    spec = read(root / "manifest.json")
    check(sha(canonical(spec)) == manifest_key, "persisted manifest drift")

    def consume(emit):
        audit = Verifier(root, spec, emit, seal_key)
        events.send("ready")
        while (index := pending.get()) is not None:
            audit.batch(index)
            events.send((audit.verified, clock()))
        save(stage / "audit.json", dict(stats=audit.finish(), intervals=audit.intervals))

    export(spec, stage / "results", consume, scope=label)


def overlap(left, right):
    """Intersection of two ordered, non-overlapping lists of wall intervals."""
    i = j = 0
    seconds = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        seconds += max(0, min(b, d) - max(a, c))
        if b <= d:
            i += 1
        else:
            j += 1
    return seconds


class Pipeline:
    def __init__(self, root, label, progress, *, stall_s=60):
        self.root, self.label, self.progress = root, label, progress
        self.stall_s = stall_s
        self.stalls = self.wait_s = 0
        self.process = None
        self.complete = False

    def __enter__(self):
        self.tmp = TemporaryDirectory(dir=self.root)
        self.stage = Path(self.tmp.name)
        return self

    def start(self, spec, seal_key):
        # No fork of the live engine, its pipes, or any driver state.
        ctx = get_context("spawn")
        self.pending = ctx.Queue(maxsize=1)
        self.events, send = ctx.Pipe(duplex=False)
        self.process = ctx.Process(
            target=verify_worker,
            args=(
                self.root,
                self.stage,
                sha(canonical(spec)),
                seal_key,
                self.label,
                self.pending,
                send,
            ),
        )
        self.process.start()
        send.close()
        self.last = clock()
        while not self.events.poll(0.05):
            self.health()
        check(self.receive() == "ready", "verifier initialization")

    def receive(self):
        try:
            event = self.events.recv()
        except EOFError as e:
            raise ValueError("verifier stopped early") from e
        self.last = clock()
        return event

    def health(self):
        check(self.process.is_alive(), "verifier exited early")
        check(clock() - self.last < self.stall_s, "verification stalled")

    def collect(self):
        while self.events.poll():
            try:
                count, at = self.events.recv()
            except EOFError:
                break
            self.last = clock()
            self.progress("verified", count, at)

    def submit(self, index):
        self.collect()
        self.health()
        try:
            self.pending.put_nowait(index)
        except Full:
            self.stalls += 1
            start = clock()
            while True:
                try:
                    self.pending.put(index, timeout=0.05)
                    break
                except Full:
                    self.collect()
                    self.health()
            self.wait_s += clock() - start

    def finish(self):
        # Sent only after the last quota check and clean GPU process exit.
        self.submit(None)
        while self.process.is_alive():
            self.process.join(timeout=0.05)
            self.collect()
            check(clock() - self.last < self.stall_s, "verification stalled")
        self.collect()
        check(self.process.exitcode == 0, "verifier failed")
        result = read(self.stage / "audit.json")
        self.intervals = result["intervals"]
        self.complete = True
        return result["stats"]

    def timing(self, intervals):
        return dict(
            profile="overlap",
            stalls=self.stalls,
            queue_wait_s=self.wait_s,
            overlap_s=overlap(intervals, self.intervals),
        )

    def publish(self):
        check(self.complete, "unfinished verification")
        (self.stage / "results").rename(self.root / "results")

    def __exit__(self, *exc):
        if self.process is not None:
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(timeout=2)
                if self.process.is_alive():
                    self.process.kill()
            if self.process.pid is not None:
                self.process.join()
            self.events.close()
            self.pending.cancel_join_thread()
            self.pending.close()
        self.tmp.cleanup()
