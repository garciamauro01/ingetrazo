#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""Run the test suite in small batches, one process each, and print ONE
summary line in pytest's own words ("4283 passed, 12 skipped in …").

Why (07-10-2026): the fast suite no longer fits in memory as one process.
~170 test files build a MainWindow and none destroys it; each keeps
~18 MB until the process ends, and one run went past 15 GB and into swap.
Destroying them per test was tried (08-10) and turned up Qt/Python
lifetime crashes file by file; batches bound the memory without changing
what the tests do. A batch that crashes counts as a failure, by name.

Why 20 batches and timeouts (29-11-2026): with six batches the last one
regularly hung, and capture_output hid which test was in flight. Workers now
have a hard timeout, a per-test hang guard that dumps all thread stacks, and
a log on disk. Durations from those logs rebalance later runs by time instead
of by file count.

    scripts/pytest_batches.py [-m 'not slow'] [--batches 20] [--only 6]
                              [--timeout 1200] [--test-timeout 180] [tests]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

_COUNT = re.compile(r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed|"
                    r"deselected|warnings?)")
# pytest --durations=0 lines look like:
#   1.23s call      tests/test_x.py::test_y
_DURATION = re.compile(r"^\s*([\d.]+)s\s+(setup|call|teardown)\s+(\S+)\s*$",
                       re.MULTILINE)
_LOG_DIR = Path(".pytest_batches")
_DURATIONS_FILE = _LOG_DIR / "durations.json"


def _collect(path: str) -> list[str]:
    root = Path(path)
    files = sorted(str(p) for p in root.glob("test_*.py"))
    if not files:
        # Subdiretórios (ex.: plugins/<nome>/tests) não eram alcançados pelo
        # glob simples: os testes do plugin nunca rodavam no CI.
        files = sorted(str(p) for p in root.rglob("test_*.py"))
    return files


def _load_durations() -> dict[str, float]:
    try:
        raw = json.loads(_DURATIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: float(v) for k, v in raw.items() if isinstance(v, (int, float))}


def _save_durations(durations: dict[str, float]) -> None:
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    _DURATIONS_FILE.write_text(
        json.dumps(durations, indent=2, sort_keys=True), encoding="utf-8")


def _durations_from_log(text: str) -> dict[str, float]:
    found: dict[str, float] = {}
    for secs, _phase, nodeid in _DURATION.findall(text):
        try:
            found[nodeid] = found.get(nodeid, 0.0) + float(secs)
        except ValueError:
            continue
    return found


