# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""Last-resort guard for tests that hang inside Qt's event loop.

Loaded by ``scripts/pytest_batches.py`` with ``-p scripts.pytest_hang_guard``
whenever INGETRAZO_TEST_TIMEOUT is set. A ``-q`` run cannot tell which test was
in flight when the process stopped; this prints the node id and every thread
stack before terminating the worker so the batch runner can record a TIMEOUT
and carry on with the next batch.
"""
from __future__ import annotations

import faulthandler
import os
import sys
import threading

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    try:
        timeout = float(os.environ.get("INGETRAZO_TEST_TIMEOUT", "0") or 0)
    except ValueError:
        timeout = 0.0
    timer = None
    if timeout > 0:
        def _expired():
            sys.stderr.write(
                f"\nHANG GUARD: {item.nodeid} exceeded {timeout:g}s\n")
            sys.stderr.flush()
            faulthandler.dump_traceback(file=sys.stderr, all_threads=True)
            sys.stderr.flush()
            # No pytest finalizers: they are exactly what may be stuck. The
            # parent sees exit 3 and logs the batch as a timeout, not a crash.
            os._exit(3)

        timer = threading.Timer(timeout, _expired)
        timer.daemon = True
        timer.start()
    try:
        yield
    finally:
        if timer is not None:
            timer.cancel()
