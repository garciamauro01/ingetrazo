# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Per-zone hardware and drilling for a continuous wardrobe.

The generic inference in :mod:`domain.hardware` reads flat module parameters,
which cannot express "bay 2 has four drawers above a rod". This module walks the
``WardrobeSpec`` instead and produces, per bay and per stacked zone:

* :class:`HardwareItem` rows with the real catalog key, quantity and a
  ``posicao`` describing the bay/zone they belong to;
* :class:`MachiningOp` rows for drawer slides, shelf pins and hinge cups,
  prefixed with the bay/zone so the cut list and the CNC export stay readable.

No scene, no builders: the run builder and the production layer can consume the
same functions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .hardware import HARDWARE_CATALOG, HardwareItem
from .machining import (
    MachiningOp,
    make_hinge_cup_holes,
    make_shelf_side_holes,
    make_slide_runner_holes,
)
from .wardrobe import WardrobeSpec
from .wardrobe_rules import auto_door_count, run_layout_mm

#: Nominal height used to place drawer slide holes when the zone has no height.
DRAWER_PITCH_MM = 160.0


@dataclass(frozen=True)
class ZoneBand:
    """A stacked zone placed inside a bay, in millimetres from the bay floor."""

    bay: int
    zone_index: int
    kind: str
    z0_mm: float
    z1_mm: float


def zone_bands(spec: WardrobeSpec) -> list[ZoneBand]:
    """Place every zone of every bay from the bay floor upwards."""
    bands: list[ZoneBand] = []
    plinth = max(0.0, float(spec.plinth_mm))
    for bay_index, bay in enumerate(spec.bays):
        top_zone = max(0.0, float(bay.top_zone_mm))
        content_h = max(0.0, float(spec.height_mm) - plinth - top_zone)
        zones = list(bay.interior)
        if not zones:
            continue
        explicit = sum(
            float(zone.height_mm) for zone in zones if zone.height_mm)
        free = [zone for zone in zones if not zone.height_mm]
        free_h = max(0.0, content_h - explicit) / len(free) if free else 0.0

        cursor = 0.0
        for zone_index, zone in enumerate(zones):
            height = float(zone.height_mm) if zone.height_mm else free_h
            height = min(height, max(0.0, content_h - cursor))
            if height <= 0.0:
                continue
            bands.append(ZoneBand(
                bay=bay_index,
                zone_index=zone_index,
                kind=str(zone.kind or ""),
                z0_mm=cursor,
                z1_mm=cursor + height,
            ))
            cursor += height
    return bands


def _bay_front(spec: WardrobeSpec, bay_index: int) -> str:
    bay = spec.bays[bay_index]
    front = str(bay.front or "none").lower()
    if front == "none":
        front = str(spec.fronts or "none").lower()
    return front


def _catalog_item(key: str, quantity: int, posicao: dict[str, Any]) -> HardwareItem:
    entry = HARDWARE_CATALOG.get(key, {"tipo": "outro", "nome": key, "preco": 0.0})
    return HardwareItem(
        key=key,
        tipo=str(entry.get("tipo") or "outro"),
        nome=str(entry.get("nome") or key),
        quantidade=max(1, int(quantity)),
        preco_unitario=float(entry.get("preco") or 0.0),
        posicao=dict(posicao),
    )


