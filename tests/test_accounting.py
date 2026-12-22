"""Checkpoint 30 — Engineering and Optimization. Simulate slow and stalled accounting."""

from contextlib import closing
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association_lineage as al
import campaign_progress as cp
from checkpoint5_summary import canonical, read, save, sha
import discovery_report as report
from discovery_store import Archive


class Clock:
    now = 0

    def time(self):
        return self.now

    monotonic = time


def watch(out, store):
    clock = Clock()
    job = dict(seconds=900, deadline=900, container="fake")
    save(out / "launch.json", job)
    monitor = cp.Monitor(out, job)
    snapshots = []

    def pulse(stage, done, total):
        live.step(stage, done, total, {}, unit="verified verdicts")
        snapshots.append(read(out / "pulse.json"))

    def progress(stage, done, total):
        assert stage == "accounting" and total == 8193
        if done:
            clock.now += 90
        pulse(stage, done, total)

    def count_delay(sql):
        if "count(*)" in sql.lower():
            clock.now += 90

    with (
        patch.object(cp, "time", clock),
        patch.object(cp, "container_state", return_value="running"),
    ):
        live = cp.Live(out)
        pulse("reduction", 2, 2)
        store.db.set_trace_callback(count_delay)
        checks = []
        al.accounting(store, progress, lambda: checks.append(clock.now))
        store.db.set_trace_callback(None)
        assert checks[:2] == [0, 90] and checks[-1] == 360
        clock.now += 90
        pulse("publication", 2, 2)
        assert [p["updated"] for p in snapshots] == [0, 90, 180, 270, 360, 450]
        assert [p["completed"] for p in snapshots[1:-1]] == [0, 4096, 8192, 8193]
        for p in snapshots:
            assert not {"bill", "hits", "work", "faults", "study", "verified"} & p.keys()
            save(out / "progress.json", dict(p, sampled=clock.now, remaining_s=450))
            assert cp.status(out, None)["state"] != "success"
        assert cp.status(out, None)["state"] == "running"

        class Child:
            returncode = None
            pos = 0

            def poll(self):
                return self.returncode

            def wait(self, timeout):
                if self.pos == stall:
                    # Observe a live but frozen child on both sides of the limit.
                    clock.now += 120 if clock.now == snapshots[self.pos]["updated"] else 1
                elif self.pos + 1 == len(snapshots):
                    self.returncode = 0
                    return
                else:
                    self.pos += 1
                    clock.now = snapshots[self.pos]["updated"]
                raise subprocess.TimeoutExpired("fixture", timeout)

        for stall in (None, 0, 1, 2, 4, 5):
            clock.now = 0
            child = Child()
            monitor.sample = lambda *args: snapshots[child.pos]
            try:
                assert monitor.wait(child, 900) == 0 and stall is None
            except TimeoutError as exc:
                assert str(exc) == "campaign stalled" and child.pos == stall
                assert clock.now == snapshots[stall]["updated"] + 121


def main():
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        store = Archive(out / "fixture.sqlite")
        with closing(store.db):
            data = zlib.compress(canonical({"A": dict.fromkeys((*al.ev.SUMS, "traces"), 1)}))
            pool = "Opaque.screen"
            with store.db:
                store.db.executemany(
                    "INSERT INTO cache VALUES (?,?,?,?,?)",
                    (
                        (pool, str(i), raw, data, sha(pool.encode() + raw + data))
                        for i in range(8193)
                        for raw in [str(i).encode()]
                    ),
                )
            watch(out, store)


def resume(path, study, cursor, charges):
    store = Archive(Path(path).resolve(), readonly=True)
    pulses = []

    def progress(phase, done, n):
        if phase == "accounting":
            pulses.append((done, n))

    with closing(store.db):
        result = report.verify_store(store, store.get("freeze"), progress, lambda: None)
        assert pulses[0][0] == 0 and pulses[-1][0] == pulses[-1][1]
        assert sha(canonical(result)) == study and sha(canonical(store.get("cursor"))) == cursor
        assert sha(canonical(result["validation"])) == charges


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    else:
        resume(*sys.argv[1:])
