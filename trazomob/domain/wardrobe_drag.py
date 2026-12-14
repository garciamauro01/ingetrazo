# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Pure rules for dragging the internal dividers of a continuous wardrobe.

The 3D handle only supplies a horizontal displacement in millimetres. This
module turns it into a new :class:`WardrobeSpec`:

* the dragged boundary may only move as far as the narrowest bay allows;
* the position snaps to a centimetre grid and, when the caller provides
  candidates (module edges, wall guides), to those first;
* only the two bays around the divider change width, so the rest of the run
  keeps its proportions and every other divider stays where it was.

No Qt and no builders here, so the rule can be tested and reused by the
composer or an importer.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .wardrobe import BaySpec, WardrobeSpec
from .wardrobe_rules import DEFAULT_MIN_BAY_MM, run_layout_mm

#: Grid the dragged divider snaps to, in millimetres.
SNAP_STEP_MM = 10.0
#: A supplied candidate within this distance wins over the grid.
SNAP_TOLERANCE_MM = 12.0


@dataclass(frozen=True)
class DividerDragResult:
    """Outcome of dragging one internal divider."""

    divider_index: int
    boundary_mm: float
    delta_mm: float
    widths: list[float]
    spec: WardrobeSpec
    clamped: bool = False
    snapped_to: str = "grid"

    @property
    def changed(self) -> bool:
        return abs(self.delta_mm) >= 0.5


def divider_boundaries_mm(
    spec: Any,
    divider_mm: float | None = None,
) -> list[float]:
    """Centre of every internal divider, mm from the left outer edge."""
    return list(run_layout_mm(spec, divider_mm)["boundaries"])


def divider_handles_mm(
    spec: Any,
    divider_mm: float | None = None,
) -> list[tuple[int, float]]:
    """``(index, boundary_mm)`` for the dividers that have a physical panel.

    Boundaries whose ``side_panel`` policy resolves to ``none`` have no panel,
    so they get no draggable handle.
    """
    layout = run_layout_mm(spec, divider_mm)
    handles: list[tuple[int, float]] = []
    for index, boundary in enumerate(layout["boundaries"]):
        if layout["roles"].get(f"divider_{index}") == "none":
            continue
        handles.append((index, float(boundary)))
    return handles


def snap_boundary_mm(
    value_mm: float,
    *,
    step_mm: float = SNAP_STEP_MM,
    candidates: Any = (),
    tolerance_mm: float = SNAP_TOLERANCE_MM,
) -> tuple[float, str]:
    """Snap *value_mm* to the nearest candidate or to the grid.

    Returns the snapped value and the reason (``"candidate"`` or ``"grid"``).
    """
    value = float(value_mm)
    best_candidate: float | None = None
    best_distance = float("inf")
    for candidate in candidates or ():
        try:
            distance = abs(float(candidate) - value)
        except (TypeError, ValueError):
            continue
        if distance < best_distance:
            best_distance = distance
            best_candidate = float(candidate)
    if best_candidate is not None and best_distance <= max(0.0, tolerance_mm):
        return best_candidate, "candidate"

    step = max(0.001, float(step_mm))
    return round(value / step) * step, "grid"


def resolve_divider_drag(
    spec: Any,
    divider_index: int,
    delta_mm: float,
    *,
    min_bay_mm: float = DEFAULT_MIN_BAY_MM,
    step_mm: float = SNAP_STEP_MM,
    candidates: Any = (),
    tolerance_mm: float = SNAP_TOLERANCE_MM,
) -> DividerDragResult | None:
    """Apply a horizontal drag to one divider.

    ``delta_mm`` is how far the divider should move to the right (positive) or
    left (negative), in millimetres. Returns ``None`` when the index is invalid
    or the move would not change the layout.
    """
    wardrobe = spec if isinstance(spec, WardrobeSpec) else WardrobeSpec.from_dict(spec)
    layout = run_layout_mm(wardrobe)
    widths = list(layout["widths"])
    index = int(divider_index)
    if index < 0 or index >= len(widths) - 1:
        return None

    current = float(layout["boundaries"][index])
    if abs(float(delta_mm)) < 0.5:
        return None
    minimum = max(0.0, float(min_bay_mm))
    left_slack = max(0.0, widths[index] - minimum)
    right_slack = max(0.0, widths[index + 1] - minimum)

    raw_target = current + float(delta_mm)
    snapped, reason = snap_boundary_mm(
        raw_target, step_mm=step_mm, candidates=candidates,
        tolerance_mm=tolerance_mm)
    lower = current - left_slack
    upper = current + right_slack
    target = min(max(snapped, lower), upper)
    clamped = abs(target - snapped) > 1e-6

    moved = target - current
    if abs(moved) < 0.5:
        return None

    new_widths = list(widths)
    new_widths[index] += moved
    new_widths[index + 1] -= moved

    bays: list[BaySpec] = []
    for position, bay in enumerate(wardrobe.bays):
        width = new_widths[position] if position < len(new_widths) else 0.0
        bays.append(BaySpec(
            width_mm=float(max(0.0, width)),
            weight=float(bay.weight),
            interior=list(bay.interior),
            top_zone_mm=float(bay.top_zone_mm),
            front=bay.front,
            side_panel=bay.side_panel,
        ))

    updated = WardrobeSpec(
        version=wardrobe.version,
        name=wardrobe.name,
        width_mm=float(wardrobe.width_mm),
        height_mm=float(wardrobe.height_mm),
        depth_mm=float(wardrobe.depth_mm),
        plinth_mm=float(wardrobe.plinth_mm),
        top_panel=bool(wardrobe.top_panel),
        carcass_material=wardrobe.carcass_material,
        front_material=wardrobe.front_material,
        side_panel_mm=float(wardrobe.side_panel_mm),
        door_clearance_mm=float(wardrobe.door_clearance_mm),
        bays=bays,
        fronts=wardrobe.fronts,
        ambient=wardrobe.ambient,
    )
    return DividerDragResult(
        divider_index=index,
        boundary_mm=target,
        delta_mm=moved,
        widths=new_widths,
        spec=updated,
        clamped=clamped,
        snapped_to=reason,
    )
