# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Drag the internal dividers of a continuous wardrobe directly in 3D.

The filter only claims the mouse when the cursor is over one of the vertical
handles drawn on the internal dividers of the selected ``armario_continuo``
module. Everything else is left to the regular magnetic module drag.

The rule itself (clamping, snapping, new widths) lives in
:mod:`domain.wardrobe_drag`; this module is just the viewport glue: hit-test the
handle, project the cursor onto the run's drag plane, draw a preview and call
``commit`` with the new spec when the mouse is released. The host rebuilds the
module through the sidebar controller, so the edit is a single Undo step.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QVector3D

from ..domain.bounds import get_entity_world_bounds
from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_drag import (
    SNAP_STEP_MM,
    DividerDragResult,
    divider_handles_mm,
    resolve_divider_drag,
)
from ..domain.wardrobe_rules import DEFAULT_MIN_BAY_MM
from ..integrations import platform as host

logger = logging.getLogger("trazomob.divider_drag")

#: Builder type whose dividers can be dragged.
RUN_BUILDER_TYPE = "armario_continuo"
#: Pixels around the handle line that still count as a hit.
DEFAULT_HIT_PX = 14.0


@dataclass(frozen=True)
class DividerHandle:
    """Vertical line placed on one internal divider of a run."""

    index: int
    boundary_mm: float
    bottom: QVector3D
    top: QVector3D
    axis: tuple[float, float]


@dataclass(frozen=True)
class _RunFrame:
    axis: tuple[float, float]
    left: float
    perp_center: float
    z0: float
    z1: float


def is_run_module(group: Any) -> bool:
    """Whether *group* was produced by the continuous wardrobe builder."""
    ext = getattr(group, "ext", None)
    if not isinstance(ext, dict):
        return False
    module = ext.get("trazomob_module")
    if not isinstance(module, dict):
        return False
    return str(module.get("tipo") or "").lower() == RUN_BUILDER_TYPE


def selected_run_module(viewport: Any) -> Any | None:
    """The selected continuous wardrobe, if exactly one is selected."""
    scene = getattr(viewport, "scene", None)
    selection = getattr(scene, "selection", None) if scene is not None else None
    if not selection:
        return None
    for entity in selection:
        if is_run_module(entity):
            return entity
    return None


def module_spec(group: Any) -> WardrobeSpec | None:
    """Read the ``WardrobeSpec`` stored in a run module."""
    ext = getattr(group, "ext", None)
    if not isinstance(ext, dict):
        return None
    module = ext.get("trazomob_module")
    if not isinstance(module, dict):
        return None
    stored = module.get("wardrobe")
    if isinstance(stored, dict) and stored.get("bays"):
        return WardrobeSpec.from_dict(stored)
    params = dict(module)
    params.setdefault("tipo", RUN_BUILDER_TYPE)
    return WardrobeSpec.from_module_params(params)


def _run_frame(group: Any) -> _RunFrame | None:
    bounds = get_entity_world_bounds(group)
    if bounds is None:
        return None
    min_x, max_x, min_y, max_y, min_z, max_z = bounds
    if (max_x - min_x) >= (max_y - min_y):
        return _RunFrame(
            axis=(1.0, 0.0), left=min_x, perp_center=(min_y + max_y) * 0.5,
            z0=min_z, z1=max_z)
    return _RunFrame(
        axis=(0.0, 1.0), left=min_y, perp_center=(min_x + max_x) * 0.5,
        z0=min_z, z1=max_z)


def divider_handles(group: Any, spec: WardrobeSpec | None = None) -> list[DividerHandle]:
    """World-space drag handles for every physical divider of *group*."""
    wardrobe = spec or module_spec(group)
    frame = _run_frame(group)
    if wardrobe is None or frame is None:
        return []

    height = max(0.05, frame.z1 - frame.z0)
    z_bottom = frame.z0 + height * 0.15
    z_top = frame.z0 + height * 0.85
    handles: list[DividerHandle] = []
    for index, boundary_mm in divider_handles_mm(wardrobe):
        offset = frame.left + float(boundary_mm) / 1000.0
        if frame.axis[0]:
            bottom = QVector3D(offset, frame.perp_center, z_bottom)
            top = QVector3D(offset, frame.perp_center, z_top)
        else:
            bottom = QVector3D(frame.perp_center, offset, z_bottom)
            top = QVector3D(frame.perp_center, offset, z_top)
        handles.append(DividerHandle(
            index=index, boundary_mm=float(boundary_mm),
            bottom=bottom, top=top, axis=frame.axis))
    return handles


