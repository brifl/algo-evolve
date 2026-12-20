"""Small outcome-free worker pulses and supervisor telemetry outside the archive."""

from collections import deque
from pathlib import Path
import shutil
import subprocess
import time

from checkpoint5_summary import check, read, save


def elapsed(job, now):
    return now - (job["deadline"] - job["seconds"])


class Live:
    def __init__(self, out):
        self.out = out
        self.context = {}
        self.begin("setup", 0, None, {})

    def begin(self, name, pairs, profile, peaks):
        self.peaks = peaks
        self.history = deque(maxlen=21)
        self.data = dict(
            stage="study" if name == "study" else "calibration",
            trial=name,
            plan=pairs,
            profile=profile,
            selected=0,
            challenged=0,
            verified=0,
            recent_pairs_s=None,
            eta_s=None,
        )
        self.update("setup" if not pairs else "selection", None)

    def step(self, phase, completed, plan, peaks, *, unit=None):
        """A single progress axis for offline passes over pairs or distinct programs."""
        check(0 <= completed <= plan, "analysis progress")
        if phase != self.data["phase"] or completed <= self.data.get("completed", 0):
            self.history.clear()
        self.history.append((time.monotonic(), completed))
        elapsed = self.history[-1][0] - self.history[0][0]
        rate = (completed - self.history[0][1]) / elapsed if elapsed else None
        self.data = dict(
            stage="analysis",
            **self.context,
            phase=phase,
            completed=completed,
            plan=plan,
            unit=unit or ("programs" if "validation" in phase else "pairs"),
            recent_units_s=rate,
            eta_s=(plan - completed) / rate if rate else None,
            updated=time.time(),
            device_peaks=dict(peaks),
        )
        save(self.out / "pulse.json", self.data)

    def update(self, event, count, at=None):
        d = self.data
        phase = event
        if count is not None:
            check(d[event] < count <= d["plan"], "invalid progress")
            d[event] = count
            check(d["verified"] <= d["challenged"] <= d["selected"], "progress order")
            phase = "selection" if event == "selected" else "challenge"
            if event == "verified":
                if d["phase"] == "draining":
                    phase = "draining"
                elif d["profile"] == "serial":
                    phase = "verification"
                now = time.perf_counter() if at is None else at
                self.history.append((now, count))
                since, initial = self.history[0]
                if now > since:
                    d["recent_pairs_s"] = (count - initial) / (now - since)
                    d["eta_s"] = (d["plan"] - count) / d["recent_pairs_s"]
        d.update(phase=phase, updated=time.time(), device_peaks=dict(self.peaks))
        save(self.out / "pulse.json", d)


CGROUP = Path("/sys/fs/cgroup")


def rss_tree():
    # The launch has its own Docker PID namespace. Count even helpers and the
    # supervisor. Shared resident pages can be counted more than once.
    total = 0
    for path in Path("/proc").glob("[0-9]*/status"):
        try:
            for line in path.read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1]) * 1024
        except (ProcessLookupError, FileNotFoundError):
            pass
    return total


