"""Exercise the operator workflow without needing a Docker daemon or GPU."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import save
import run_experiment as run


class Waiter:
    def __init__(self, name, complete):
        self.name = name
        self.complete = complete
        self.ticks = 0
        self.stdout = StringIO("0\n")
        self.terminated = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def wait(self, timeout):
        assert timeout == 30
        self.ticks += 1
        if self.ticks < 3:
            raise subprocess.TimeoutExpired("docker wait", timeout)
        self.complete()
        return 0

    def poll(self):
        return 0 if self.ticks == 3 else None

    def terminate(self):
        self.terminated = True


def exercise(root):
    args, target = run.arguments(["30", "--smoke"])
    out = root / "results"
    original = root.parent / "tools/screen_benchmark.py"
    pinned = root / "source/tools/screen_benchmark.py"
    original.parent.mkdir(parents=True)
    original.touch()
    launch = dict(
        container="example",
        smoke=True,
        started=100,
        attempt=1,
        seconds=3600,
        order=["pause", "resume"],
        policies=["rate"],
    )

    def start(cmd, check):
        assert check and cmd[2:] == [str(original), "launch", "--smoke"]
        out.mkdir(parents=True)
        pinned.parent.mkdir(parents=True)
        pinned.touch()
        save(out / "job.json", launch)
        save(out / "launch-1.json", launch)
        save(
            out / "pulse.json",
            dict(updated=110, policy="rate", trial="pause", phase="screen", completed=1, plan=4),
        )
        save(out / "steps.json", dict(steps={"one": {}}))

    def seal():
        save(out / "receipt.json", {})

    def read(cmd, text):
        assert text and cmd[2:] == [str(pinned), "read", "--smoke"]
        return "verified compact report"

    def execute():
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = run.operate(args, target)
        return code, output.getvalue()

    with (
        patch.object(run, "ROOT", root.parent),
        patch.object(run.subprocess, "run", side_effect=start) as launched,
        patch.object(run.subprocess, "check_output", side_effect=read) as reports,
        patch.object(run.subprocess, "Popen", return_value=Waiter("example", seal)) as wait,
        patch.object(run, "state") as inspect,
        patch.object(run.time, "time", return_value=160),
    ):
        args.resume = True
        try:
            execute()
        except ValueError:
            assert not launched.called
        else:
            raise AssertionError("resume started a new benchmark")
        args.resume = False
        with patch.object(run.time, "monotonic", side_effect=[1000, 1000, 1030, 1060, 1062]):
            code, text = execute()
        assert "00:01:30" in text and "00:02:00" in text and "00:02:02 · 100%" in text
        assert not code and text.count("running") == 3
        assert "00:01:00" in text and "50.0% steps" in text and "screen 25.0%" in text
        assert "100% · complete" in text and "verified compact report" in text
        assert "docker" in wait.call_args.args[0] and wait.call_args.args[0][1:] == [
            "wait",
            "example",
        ]
        # Re-reading a sealed receipt should not even require Docker.
        assert "verified compact report" in execute()[1] and not inspect.called
        assert launched.call_count == 1 and reports.call_count == 2
        (out / "receipt.json").unlink()
        inspect.return_value = dict(Status="running")
        wait.return_value = Waiter("example", lambda: None)
        wait.return_value.wait = lambda timeout: (_ for _ in ()).throw(KeyboardInterrupt())
        try:
            execute()
        except KeyboardInterrupt:
            assert wait.return_value.terminated
        else:
            raise AssertionError("watcher did not detach")
        assert launched.call_count == 1
        # A zero exit without a seal is not a successful study.
        exited = dict(Status="exited", ExitCode=0, FinishedAt="1970-01-01T00:02:00Z")
        inspect.side_effect = [dict(Status="running"), exited]
        wait.return_value = Waiter("example", lambda: None)
        code, text = execute()
        assert code and "paused" in text and "./run 30 --smoke --resume" in text
        assert reports.call_count == 2
        inspect.side_effect = None
        inspect.return_value = dict(exited, ExitCode=1)
        code, text = execute()
        assert code and "failed" in text and launched.call_count == 1

        def resume(cmd, check):
            assert check and cmd[2:] == [str(pinned), "launch", "--smoke", "--resume"]
            save(out / "job.json", dict(launch, attempt=2, seconds=3580, started=140))

        args.resume = True
        launched.side_effect = resume
        wait.return_value = Waiter("example", seal)
        code, text = execute()
        assert not code and "00:00:40" in text and "screen 25.0%" not in text
        assert launched.call_count == 2 and reports.call_count == 3
        reports.side_effect = subprocess.CalledProcessError(1, "read")
        try:
            execute()
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError("failed receipt validation ignored")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.dict("os.environ", HOME=tmp):
        root = run.screen_benchmark.destination(True)
        exercise(root)
        _, selection = run.arguments(["29.1", "--machine", "laptop", "--engineering"])
        assert selection.root.name == "cp29-1-l-v1-engineering"
        save_path = selection.root / "attempt-0002"
        save_path.mkdir(parents=True)
        save(selection.root / "current.json", dict(attempt=2))
        assert selection.job_path() == save_path / "launch.json"
        job = dict(started=10, spent=60)
        save(save_path / "pulse.json", dict(phase="search", completed=5, plan=10, updated=20))
        assert "00:01:20 · running · search 50.0%" in run.progress(save_path, job, 30)
        for checkpoint in run.DISCOVERY:
            _, entry = run.arguments([checkpoint, "--pause-test"])
            assert entry.root.name.endswith("restart")
    print("Operator launch, follow, reattach, failure, resume and receipt PASS")
