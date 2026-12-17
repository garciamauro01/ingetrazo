# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Pure rules for the wardrobe composer.

These helpers hold the factory decisions that used to be duplicated across UI
``if/elif`` branches and builders: how many structural bays a span needs, how
wide each door panel should be, where shelves go, which side panels are shared
between neighbouring bays, and which hardware is implied by the spec.

The module is intentionally free of Qt and of the ``builders`` package so it
can be tested quickly and reused by both the UI and the future
``WardrobeRunBuilder``.
"""
from __future__ import annotations

import math
from typing import Any

#: Preferred maximum width of one internal bay.
DEFAULT_MAX_BAY_MM = 900.0
#: Narrowest bay the rules are allowed to produce by subdivision.
DEFAULT_MIN_BAY_MM = 350.0
#: Preferred maximum width of one hinged door panel.
DEFAULT_DOOR_PANEL_MAX_MM = 700.0
#: Narrowest hinged door panel the rules accept.
DEFAULT_DOOR_PANEL_MIN_MM = 400.0

#: Valid values for ``BaySpec.front``.
FRONT_KINDS = ("none", "hinged", "sliding", "open")
#: Valid values for ``BaySpec.side_panel``.
# "auto" is accepted only for legacy migration; UI exposes explicit choices.
SIDE_PANEL_KINDS = ("auto", "shared", "own", "none")


def _positive_float(value: Any, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number > 0.0 else default


def split_bays(
    width_mm: float,
    max_bay_mm: float = DEFAULT_MAX_BAY_MM,
    min_bay_mm: float = DEFAULT_MIN_BAY_MM,
    weights: list[float] | None = None,
) -> list[float]:
    """Split a span into bay widths.

    Without ``weights`` the span is divided into equal bays whose width stays
    between ``min_bay_mm`` and ``max_bay_mm``. With ``weights`` the number of
    bays is ``len(weights)`` and the span is shared proportionally.
    """
    total = max(0.0, float(width_mm))
    if total <= 0.0:
        return []

    max_bay = _positive_float(max_bay_mm, DEFAULT_MAX_BAY_MM)
    min_bay = _positive_float(min_bay_mm, DEFAULT_MIN_BAY_MM)

    if weights:
        clean = [max(0.0, float(weight)) for weight in weights]
        if sum(clean) <= 0.0:
            clean = [1.0] * len(clean)
        total_weight = sum(clean)
        return [total * weight / total_weight for weight in clean]

    count = max(1, math.ceil(total / max_bay))
    while count > 1 and (total / count) < min_bay:
        count -= 1
    return [total / count] * count


def _bay_value(bay: Any, name: str, default: Any) -> Any:
    if isinstance(bay, dict):
        return bay.get(name, default)
    return getattr(bay, name, default)


def resolve_bay_widths(
    total_width_mm: float,
    bays: list[Any],
    gap_mm: float = 0.0,
) -> list[float]:
    """Width of every bay, distributing the free space by ``weight``.

    Fixed ``width_mm`` values are respected; bays with ``width_mm=None`` share
    what remains. ``gap_mm`` is the thickness of each internal divider, so the
    result always satisfies ``sum(widths) + gap_mm * (n - 1) == total`` for
    non-negative inputs.
    """
    count = len(bays)
    total = max(0.0, float(total_width_mm))
    if count == 0:
        return []

    gap = max(0.0, float(gap_mm))
    available = max(0.0, total - gap * (count - 1))

    requested: list[float | None] = []
    for bay in bays:
        value = _bay_value(bay, "width_mm", None)
        try:
            requested.append(float(value) if value is not None else None)
        except (TypeError, ValueError):
            requested.append(None)

    fixed_sum = sum(value for value in requested if value is not None)
    free_indexes = [i for i, value in enumerate(requested) if value is None]

    if not free_indexes:
        # All widths are fixed: scale them so they still close the span.
        if fixed_sum <= 0.0:
            return [available / count] * count
        return [available * value / fixed_sum for value in requested]  # type: ignore[operator]

    remaining = max(0.0, available - fixed_sum)
    weights = []
    for bay in bays:
        try:
            weights.append(max(0.0, float(_bay_value(bay, "weight", 1.0))))
        except (TypeError, ValueError):
            weights.append(1.0)

    free_weight = sum(weights[i] for i in free_indexes)
    if free_weight <= 0.0:
        free_weight = float(len(free_indexes))
        weights = [1.0] * count

    result = list(requested)
    for i in free_indexes:
        result[i] = remaining * weights[i] / free_weight
    return [float(value or 0.0) for value in result]


def auto_door_count(
    width_mm: float,
    panel_max_mm: float = DEFAULT_DOOR_PANEL_MAX_MM,
    panel_min_mm: float = DEFAULT_DOOR_PANEL_MIN_MM,
) -> int:
    """Hinged-door count that keeps every panel between min and max width."""
    width = max(0.0, float(width_mm))
    if width <= 0.0:
        return 0
    panel_max = _positive_float(panel_max_mm, DEFAULT_DOOR_PANEL_MAX_MM)
    panel_min = _positive_float(panel_min_mm, DEFAULT_DOOR_PANEL_MIN_MM)
    count = max(1, math.ceil(width / panel_max))
    while count > 1 and (width / count) < panel_min:
        count -= 1
    return count


def standard_shelf_heights(inner_height_mm: float, count: int) -> list[float]:
    """Shelf heights measured from the bay floor, evenly distributed."""
    height = max(0.0, float(inner_height_mm))
    total = max(0, int(count))
    if height <= 0.0 or total == 0:
        return []
    return [
        round(height * position / (total + 1), 1)
        for position in range(1, total + 1)
    ]


def _side_role(bay: Any) -> str:
    role = str(_bay_value(bay, "side_panel", "shared") or "shared").strip().lower()
    if role == "auto":
        role = "shared"  # compat: "auto" antigo = compartilhado (decisão explícita)
    return role if role in SIDE_PANEL_KINDS else "shared"


def resolve_shared_panels(bays: list[Any]) -> dict[str, str]:
    """Map every physical boundary to ``own``, ``shared`` or ``none``.

    Keys are ``outer_left``, ``outer_right`` and ``divider_<i>``. A divider is
    ``shared`` only when both neighbouring bays use ``auto``/``shared``;
    ``own`` on either side produces two independent panels.
    """
    count = len(bays)
    if count == 0:
        return {}

    roles: dict[str, str] = {}
    roles["outer_left"] = "none" if _side_role(bays[0]) == "none" else "own"
    roles["outer_right"] = "none" if _side_role(bays[-1]) == "none" else "own"

    for index in range(count - 1):
        left = _side_role(bays[index])
        right = _side_role(bays[index + 1])
        if left == "none" or right == "none":
            roles[f"divider_{index}"] = "none"
        elif left == "own" or right == "own":
            roles[f"divider_{index}"] = "own"
        else:
            roles[f"divider_{index}"] = "shared"
    return roles


def run_layout_mm(spec: Any, divider_mm: float | None = None) -> dict[str, Any]:
    """Pure millimetre layout of a continuous run.

    ``widths`` are the clear bay widths, ``gaps`` the space each internal
    boundary consumes, ``origins`` the left edge of every bay and
    ``boundaries`` the centre of every internal divider, all measured from the
    left outer edge of the run. The builder works in metres and simply scales
    this result; keeping the maths here lets the 3D handle and the cutlist share
    one source of truth.
    """
    total = max(0.0, float(getattr(spec, "width_mm", 0.0) or 0.0))
    side = max(0.0, float(getattr(spec, "side_panel_mm", 0.0) or 0.0))
    layer = side if divider_mm is None else max(0.0, float(divider_mm))
    bays = list(getattr(spec, "bays", []) or [])
    if not bays:
        return {
            "total": total, "side": side, "usable": 0.0, "x_start": side,
            "widths": [], "gaps": [], "origins": [], "boundaries": [],
            "roles": {},
        }

    usable = max(0.0, total - 2.0 * side)
    roles = resolve_shared_panels(bays)
    gaps: list[float] = []
    index = 0
    while f"divider_{index}" in roles:
        role = roles[f"divider_{index}"]
        if role == "shared":
            gaps.append(layer)
        elif role == "own":
            gaps.append(layer * 2.0)
        else:
            gaps.append(0.0)
        index += 1

    available = max(0.0, usable - sum(gaps))
    widths = resolve_bay_widths(available, bays, gap_mm=0.0)

    origins: list[float] = []
    cursor = side
    for position, width in enumerate(widths):
        origins.append(cursor)
        cursor += width
        if position < len(gaps):
            cursor += gaps[position]

    boundaries = [
        origins[position] + widths[position] + gaps[position] * 0.5
        for position in range(len(gaps))
    ]
    return {
        "total": total,
        "side": side,
        "usable": usable,
        "x_start": side,
        "widths": widths,
        "gaps": gaps,
        "origins": origins,
        "boundaries": boundaries,
        "roles": roles,
    }


def infer_hardware(spec: Any) -> list[dict[str, Any]]:
    """Hardware items implied by a wardrobe spec.

    Returns plain dictionaries so the result can be serialized and tested
    without depending on the storage model. Each item has a ``kind`` and the
    ``bay`` index it belongs to.
    """
    bays = list(getattr(spec, "bays", []) or [])
    total_width = float(getattr(spec, "width_mm", 0.0) or 0.0)
    default_width = total_width / len(bays) if bays else 0.0
    global_front = str(getattr(spec, "fronts", "none") or "none").lower()
    items: list[dict[str, Any]] = []

    for index, bay in enumerate(bays):
        width = float(getattr(bay, "width_mm", None) or default_width)
        front = str(getattr(bay, "front", "none") or "none").lower()
        if front == "none":
            front = global_front

        if front == "sliding":
            items.append({"kind": "sliding_track", "bay": index, "count": 2})
        elif front == "hinged":
            doors = auto_door_count(width)
            if doors:
                items.append({
                    "kind": "hinge", "bay": index, "count": doors * 2})

        for zone in getattr(bay, "interior", []) or []:
            kind = str(getattr(zone, "kind", "") or "").lower()
            if kind == "drawers":
                drawers = max(0, int(getattr(zone, "drawers", 0) or 0))
                if drawers:
                    items.append({
                        "kind": "drawer_slide", "bay": index, "count": drawers})
            elif kind == "hanging":
                items.append({"kind": "hanging_rod", "bay": index, "count": 1})
    return items
