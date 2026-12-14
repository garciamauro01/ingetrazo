# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Front-elevation thumbnails for the wardrobe composition library.

The catalog cards need a recognisable picture of every composition. Instead of
one hand-drawn icon per card, the thumbnail is derived from the ``WardrobeSpec``
itself: the bays, the dividers, the maleiro and the stacked zones (shelves,
drawers, rods, shoe racks). The same drawing is used at runtime and to generate
the PNGs in ``assets/composicoes``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QPixmap

from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_rules import run_layout_mm

#: Folder holding the pre-rendered composition PNGs.
COMPOSITION_THUMB_DIR = Path(__file__).resolve().parents[1] / "assets" / "composicoes"


def _spec_of(item: dict[str, Any] | None) -> WardrobeSpec | None:
    if not isinstance(item, dict):
        return None
    data = item.get("wardrobe_spec") or item.get("wardrobe")
    if not isinstance(data, dict) or not data.get("bays"):
        return None
    return WardrobeSpec.from_dict(data)


def _draw_zone(
    painter: QPainter,
    zone: Any,
    x: float,
    width: float,
    y_bottom: float,
    height: float,
    scale: float,
) -> None:
    if width <= 1.0 or height <= 1.0:
        return
    kind = str(getattr(zone, "kind", "") or "").strip().lower()
    accent = QColor("#7C3AED")
    detail = QColor("#64748B")

    if kind == "drawers":
        count = max(1, int(getattr(zone, "drawers", 0) or 1))
        drawer_h = height / count
        for index in range(count):
            top = y_bottom - (index + 1) * drawer_h
            painter.setPen(QPen(QColor("#94A3B8"), 0.8))
            painter.setBrush(QBrush(QColor("#F8FAFC")))
            painter.drawRect(QRectF(x + 1.0, top + 0.5, width - 2.0, drawer_h - 1.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(accent))
            handle_w = max(3.0, width * 0.28)
            painter.drawRect(QRectF(
                x + (width - handle_w) * 0.5,
                top + drawer_h * 0.5 - 0.8,
                handle_w, 1.6,
            ))
        return

    if kind == "shelves":
        count = max(0, int(getattr(zone, "shelves", 0) or 0))
        painter.setPen(QPen(QColor("#94A3B8"), 0.9))
        for index in range(1, count + 1):
            y = y_bottom - height * index / (count + 1)
            painter.drawLine(QPointF(x + 1.0, y), QPointF(x + width - 1.0, y))
        return

    if kind == "shoe":
        count = max(1, int(getattr(zone, "shelves", 0) or 3))
        painter.setPen(QPen(detail, 0.8))
        for index in range(count):
            y = y_bottom - height * (index + 0.5) / count
            painter.drawLine(QPointF(x + 2.0, y - 1.0), QPointF(x + width - 2.0, y + 1.0))
        return

    if kind == "hanging":
        painter.setPen(QPen(QColor("#334155"), 1.2))
        rod_y = y_bottom - height * 0.22
        painter.drawLine(QPointF(x + 2.0, rod_y), QPointF(x + width - 2.0, rod_y))
        painter.setBrush(QBrush(accent))
        painter.setPen(Qt.NoPen)
        hangers = max(1, int(width / 8.0))
        for index in range(hangers):
            hx = x + (index + 0.5) * width / hangers
            painter.drawPolygon([
                QPointF(hx - 2.0, rod_y),
                QPointF(hx + 2.0, rod_y),
                QPointF(hx, rod_y + max(4.0, height * 0.18)),
            ])
        return

    # empty: nothing else to draw
    return


def composition_pixmap(spec: WardrobeSpec, size: int = 130) -> QPixmap:
    """Draw a schematic front elevation of *spec* into a square pixmap."""
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, True)

    # Card background and frame.
    margin = size * 0.04
    painter.setPen(QPen(QColor("#CBD5E1"), 1.2))
    painter.setBrush(QBrush(QColor("#F8FAFC")))
    painter.drawRoundedRect(
        QRectF(margin, margin, size - 2 * margin, size - 2 * margin),
        size * 0.06, size * 0.06)

    area = QRectF(size * 0.12, size * 0.12, size * 0.76, size * 0.76)
    width_mm = max(1.0, float(spec.width_mm))
    height_mm = max(1.0, float(spec.height_mm))
    scale = min(area.width() / width_mm, area.height() / height_mm)

    run_w = width_mm * scale
    run_h = height_mm * scale
    x0 = area.center().x() - run_w * 0.5
    y_bottom = area.center().y() + run_h * 0.5
    y_top = y_bottom - run_h

    layout = run_layout_mm(spec)
    plinth = max(0.0, float(spec.plinth_mm)) * scale
    top_zone = max(0.0, float(spec.bays[0].top_zone_mm)) * scale if spec.bays else 0.0
    content_bottom = y_bottom - plinth
    content_top = y_top + top_zone

    # Carcass outline and plinth.
    painter.setPen(QPen(QColor("#334155"), 1.4))
    painter.setBrush(QBrush(QColor("#FFFFFF")))
    painter.drawRect(QRectF(x0, y_top, run_w, run_h - plinth))
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(QColor("#94A3B8")))
    painter.drawRect(QRectF(x0, y_bottom - plinth, run_w, plinth))

    # Internal dividers and per-bay content.
    painter.setPen(QPen(QColor("#334155"), 1.1))
    for boundary in layout["boundaries"]:
        x = x0 + float(boundary) * scale
        painter.drawLine(QPointF(x, y_top), QPointF(x, content_bottom))

    for index, bay in enumerate(spec.bays):
        if index >= len(layout["widths"]):
            break
        bay_x = x0 + float(layout["origins"][index]) * scale
        bay_w = float(layout["widths"][index]) * scale
        zones = list(bay.interior)
        content_h = max(1.0, content_bottom - content_top)
        if not zones:
            continue

        # Explicit heights win; the rest share what is left, bottom to top.
        explicit = 0.0
        for zone in zones:
            height = getattr(zone, "height_mm", None)
            if height:
                explicit += float(height)
        remaining = max(0.0, content_h - explicit * scale)
        free = [zone for zone in zones
                if not getattr(zone, "height_mm", None)]
        free_h = remaining / len(free) if free else 0.0

        cursor = content_bottom
        for zone in zones:
            height = getattr(zone, "height_mm", None)
            zone_h = float(height) * scale if height else free_h
            zone_h = min(zone_h, cursor - content_top)
            if zone_h <= 0.0:
                continue
            top = cursor - zone_h
            if getattr(zone, "mirror", False):
                painter.setPen(QPen(QColor("#38BDF8"), 1.0))
                painter.setBrush(QBrush(QColor("#E0F2FE")))
                painter.drawRect(QRectF(
                    bay_x + 1.5, top + 1.5, max(0.0, bay_w - 3.0),
                    max(0.0, zone_h - 3.0)))
            _draw_zone(painter, zone, bay_x, bay_w, cursor, zone_h, scale)
            if getattr(zone, "led", False):
                painter.setPen(QPen(QColor("#FBBF24"), 1.4))
                painter.drawLine(QPointF(bay_x + 2.0, top + 1.0),
                                QPointF(bay_x + bay_w - 2.0, top + 1.0))
            cursor = top

        # Maleiro shelf at the top of the content area.
        if top_zone > 1.0:
            painter.setPen(QPen(QColor("#94A3B8"), 0.9))
            painter.drawLine(QPointF(bay_x + 1.0, content_top),
                             QPointF(bay_x + bay_w - 1.0, content_top))

    painter.end()
    return pix


def composition_thumbnail_path(module_id: str) -> Path:
    return COMPOSITION_THUMB_DIR / f"{module_id}.png"


def get_composition_thumbnail(module_id: str) -> QIcon | None:
    """Thumbnail for a composition card: the PNG on disk, else a vector draw."""
    path = composition_thumbnail_path(str(module_id))
    if path.exists():
        return QIcon(str(path))

    from ..domain.catalog import buscar_modulo

    item = buscar_modulo(str(module_id), incluir_usuario=False)
    spec = _spec_of(item)
    if spec is None:
        return None
    return QIcon(composition_pixmap(spec))


def write_composition_png(
    spec: WardrobeSpec,
    module_id: str,
    size: int = 256,
) -> Path:
    """Render *spec* to ``assets/composicoes/<module_id>.png`` and return it."""
    COMPOSITION_THUMB_DIR.mkdir(parents=True, exist_ok=True)
    path = composition_thumbnail_path(module_id)
    composition_pixmap(spec, size=size).save(str(path), "PNG")
    return path
