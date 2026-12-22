"""Bounded JSON-lines adapter to the scalar and CUDA dictionary VM."""

import json
from pathlib import Path
import subprocess
import time

from checkpoint3 import ROOT
from checkpoint5_summary import canonical, check, read
from dictionary_cases import trace

FIXTURES = ROOT / "docs/fixtures"


def cases(name="dictionary-v1"):
    return read(FIXTURES / (name + ".json"))


def directed():
    return [trace([p[:3] for p in c["ports"]], case=c["id"]) for c in cases()["cases"]]


def program(*rows):
    return {"main": list(rows), "definitions": {}}


class Engine:
    # Optional phase transitions for the engineering screen profiler only.
    screen_meter = None

    def __init__(self, exe, preset, backend, *, device_log=None):
        self.exe = Path(exe).resolve()
        self.preset = preset
        self.args = [self.exe, "dictionary", "--config", preset, "--backend", backend]
        self.backend = backend
        self.plans = []
        self.record_device = self.plans.append if device_log is None else device_log
        self.elapsed_ns = 0

    def __enter__(self):
        self.process = subprocess.Popen(self.args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def __exit__(self, *args):
        try:
            if args[0]:
                self.process.kill()
            self.process.stdin.close()
            self.process.stdout.close()
            code = self.process.wait(timeout=10)
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
        if code and not args[0]:
            raise subprocess.CalledProcessError(code, self.args)

    def request(self, action, **fields):
        start = time.monotonic_ns()
        meter = self.screen_meter
        if meter:
            meter.request(fields["worlds"])
        payload = canonical(dict(action=action, **fields)) + b"\n"
        if meter:
            meter("vm_exchange")
        self.process.stdin.write(payload)
        self.process.stdin.flush()
        data = self.process.stdout.readline()
        if meter:
            meter("result_decode")
        check(data, "dictionary backend stopped")
        response = json.loads(data)
        if isinstance(response, dict) and "device" in response:
            if meter:
                meter("device_log")
            self.record_device(response.pop("device"))
        if meter:
            meter("classify")
        self.elapsed_ns += time.monotonic_ns() - start
        return response

    def founders(self, seed, rep, population):
        return self.request("founders", seed=seed, id=rep, population=population)

    def evaluate(
        self,
        worlds,
        *,
        generation=0,
        seed=606,
        policy="baseline",
        breed=False,
        slice=64,
        frame=256,
        lifetime=4096,
        audit=False,
        one_slice=False,
        compact=False,
    ):
        return self.request(
            "evaluate",
            worlds=worlds,
            seed=seed,
            generation=generation,
            policy=policy,
            frame=frame,
            lifetime=lifetime,
            slice=slice,
            breed=breed,
            audit=audit,
            one_slice=one_slice,
            compact=compact,
        )


def order(row, deferred=False):
    a, b, c, d, e = row["rank"]
    if deferred and not a:
        d = e = 0
    return -a, -b, -c, d, e


def winner(rows, deferred=False, priority=None):
    return min(
        range(len(rows)), key=lambda i: (order(rows[i], deferred), priority[i] if priority else i)
    )
