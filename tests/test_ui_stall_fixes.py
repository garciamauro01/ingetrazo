# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""The two UI stalls from the 29-11 freeze log: autosave firing inside an
open, and a full gc.collect() at the end of it. Neither test needs a real
document or a real collection."""
from __future__ import annotations

import gc
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

_app = QApplication.instance() or QApplication([])


def test_open_pauses_and_restores_the_autosave_timer(monkeypatch, tmp_path):
    from pathlib import Path

    from views.main_window import MainWindow

    win = MainWindow()
    timer = win._autosave_timer
    timer.start(300_000)
    seen = []

    def fake_open(path, suffix):
        seen.append(timer.isActive())
        return True

    monkeypatch.setattr(win, "_open_path_here_now", fake_open)
    try:
        assert win._open_path_here(Path(tmp_path) / "x.igz", ".igz") is True
        assert seen == [False]              # paused while the reader runs
        assert timer.isActive() is True     # and back afterwards
    finally:
        timer.stop()
        win._saved_version = win.viewport.scene.version
        win.close()


def test_settle_heap_schedules_collection_instead_of_blocking(monkeypatch):
    from views.main_window import MainWindow

    win = MainWindow()
    scheduled, collected = [], []
    monkeypatch.setattr(QTimer, "singleShot",
                        staticmethod(lambda *a, **kw: scheduled.append((a, kw))))
    monkeypatch.setattr(gc, "collect", lambda: collected.append(1))
    win._heap_collect_pending = False
    try:
        win.settle_heap()
        win.settle_heap()                   # one callback, not two
        assert collected == []              # no GC on the UI thread here
        assert len(scheduled) == 1
        assert scheduled[0][0][2] == win._collect_after_load
        assert win._heap_collect_pending is True
    finally:
        monkeypatch.undo()
        win._saved_version = win.viewport.scene.version
        win.close()


def test_deferred_collection_respects_a_disabled_collector(monkeypatch):
    from views.main_window import MainWindow

    win = MainWindow()
    collected = []
    monkeypatch.setattr(gc, "collect", lambda: collected.append(1))
    monkeypatch.setattr(gc, "isenabled", lambda: False)
    win._heap_collect_pending = True
    try:
        win._collect_after_load()
        assert collected == []          # explicit collect would run anyway
        assert win._heap_collect_pending is False
    finally:
        monkeypatch.undo()
        win._saved_version = win.viewport.scene.version
        win.close()
