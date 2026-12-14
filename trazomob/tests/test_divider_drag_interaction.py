# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Tests for the 3D divider handles of a continuous wardrobe."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QVector3D
from PySide6.QtWidgets import QApplication, QWidget

from core.scene import Scene
from trazomob.builders.cabinet import CabinetBuilder
from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
from trazomob.interaction.divider_drag import (
    DividerDragController,
    divider_handles,
    handle_at,
    module_spec,
    selected_run_module,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


class _DividerViewport(QWidget):
    """Orthographic dummy viewport: 1000 px per metre, 100 px margin."""

    def __init__(self, scene: Scene) -> None:
        super().__init__()
        self.scene = scene
        self._ext_overlays = []

    def world_to_pixel(self, point):
        return (100.0 + float(point.x()) * 1000.0,
                500.0 - float(point.z()) * 1000.0)

    def _pixel_to_ray(self, x: float, y: float):
        x_world = (float(x) - 100.0) / 1000.0
        return (QVector3D(x_world, -1.0, 1.0), QVector3D(0.0, 1.0, 0.0))


def _scene_with_run() -> tuple[Scene, object]:
    spec = WardrobeSpec(
        width_mm=2700.0,
        height_mm=2400.0,
        depth_mm=600.0,
        side_panel_mm=18.0,
        bays=[
            BaySpec(interior=[ZoneSpec("hanging")]) for _ in range(3)
        ],
        fronts="sliding",
    )
    module = CabinetBuilder.build_module_group({
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    })
    scene = Scene()
    scene.groups.append(module)
    scene.selection = {module}
    return scene, module


def test_handles_follow_the_shared_dividers(qapp):
    _scene, module = _scene_with_run()
    handles = divider_handles(module)

    assert [handle.index for handle in handles] == [0, 1]
    assert handles[0].boundary_mm == pytest.approx(903.0)
    assert handles[0].axis == (1.0, 0.0)
    # The handle sits on the divider plane (x = left edge + boundary).
    assert handles[0].bottom.x() == pytest.approx(0.903)
    assert handles[0].top.z() > handles[0].bottom.z()


def test_selected_run_module_and_spec_are_read_from_the_scene(qapp):
    scene, module = _scene_with_run()
    scene.selection = {module}

    vp = _DividerViewport(scene)
    assert selected_run_module(vp) is module
    spec = module_spec(module)
    assert spec is not None
    assert len(spec.bays) == 3
    assert spec.width_mm == pytest.approx(2700.0)


def test_hit_test_finds_the_nearest_handle_only(qapp):
    scene, module = _scene_with_run()
    vp = _DividerViewport(scene)
    handles = divider_handles(module)

    near = QPointF(*vp.world_to_pixel(handles[0].bottom))
    assert handle_at(vp, handles, near) is handles[0]

    far = QPointF(near.x() + 400.0, near.y())
    assert handle_at(vp, handles, far) is None


def test_dragging_a_divider_commits_a_new_spec(qapp):
    scene, _module = _scene_with_run()
    vp = _DividerViewport(scene)
    committed: list[WardrobeSpec] = []
    controller = DividerDragController(vp, commit=committed.append)

    handle = controller.handles()[0]
    start = QPointF(*vp.world_to_pixel(handle.bottom))
    assert controller.begin_drag(handle, start) is True

    # 100 px = 100 mm to the right; the boundary snaps onto the grid.
    assert controller.drag_to(QPointF(start.x() + 100.0, start.y())) is True
    assert controller.preview is not None
    assert controller.preview.boundary_mm == pytest.approx(1000.0)

    assert controller.finish_drag() is True
    assert len(committed) == 1
    assert committed[0].bays[0].width_mm == pytest.approx(973.0)
    assert committed[0].bays[1].width_mm == pytest.approx(779.0)
    assert controller.dragging is False


def test_releasing_without_movement_does_not_commit(qapp):
    scene, _module = _scene_with_run()
    vp = _DividerViewport(scene)
    committed: list[WardrobeSpec] = []
    controller = DividerDragController(vp, commit=committed.append)

    handle = controller.handles()[0]
    start = QPointF(*vp.world_to_pixel(handle.bottom))
    controller.begin_drag(handle, start)
    assert controller.preview is None

    controller.finish_drag()
    assert committed == []


def test_cancel_discards_the_preview_and_registers_an_overlay(qapp):
    scene, _module = _scene_with_run()
    vp = _DividerViewport(scene)
    committed: list[WardrobeSpec] = []
    controller = DividerDragController(vp, commit=committed.append)

    assert controller._draw_overlay in vp._ext_overlays

    handle = controller.handles()[0]
    start = QPointF(*vp.world_to_pixel(handle.bottom))
    controller.begin_drag(handle, start)
    controller.drag_to(QPointF(start.x() + 90.0, start.y()))
    controller.cancel_drag()

    assert controller.preview is None
    assert committed == []

    controller.cleanup()
    assert controller._draw_overlay not in vp._ext_overlays