def wardrobe_hardware(spec: WardrobeSpec) -> list[HardwareItem]:
    """Catalog hardware implied by every bay and every zone of *spec*."""
    items: list[HardwareItem] = []
    layout = run_layout_mm(spec)
    widths = layout["widths"]

    for bay_index, bay in enumerate(spec.bays):
        bay_width = widths[bay_index] if bay_index < len(widths) else spec.width_mm
        front = _bay_front(spec, bay_index)
        position = {"bay": bay_index, "zone": None}

        if front == "sliding":
            items.append(_catalog_item("trilho_correr", 1, position))
            doors = min(4, max(1, round(float(spec.width_mm) / 900.0)))
            items.append(_catalog_item("roldana_correr", doors * 2, position))
        elif front == "hinged":
            doors = max(1, auto_door_count(bay_width))
            hinges = 2 if spec.height_mm < 900 else (
                3 if spec.height_mm < 1600 else
                4 if spec.height_mm < 2100 else 5)
            items.append(_catalog_item("dobradica_35mm", doors * hinges, position))
            items.append(_catalog_item("calco_dobradica", doors * hinges, position))

        for zone_index, zone in enumerate(bay.interior):
            kind = str(zone.kind or "").lower()
            zone_position = {"bay": bay_index, "zone": zone_index}
            if kind == "drawers" and zone.drawers:
                key = "corredica_50" if spec.depth_mm >= 500.0 else "corredica_40"
                items.append(_catalog_item(key, int(zone.drawers), zone_position))
            elif kind == "hanging":
                items.append(_catalog_item("tubo_cabideiro", 1, zone_position))
            elif kind in ("shelves", "shoe") and zone.shelves:
                items.append(_catalog_item(
                    "pino_cavilha_8", 4 * int(zone.shelves), zone_position))

    # Leveling feet only when the run has no closed plinth.
    if float(spec.plinth_mm) <= 0.0:
        items.append(_catalog_item("pes_nivelador", 4, {"bay": None, "zone": None}))
    return items


def zone_machining(spec: WardrobeSpec, bay_index: int) -> list[MachiningOp]:
    """Drilling operations for the lateral panels and fronts of one bay."""
    if bay_index < 0 or bay_index >= len(spec.bays):
        return []
    bay = spec.bays[bay_index]
    width = float(run_layout_mm(spec)["widths"][bay_index])
    depth = max(1.0, float(spec.depth_mm))
    ops: list[MachiningOp] = []

    prefix = f"Vão {bay_index + 1}"
    for band in zone_bands(spec):
        if band.bay != bay_index:
            continue
        zone = bay.interior[band.zone_index]
        zone_prefix = f"{prefix} / Zona {band.zone_index + 1}"
        height = band.z1_mm - band.z0_mm

        if band.kind == "drawers" and zone.drawers:
            count = max(1, int(zone.drawers))
            pitch = height / count
            centers = [band.z0_mm + pitch * (index + 0.5)
                       for index in range(count)]
            # Left bay panel exposes its +X face ("direita") toward the bay;
            # right bay panel exposes its -X face ("esquerda") toward the bay.
            for face in ("direita", "esquerda"):
                for op in make_slide_runner_holes(
                        centers, depth, face=face):
                    ops.append(_with_prefix(op, zone_prefix))
        elif band.kind in ("shelves", "shoe") and zone.shelves:
            count = max(1, int(zone.shelves))
            for index in range(1, count + 1):
                position = band.z0_mm + height * index / (count + 1)
                for face in ("direita", "esquerda"):
                    for op in make_shelf_side_holes(
                            position, depth, face=face):
                        ops.append(_with_prefix(op, zone_prefix))

    front = _bay_front(spec, bay_index)
    if front == "hinged":
        doors = max(1, auto_door_count(width))
        door_width = width / doors
        door_height = max(1.0, float(spec.height_mm) - float(spec.plinth_mm))
        for index in range(doors):
            side = "esquerda" if index % 2 == 0 else "direita"
            for op in make_hinge_cup_holes(
                    door_height, largura_porta_mm=door_width,
                    lado_dobradica=side):
                ops.append(_with_prefix(
                    op, f"{prefix} / Porta {index + 1}"))
    return ops


def wardrobe_machining(spec: WardrobeSpec) -> dict[str, list[MachiningOp]]:
    """All per-bay drilling, keyed by ``"bay_<i>"``."""
    return {
        f"bay_{index}": zone_machining(spec, index)
        for index in range(len(spec.bays))
    }


def _with_prefix(op: MachiningOp, prefix: str) -> MachiningOp:
    op.descricao = f"{prefix} - {op.descricao}"
    return op