def _chunks(files: list[str], n: int, durations: dict[str, float],
            balance: bool) -> list[list[str]]:
    if balance and durations:
        # Longest-processing-time greedy: a file's weight is the sum of its
        # recorded test durations. Unknown files weigh 1 s so they still get
        # spread instead of piling up in the last bucket.
        weights = {}
        for f in files:
            weights[f] = sum(v for nodeid, v in durations.items()
                             if nodeid.startswith(f + "::")) or 1.0
        buckets: list[list[str]] = [[] for _ in range(n)]
        loads = [0.0] * n
        for f in sorted(files, key=lambda p: (-weights[p], p)):
            i = min(range(n), key=lambda j: (loads[j], j))
            buckets[i].append(f)
            loads[i] += weights[f]
        return buckets
    # Interleaved: even weights when there is no duration history yet.
    return [files[i::n] for i in range(n)]


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill the worker and anything it spawned (Qt may fork helpers)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, AttributeError):
            proc.kill()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-m", dest="marker", default=None)
    ap.add_argument("--batches", type=int, default=20)
    ap.add_argument("--only", default=None,
                    help="Run just these 1-based batches, e.g. 6 or 3,6")
    ap.add_argument("--timeout", type=float, default=1200.0,
                    help="Hard limit for one batch, in seconds (default: 1200)")
    ap.add_argument("--test-timeout", type=float, default=180.0,
                    help="Limit for one test, in seconds (0 disables; "
                         "default: 180)")
    ap.add_argument("--no-balance", action="store_true",
                    help="Ignore recorded durations and interleave by file")
    ap.add_argument("path", nargs="?", default="tests")
    args = ap.parse_args()

    files = _collect(args.path)
    if not files:
        print(f"no test files under {args.path}", file=sys.stderr)
        return 1
    n = max(1, min(args.batches, len(files)))
    chunks = _chunks(files, n, _load_durations(), not args.no_balance)

    selected: set[int] | None = None
    if args.only:
        try:
            selected = {int(x) for x in re.split(r"[,\s]+", args.only.strip())
                        if x}
        except ValueError:
            ap.error("--only expects batch numbers, e.g. --only 6 or 3,6")
        if not selected or any(i < 1 or i > n for i in selected):
            ap.error(f"--only batch numbers must be between 1 and {n}")

    totals: dict[str, int] = {}
    crashed: list[str] = []
    timed_out: list[str] = []
    durations = _load_durations()
    t0 = time.monotonic()

    env = dict(os.environ, QT_QPA_PLATFORM=os.environ.get(
        "QT_QPA_PLATFORM", "offscreen"))
    # pytest.ini's pythonpath= is applied after -p plugins are imported, so
    # put the repo root on PYTHONPATH explicitly for scripts.pytest_hang_guard.
    env["PYTHONPATH"] = os.pathsep.join(
        [str(Path.cwd()), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    _LOG_DIR.mkdir(parents=True, exist_ok=True)

    for i, chunk in enumerate(chunks, 1):
        if selected is not None and i not in selected:
            continue
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "--durations=0", f"--junitxml={_LOG_DIR / f'batch-{i:02d}.xml'}"]
        if args.marker:
            cmd += ["-m", args.marker]
        if args.test_timeout > 0:
            env["INGETRAZO_TEST_TIMEOUT"] = str(args.test_timeout)
            cmd += ["-p", "scripts.pytest_hang_guard"]
        else:
            env.pop("INGETRAZO_TEST_TIMEOUT", None)

        log_path = _LOG_DIR / f"batch-{i:02d}.log"
        expired = False
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            popen_kwargs = {}
            if os.name != "nt":
                popen_kwargs["start_new_session"] = True
            proc = subprocess.Popen(cmd + chunk, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, **popen_kwargs)
            try:
                rc = proc.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                expired = True
                _kill_tree(proc)
                rc = proc.returncode
        text = log_path.read_text(encoding="utf-8", errors="replace")
        durations.update(_durations_from_log(text))
        lines = [ln for ln in text.splitlines() if ln.strip()]
        last = lines[-1] if lines else ""
        for num, kind in _COUNT.findall(last):
            kind = {"error": "errors", "warning": "warnings"}.get(kind, kind)
            totals[kind] = totals.get(kind, 0) + int(num)

        status = f"batch {i}/{n}: {last}" if last else f"batch {i}/{n}: no output"
        if expired or rc == 3:
            where = next((ln.strip() for ln in reversed(lines)
                          if ln.startswith("HANG GUARD:")), "unknown test")
            timed_out.append(f"batch {i} ({where})")
            sys.stderr.write(text[-4000:] + "\n")
            status += "  [TIMEOUT]"
        elif rc not in (0, 1, 5):
            crashed.append(f"batch {i} (exit {rc})")
            sys.stderr.write(text[-6000:] + "\n")
            status += "  [CRASHED]"
        elif rc == 1:
            # The failures' own report too: a test that fails once in a
            # while must leave its reason behind, not only its name.
            a = text.find("= FAILURES =")
            b = text.find("short test summary")
            if a >= 0:
                head = text.rfind("\n", 0, a) + 1
                sys.stderr.write(text[head:b if b > a else None][-20000:])
            sys.stderr.write("\n".join(ln for ln in lines
                                       if ln.startswith(("FAILED", "ERROR")))
                             + "\n")
        print(status + f"  ({log_path})", file=sys.stderr)

    if selected is None:
        _save_durations(durations)

    order = ("failed", "passed", "skipped", "xfailed", "xpassed", "errors",
             "deselected", "warnings")
    parts = [f"{totals[k]} {k}" for k in order if totals.get(k)]
    parts += [f"TIMEOUT: {t}" for t in timed_out]
    parts += [f"CRASHED: {c}" for c in crashed]
    print(", ".join(parts) + f" in {time.monotonic() - t0:.0f}s "
          f"({len(selected) if selected else n} batches)")
    return 1 if totals.get("failed") or totals.get("errors") or crashed \
        or timed_out else 0


if __name__ == "__main__":
    sys.exit(main())
