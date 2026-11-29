# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""Histórico de renders e o botão «Abrir no Blender»."""
from __future__ import annotations

import json

from PySide6.QtGui import QPixmap

from trazomob.render import history


def test_list_renders_reads_job_and_files(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "renders_root", lambda: tmp_path)
    older = tmp_path / "20261129-140000"
    newer = tmp_path / "20261129-141000"
    older.mkdir()
    newer.mkdir()
    (older / "job.json").write_text(json.dumps({
        "preset": "dia", "engine": "cycles", "width": 1920, "height": 1080,
    }), encoding="utf-8")
    (older / "render_trazomob.png").write_bytes(b"png")
    (newer / "job.json").write_text("{ quebrado", encoding="utf-8")
    (newer / "cena_marcenaria_trazomob.blend").write_bytes(b"blend")
    (tmp_path / "20261129-142000.txt").write_text("não é pasta", encoding="utf-8")

    entries = history.list_renders()
    assert [e.stamp for e in entries] == ["20261129-141000", "20261129-140000"]
    assert entries[0].blend is not None and entries[0].image is None
    assert entries[0].job == {}
    assert entries[1].image is not None and entries[1].blend is None
    assert entries[1].job["preset"] == "dia"


def test_history_dialog_emits_selected_image(qapp, tmp_path, monkeypatch):
    from trazomob.render.dialog import RenderHistoryDialog

    folder = tmp_path / "20261129-140000"
    folder.mkdir()
    image = folder / history.RENDER_NAME
    assert QPixmap(1, 1).save(str(image), "PNG")
    entry = history.RenderEntry(folder=folder, image=image, blend=None,
                                job={"preset": "dia", "engine": "cycles"})
    monkeypatch.setattr(history, "list_renders", lambda: [entry])

    dlg = RenderHistoryDialog()
    received = []
    dlg.image_selected.connect(received.append)
    assert dlg.list.count() == 1
    assert "dia" in dlg.list.item(0).text()
    dlg.list.setCurrentRow(0)
    dlg._view_image()
    assert received == [str(image)]
    dlg.close()


def test_history_dialog_emits_selected_blend(qapp, tmp_path, monkeypatch):
    from trazomob.render.dialog import RenderHistoryDialog

    folder = tmp_path / "20261129-141000"
    folder.mkdir()
    blend = folder / history.BLEND_NAME
    blend.write_bytes(b"blend")
    entry = history.RenderEntry(folder=folder, image=None, blend=blend, job={})
    monkeypatch.setattr(history, "list_renders", lambda: [entry])

    dlg = RenderHistoryDialog()
    received = []
    dlg.blend_selected.connect(received.append)
    dlg.list.setCurrentRow(0)
    assert dlg.btn_blend.isEnabled()
    dlg._open_blend()
    assert received == [str(blend)]
    dlg.close()


def test_open_in_blender_prepares_the_current_scene(qapp, monkeypatch):
    from trazomob.render.dialog import TrazoMobRenderDialog

    class _Camera:
        two_point = False

    class _Scene:
        selection = []
        saved_views = []
        groups = []
        materials = {}
        plugin_data = None

    class _Viewport:
        camera = _Camera()
        scene = _Scene()

        def width(self):
            return 800

        def height(self):
            return 600

    dlg = TrazoMobRenderDialog(_Viewport())
    calls = []
    monkeypatch.setattr(
        dlg._engine, "start_render", lambda **kw: calls.append(kw) or True)
    monkeypatch.setattr(
        dlg._engine, "get_blender_executable", lambda: "blender.exe")
    # Mesmo com uma imagem antiga na tela, o botão não deve reabrir o .blend
    # antigo: ele prepara a cena atual como o botão Render faz.
    dlg._current_image_path = "D:/antigo/render_trazomob.png"
    dlg._open_in_blender()

    assert len(calls) == 1
    assert calls[0]["prepare_only"] is True
    assert calls[0]["scene"] is dlg.viewport.scene
    assert calls[0]["camera"] is dlg.viewport.camera
    dlg.close()
