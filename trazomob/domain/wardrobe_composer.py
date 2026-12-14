# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Pure form-to-spec helpers for the wardrobe composer.

The dialog is a thin shell over these functions: they turn the values collected
from the widgets into a :class:`WardrobeSpec` and then into the catalog/module
dictionary understood by the insert pipeline. No Qt here, so the rules can be
tested quickly and reused by future importers.
"""
from __future__ import annotations

from typing import Any

from .wardrobe import BaySpec, WardrobeSpec, ZoneSpec
from .wardrobe_rules import SIDE_PANEL_KINDS

#: Contents offered by the composer for each bay.
CONTENT_KINDS = ("shelves", "drawers", "hanging", "shoe", "empty")
#: Default cycle used when the user changes the number of bays.
DEFAULT_CONTENT_CYCLE = ("hanging", "shelves", "drawers")
#: Builder type registered for the continuous wardrobe run.
RUN_BUILDER_TYPE = "armario_continuo"


def _as_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def default_bay_forms(count: int) -> list[dict[str, Any]]:
    """Default content for ``count`` bays, cycling hanging/shelves/drawers."""
    total = max(1, _as_int(count, 1))
    forms: list[dict[str, Any]] = []
    for index in range(total):
        kind = DEFAULT_CONTENT_CYCLE[index % len(DEFAULT_CONTENT_CYCLE)]
        forms.append({
            "kind": kind,
            "count": 4 if kind == "shelves" else (4 if kind == "drawers" else 0),
        })
    return forms


def _zone_from_form(form: dict[str, Any]) -> ZoneSpec | None:
    kind = str(form.get("kind") or "shelves").strip().lower()
    if kind not in CONTENT_KINDS:
        kind = "shelves"
    if kind == "empty":
        return None
    count = max(0, _as_int(form.get("count"), 0))
    led = bool(form.get("led"))
    mirror = bool(form.get("mirror"))
    if kind == "drawers":
        return ZoneSpec("drawers", drawers=count or 1, led=led, mirror=mirror)
    if kind == "hanging":
        return ZoneSpec("hanging", led=led, mirror=mirror)
    if kind == "shoe":
        return ZoneSpec("shoe", shelves=count or 1, led=led, mirror=mirror)
    return ZoneSpec("shelves", shelves=count, led=led, mirror=mirror)


def _zones_from_bay_form(bay_form: dict[str, Any]) -> list[ZoneSpec]:
    """All zones of a bay, bottom-to-top.

    Accepts the multi-zone ``zones`` list and the legacy single ``kind``/``count``
    pair, so old forms and stored specs keep working.
    """
    raw_zones = bay_form.get("zones")
    if isinstance(raw_zones, list):
        zones: list[ZoneSpec] = []
        for raw in raw_zones:
            if not isinstance(raw, dict):
                continue
            zone = _zone_from_form(raw)
            if zone is not None:
                zones.append(zone)
        return zones
    zone = _zone_from_form(bay_form)
    return [zone] if zone is not None else []


def _bay_side_panel(value: Any) -> str:
    side = str(value or "auto").strip().lower()
    return side if side in SIDE_PANEL_KINDS else "auto"


def build_spec_from_form(form: dict[str, Any]) -> WardrobeSpec:
    """Build a ``WardrobeSpec`` from the composer form values."""
    width = max(100.0, _as_float(form.get("width_mm"), 3200.0))
    height = max(100.0, _as_float(form.get("height_mm"), 2400.0))
    depth = max(50.0, _as_float(form.get("depth_mm"), 600.0))
    plinth = max(0.0, _as_float(form.get("plinth_mm"), 100.0))
    fronts = str(form.get("fronts") or "sliding").strip().lower()
    if fronts not in ("sliding", "hinged", "none"):
        fronts = "sliding"

    bay_forms = form.get("bays")
    if not isinstance(bay_forms, list) or not bay_forms:
        bay_forms = default_bay_forms(_as_int(form.get("bay_count"), 3))

    top_zone = max(0.0, _as_float(form.get("top_zone_mm"), 400.0))
    bays: list[BaySpec] = []
    for bay_form in bay_forms:
        if not isinstance(bay_form, dict):
            continue
        bay_width = _as_float(bay_form.get("width_mm"), 0.0)
        bays.append(BaySpec(
            width_mm=bay_width if bay_width >= 50.0 else None,
            weight=max(0.1, _as_float(bay_form.get("weight"), 1.0)),
            interior=_zones_from_bay_form(bay_form),
            top_zone_mm=top_zone,
            front="none",
            side_panel=_bay_side_panel(bay_form.get("side_panel")),
        ))
    if not bays:
        bays = [BaySpec(top_zone_mm=top_zone, front="none")]

    name = str(form.get("name") or "").strip() or "Armário Contínuo"
    return WardrobeSpec(
        name=name,
        width_mm=width,
        height_mm=height,
        depth_mm=depth,
        plinth_mm=plinth,
        bays=bays,
        fronts=fronts,
    )


def _zone_to_form(zone: ZoneSpec) -> dict[str, Any]:
    kind = str(zone.kind or "shelves").strip().lower()
    if kind not in CONTENT_KINDS:
        kind = "shelves"
    if kind == "drawers":
        count = int(zone.drawers)
    elif kind in ("shelves", "shoe"):
        count = int(zone.shelves)
    else:
        count = 0
    return {
        "kind": kind,
        "count": count,
        "led": bool(zone.led),
        "mirror": bool(zone.mirror),
    }


def spec_to_form(spec: WardrobeSpec) -> dict[str, Any]:
    """Composer form values that reproduce ``spec`` (inverse of the builder).

    Each bay carries every stacked zone plus its width, weight and side-panel
    policy. The first zone is also mirrored into ``kind``/``count`` so older
    callers keep reading the primary content.
    """
    bays: list[dict[str, Any]] = []
    for bay in spec.bays:
        zones = [_zone_to_form(zone) for zone in bay.interior]
        primary = zones[0] if zones else {"kind": "empty", "count": 0}
        bays.append({
            **primary,
            "zones": zones,
            "width_mm": float(bay.width_mm) if bay.width_mm else 0.0,
            "weight": float(bay.weight),
            "side_panel": str(bay.side_panel or "auto"),
        })
    if not bays:
        bays = [{**default_bay_forms(1)[0], "zones": [], "width_mm": 0.0,
                 "weight": 1.0, "side_panel": "auto"}]
    return {
        "name": spec.name,
        "width_mm": float(spec.width_mm),
        "height_mm": float(spec.height_mm),
        "depth_mm": float(spec.depth_mm),
        "plinth_mm": float(spec.plinth_mm),
        "top_zone_mm": float(spec.bays[0].top_zone_mm) if spec.bays else 400.0,
        "bay_count": len(bays),
        "fronts": str(spec.fronts or "sliding"),
        "bays": bays,
    }


def spec_to_module_data(
    spec: WardrobeSpec,
    *,
    name: str | None = None,
    default_z: float = 0.0,
) -> dict[str, Any]:
    """Catalog/module dictionary that inserts ``spec`` with the run builder."""
    payload = spec.to_dict()
    return {
        "id": "armario_continuo_personalizado",
        "template_of": RUN_BUILDER_TYPE,
        "nome": name or spec.name or "Armário Contínuo",
        "desc": "Armário contínuo criado pelo construtor de vãos.",
        "largura": round(float(spec.width_mm)),
        "altura": round(float(spec.height_mm)),
        "profundidade": round(float(spec.depth_mm)),
        "rodape": round(float(spec.plinth_mm)),
        "has_portas": spec.fronts != "none",
        "num_portas": int(spec.door_count()),
        "has_gavetas": True,
        "has_prateleiras": True,
        "has_fundo": True,
        "has_rodape": True,
        "wardrobe": payload,
        "wardrobe_spec": payload,
        "default_z": float(default_z),
    }