def _project(viewport: Any, point: QVector3D) -> tuple[float, float] | None:
    project = getattr(viewport, "world_to_pixel", None)
    if not callable(project):
        return None
    try:
        pixel = project(point)
    except Exception:  # noqa: BLE001 - a host without projection simply misses
        return None
    if pixel is None:
        return None
    try:
        return (float(pixel[0]), float(pixel[1]))
    except (TypeError, IndexError, ValueError):
        return None


def _segment_distance_px(
    point: QPointF,
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    px, py = float(point.x()), float(point.y())
    ax, ay = start
    bx, by = end
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    if length2 <= 1e-9:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = ((px - ax) * dx + (py - ay) * dy) / length2
    t = min(1.0, max(0.0, t))
    cx, cy = ax + t * dx, ay + t * dy
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def handle_at(
    viewport: Any,
    handles: Iterable[DividerHandle],
    pos: QPointF,
    *,
    hit_px: float = DEFAULT_HIT_PX,
) -> DividerHandle | None:
    """Nearest handle whose projected line is within *hit_px* pixels."""
    best: DividerHandle | None = None
    best_distance = float(hit_px)
    for handle in handles:
        start = _project(viewport, handle.bottom)
        end = _project(viewport, handle.top)
        if start is None or end is None:
            continue
        distance = _segment_distance_px(pos, start, end)
        if distance <= best_distance:
            best_distance = distance
            best = handle
    return best


def _ray_plane(
    orig: QVector3D,
    dirc: QVector3D,
    point: QVector3D,
    normal: QVector3D,
) -> QVector3D | None:
    denom = QVector3D.dotProduct(dirc, normal)
    if abs(denom) < 1e-6:
        return None
    distance = QVector3D.dotProduct(point - orig, normal) / denom
    if distance <= 0.0:
        return None
    return orig + dirc * distance


class DividerDragController(QObject):
    """Event filter that drags the dividers of a selected continuous wardrobe."""

    def __init__(
        self,
        viewport: Any,
        *,
        commit: Callable[[WardrobeSpec], None] | None = None,
        snap_step_mm: float = SNAP_STEP_MM,
        min_bay_mm: float = DEFAULT_MIN_BAY_MM,
        hit_px: float = DEFAULT_HIT_PX,
        snap_candidates_mm: Iterable[float] | None = None,
    ) -> None:
        super().__init__(parent=viewport)
        self.viewport = viewport
        self.commit = commit
        self.snap_step_mm = float(snap_step_mm)
        self.min_bay_mm = float(min_bay_mm)
        self.hit_px = float(hit_px)
        self.snap_candidates_mm = list(snap_candidates_mm or ())

        self._module: Any | None = None
        self._spec: WardrobeSpec | None = None
        self._handle: DividerHandle | None = None
        self._plane_origin: QVector3D | None = None
        self._press_projection: float = 0.0
        self._preview: DividerDragResult | None = None

        host.register_viewport_overlay(viewport, self._draw_overlay)
        installer = getattr(viewport, "installEventFilter", None)
        if callable(installer):
            installer(self)

    # -- public state -----------------------------------------------------
    @property
    def dragging(self) -> bool:
        return self._handle is not None

    @property
    def preview(self) -> DividerDragResult | None:
        return self._preview

    def handles(self) -> list[DividerHandle]:
        module = selected_run_module(self.viewport)
        if module is None:
            return []
        return divider_handles(module)

    # -- drag lifecycle ---------------------------------------------------
    def handle_at(self, pos: QPointF) -> DividerHandle | None:
        return handle_at(self.viewport, self.handles(), pos, hit_px=self.hit_px)

    def begin_drag(self, handle: DividerHandle, pos: QPointF) -> bool:
        module = selected_run_module(self.viewport)
        spec = module_spec(module) if module is not None else None
        frame = _run_frame(module) if module is not None else None
        hit = self._plane_hit(pos, handle)
        if module is None or spec is None or frame is None or hit is None:
            return False
        self._module = module
        self._spec = spec
        self._handle = handle
        self._plane_origin = hit
        self._press_projection = hit.x() if handle.axis[0] else hit.y()
        self._preview = None
        return True

    def drag_to(self, pos: QPointF) -> bool:
        if self._handle is None or self._spec is None:
            return False
        hit = self._plane_hit(pos, self._handle)
        if hit is None:
            return False
        projection = hit.x() if self._handle.axis[0] else hit.y()
        delta_mm = (projection - self._press_projection) * 1000.0
        self._preview = resolve_divider_drag(
            self._spec,
            self._handle.index,
            delta_mm,
            min_bay_mm=self.min_bay_mm,
            step_mm=self.snap_step_mm,
            candidates=self.snap_candidates_mm,
        )
        update = getattr(self.viewport, "update", None)
        if callable(update) and self._preview is not None:
            update()
        return True

    def finish_drag(self) -> bool:
        result = self._preview
        self._reset()
        if result is not None and result.changed and self.commit is not None:
            self.commit(result.spec)
        update = getattr(self.viewport, "update", None)
        if callable(update):
            update()
        return result is not None

    def cancel_drag(self) -> None:
        self._reset()
        update = getattr(self.viewport, "update", None)
        if callable(update):
            update()

    def _reset(self) -> None:
        self._module = None
        self._spec = None
        self._handle = None
        self._plane_origin = None
        self._preview = None

    def _plane_hit(
        self, pos: QPointF, handle: DividerHandle,
    ) -> QVector3D | None:
        try:
            orig, dirc = host.viewport_pixel_to_ray(
                self.viewport, float(pos.x()), float(pos.y()))
        except Exception:  # noqa: BLE001 - host without ray casting
            return None
        if orig is None or dirc is None:
            return None
        # Vertical plane that contains the divider line and faces the camera:
        # its normal is the run's perpendicular axis.
        normal = QVector3D(-handle.axis[1], handle.axis[0], 0.0)
        point = self._plane_origin if self._plane_origin is not None else handle.bottom
        return _ray_plane(orig, dirc, point, normal)

    # -- Qt event filter --------------------------------------------------
    def eventFilter(self, obj: Any, event: Any) -> bool:
        etype = event.type()
        if etype == QEvent.MouseButtonPress:
            if getattr(event, "button", lambda: None)() != Qt.LeftButton:
                return False
            pos = event.position()
            handle = self.handle_at(pos)
            if handle is None:
                return False
            return self.begin_drag(handle, pos)
        if etype == QEvent.MouseMove and self.dragging:
            return self.drag_to(event.position())
        if etype == QEvent.MouseButtonRelease and self.dragging:
            if getattr(event, "button", lambda: None)() != Qt.LeftButton:
                return False
            self.finish_drag()
            return True
        if (etype == QEvent.KeyPress and self.dragging
                and event.key() == Qt.Key_Escape):
            self.cancel_drag()
            return True
        return False

    # -- preview overlay --------------------------------------------------
    def _draw_overlay(self, vp: Any, painter: QPainter) -> None:
        if vp is not None and self.viewport is not None and vp is not self.viewport:
            return
        result = self._preview
        handle = self._handle
        if result is None or handle is None:
            return
        delta = result.boundary_mm - handle.boundary_mm
        shift = QVector3D(
            handle.axis[0] * delta / 1000.0,
            handle.axis[1] * delta / 1000.0,
            0.0,
        )
        start = _project(self.viewport, handle.bottom + shift)
        end = _project(self.viewport, handle.top + shift)
        if start is None or end is None:
            return
        clamped = result.clamped
        color = QColor(234, 88, 12, 240) if clamped else QColor(124, 58, 237, 240)
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            pen = QPen(color, 3.0, Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(QPointF(*start), QPointF(*end))
            label = f"{result.boundary_mm:.0f} mm"
            font = QFont()
            font.setPointSize(9)
            font.setBold(True)
            painter.setFont(font)
            mid = QPointF((start[0] + end[0]) * 0.5, (start[1] + end[1]) * 0.5)
            painter.setPen(color)
            painter.drawText(mid + QPointF(8.0, -8.0), label)
        finally:
            painter.restore()

    def cleanup(self) -> None:
        host.unregister_viewport_overlay(self.viewport, self._draw_overlay)
        remover = getattr(self.viewport, "removeEventFilter", None)
        if callable(remover):
            try:
                remover(self)
            except Exception:
                logger.debug("filtro de divisórias já removido", exc_info=True)
        self._reset()