def utilization():
    try:
        result = subprocess.check_output(
            [
                shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used",
                "--format=csv,noheader,nounits",
            ],
            timeout=2,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        gpu, mib = map(int, result.split(","))
        return dict(gpu_percent=gpu, gpu_used_mib=mib)
    except (subprocess.SubprocessError, OSError, ValueError):
        return dict(gpu_percent=None, gpu_used_mib=None)


class Monitor:
    """The supervisor keeps sampling while the worker blocks in CUDA or on a queue."""

    def __init__(self, out, job, *, measure_phase=None):
        self.out, self.job = out, job
        self.tree_peak = self.gpu_sample = 0
        self.cpu = None
        self.resources = {}
        self.measure_phase = measure_phase
        self.phase_start = None
        self.gpu_total = self.gpu_count = 0

    def record_phase(self, phase, now, cpu, gpu):
        if self.measure_phase is None:
            return
        if phase != self.measure_phase:
            self.phase_start = None
            return
        if self.phase_start is None:
            self.phase_start = now, cpu
            self.gpu_total = self.gpu_count = 0
            self.resources[phase + "_mean"] = {}
        start, used = self.phase_start
        mean = self.resources[phase + "_mean"]
        if now > start:
            mean["cpu_cores"] = (cpu - used) / 1e6 / (now - start)
        if gpu is not None:
            self.gpu_total += gpu
            self.gpu_count += 1
            mean.update(gpu_percent=self.gpu_total / self.gpu_count, gpu_samples=self.gpu_count)

    def sample(self, phase=None):
        pulse = self.out / "pulse.json"
        data = read(pulse) if pulse.exists() else dict(stage="calibration", phase="setup")
        now = time.time()
        rss = rss_tree()
        self.tree_peak = max(rss, self.tree_peak)
        peak = int((CGROUP / "memory.peak").read_text())
        cpu = int((CGROUP / "cpu.stat").read_text().split("usage_usec ")[1].split()[0])
        if self.cpu and now > self.cpu[0]:
            self.resources["cpu_cores"] = (cpu - self.cpu[1]) / 1e6 / (now - self.cpu[0])
        self.cpu = now, cpu
        gpu = None
        if now - self.gpu_sample >= 2:
            self.resources.update(utilization())
            gpu = self.resources["gpu_percent"]
            self.gpu_sample = now
        self.resources.update(
            tree_rss_bytes=rss,
            tree_peak_bytes=self.tree_peak,
            cgroup_peak_bytes=peak,
            host_peak_bytes=max(peak, self.tree_peak),
        )
        if phase:
            data["phase"] = phase
        self.record_phase(data["phase"], now, cpu, gpu)
        data.update(
            sampled=now,
            elapsed_s=elapsed(self.job, now),
            remaining_s=self.job["deadline"] - now,
            resources=self.resources,
        )
        save(self.out / "progress.json", data)
        return data

    def wait(self, child, timeout):
        end = time.monotonic() + timeout
        while child.poll() is None:
            data = self.sample()
            if data["phase"] != "setup" and time.time() - data["updated"] > 120:
                raise TimeoutError("campaign stalled")
            if time.monotonic() >= end:
                raise subprocess.TimeoutExpired(child.args, timeout)
            try:
                child.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                pass
        self.sample("publication" if not child.returncode else "failed")
        return child.returncode


def container_state(name):
    try:
        return subprocess.check_output(
            ["docker", "inspect", "--format", "{{.State.Status}}", name],
            stderr=subprocess.DEVNULL,
            timeout=4,
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def status(out, checksums):
    """Only read compact files. Never print results or require Docker for a valid receipt."""
    job = read(out / "launch.json")
    marker = out / "summary.sha256"
    if marker.is_file():
        try:
            check(marker.read_text() == checksums(out), "checksum mismatch")
            report = read(out / "report.json")
            check(report["status"] == "complete" and report["freeze"]["launch"] == job, "receipt")
            resources = report["resources"]
            check(resources["status"] == "complete", "invalid resources")
            n = report["study"]["pairs"] if "study" in report else report["verified_pairs"]
            return dict(
                state="success",
                phase="complete",
                plan=n,
                selected=n,
                challenged=n,
                verified=n,
                elapsed_s=resources["elapsed_s"],
                eta_s=0,
                remaining_s=job["seconds"] - resources["elapsed_s"],
                host_peak_bytes=resources["host_peak_bytes"],
                device_peaks=report["device"]["peaks"],
            )
        except (OSError, ValueError, KeyError, TypeError):
            return dict(state="invalid receipt")
    path = out / "progress.json"
    data = read(path) if path.exists() else dict(phase="setup")
    state = container_state(job["container"])
    now = time.time()
    age = now - data.get("sampled", job["deadline"] - job["seconds"])
    if state in ("exited", "dead"):
        data["state"] = "exited without valid receipt"
    elif (
        age > 15
        or now > job["deadline"]
        or (
            data.get("phase") not in ("setup", "publication")
            and now - data.get("updated", now) > 30
        )
    ):
        data["state"] = "stale"
    else:
        data["state"] = "running"
    data.update(age_s=age, container=state)
    if data.get("eta_s") is None:
        data["eta_s"] = "insufficient data"
        data["deadline_margin_s"] = "insufficient data"
    else:
        data["deadline_margin_s"] = data["remaining_s"] - data["eta_s"]
    return data
