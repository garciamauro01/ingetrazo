# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Wardrobe composer data model.

A :class:`WardrobeSpec` is the source of truth for a continuous wardrobe: its
external dimensions, the list of bays and the zones stacked inside each bay.
Geometry and cut lists are derived from it, never stored here.

This module only depends on ``domain`` (rules and templates) and the standard
library. It is the first backend slice of Fase 1: serialization, validation and
migration from the legacy ``armario_maleiro_tamponado`` parameters. The run
builder and the composer UI come next.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .wardrobe_rules import (
    FRONT_KINDS,
    SIDE_PANEL_KINDS,
    auto_door_count,
    resolve_bay_widths,
    resolve_shared_panels,
)

ZONE_SHELVES = "shelves"
ZONE_DRAWERS = "drawers"
ZONE_HANGING = "hanging"
ZONE_SHOE = "shoe"
ZONE_EMPTY = "empty"
ZONE_KINDS = (ZONE_SHELVES, ZONE_DRAWERS, ZONE_HANGING, ZONE_SHOE, ZONE_EMPTY)

#: Legacy builder type that stores the same information today.
LEGACY_WARDROBE_TYPE = "armario_maleiro_tamponado"

#: ``ZoneSpec.kind`` -> legacy ``zonas[].tipo``.
_LEGACY_ZONE_TIPO = {
    ZONE_DRAWERS: "gaveteiro",
    ZONE_HANGING: "cabideiro",
    ZONE_SHELVES: "prateleiras",
    ZONE_SHOE: "prateleiras",
    ZONE_EMPTY: "vao_livre",
}
_LEGACY_TIPO_ZONE = {
    "gaveteiro": ZONE_DRAWERS,
    "cabideiro": ZONE_HANGING,
    "prateleiras": ZONE_SHELVES,
    "vao_livre": ZONE_EMPTY,
    "vazio": ZONE_EMPTY,
}


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "sim")
    if value is None:
        return default
    return bool(value)


@dataclass
class ZoneSpec:
    """Horizontal band inside a bay (shelves, drawers, hanging, ...)."""

    kind: str = ZONE_SHELVES
    height_mm: float | None = None
    shelves: int = 0
    drawers: int = 0
    hanging: str = "single"
    rod_offset_mm: float = 60.0
    led: bool = False
    mirror: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "height_mm": self.height_mm,
            "shelves": int(self.shelves),
            "drawers": int(self.drawers),
            "hanging": self.hanging,
            "rod_offset_mm": float(self.rod_offset_mm),
            "led": bool(self.led),
            "mirror": bool(self.mirror),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> ZoneSpec:
        data = data or {}
        return cls(
            kind=str(data.get("kind") or ZONE_SHELVES),
            height_mm=(
                None if data.get("height_mm") is None
                else _as_float(data.get("height_mm"), 0.0)
            ),
            shelves=max(0, _as_int(data.get("shelves"))),
            drawers=max(0, _as_int(data.get("drawers"))),
            hanging=str(data.get("hanging") or "single"),
            rod_offset_mm=_as_float(data.get("rod_offset_mm"), 60.0),
            led=_as_bool(data.get("led")),
            mirror=_as_bool(data.get("mirror")),
        )

    @classmethod
    def from_legacy_zone(cls, data: dict[str, Any] | None) -> ZoneSpec:
        """Build from the dictionary accepted by ``zonas=`` in the builder."""
        data = data or {}
        if "kind" in data:
            return cls.from_dict(data)
        tipo = str(data.get("tipo") or "vao_livre").strip().lower()
        return cls(
            kind=_LEGACY_TIPO_ZONE.get(tipo, ZONE_SHELVES),
            height_mm=(
                None if data.get("altura_mm") is None
                else _as_float(data.get("altura_mm"), 0.0)
            ),
            shelves=max(0, _as_int(data.get("num_prateleiras"))),
            drawers=max(0, _as_int(data.get("num_gavetas"))),
            led=_as_bool(data.get("led")),
            mirror=_as_bool(data.get("mirror")),
        )

    def to_legacy_zone(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "tipo": _LEGACY_ZONE_TIPO.get(self.kind, "vao_livre"),
            "altura_mm": self.height_mm,
        }
        if self.shelves:
            data["num_prateleiras"] = int(self.shelves)
        if self.drawers:
            data["num_gavetas"] = int(self.drawers)
        if self.led:
            data["led"] = True
        if self.mirror:
            data["mirror"] = True
        return data


def zones_from_legacy_config(config: dict[str, Any] | None) -> list[ZoneSpec]:
    """Convert one legacy ``interiores`` entry into a list of zones."""
    if not isinstance(config, dict):
        return []

    zones = config.get("zonas")
    if isinstance(zones, list) and zones:
        return [
            ZoneSpec.from_legacy_zone(zone)
            for zone in zones if isinstance(zone, dict)
        ]

    conteudo = str(config.get("conteudo") or "").strip().lower()
    shelves = max(0, _as_int(config.get("num_prateleiras")))
    drawers = max(0, _as_int(config.get("num_gavetas")))
    hanging = _as_bool(config.get("cabideiro"))

    if conteudo == "gavetas":
        return [ZoneSpec(ZONE_DRAWERS, drawers=drawers or 1)]
    if conteudo == "cabideiro":
        return [ZoneSpec(ZONE_HANGING)]
    if conteudo == "prateleiras":
        return [ZoneSpec(ZONE_SHELVES, shelves=shelves)]
    if conteudo == "vazio":
        return []
    if conteudo == "misto":
        result = [ZoneSpec(ZONE_HANGING)] if hanging else []
        if shelves:
            result.append(ZoneSpec(ZONE_SHELVES, shelves=shelves))
        return result

    # "personalizado" (or missing): keep every configured part.
    result = []
    if drawers:
        result.append(ZoneSpec(ZONE_DRAWERS, drawers=drawers))
    if hanging:
        result.append(ZoneSpec(ZONE_HANGING))
    if shelves:
        result.append(ZoneSpec(ZONE_SHELVES, shelves=shelves))
    return result


@dataclass
class BaySpec:
    """Internal bay of a wardrobe."""

    width_mm: float | None = None
    weight: float = 1.0
    interior: list[ZoneSpec] = field(default_factory=list)
    top_zone_mm: float = 0.0
    front: str = "none"
    side_panel: str = "shared"

    def to_dict(self) -> dict[str, Any]:
        return {
            "width_mm": self.width_mm,
            "weight": float(self.weight),
            "interior": [zone.to_dict() for zone in self.interior],
            "top_zone_mm": float(self.top_zone_mm),
            "front": self.front,
            "side_panel": self.side_panel,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> BaySpec:
        data = data or {}
        interior = data.get("interior")
        if not isinstance(interior, list):
            interior = []
        width = data.get("width_mm")
        side_panel = str(data.get("side_panel") or "shared").strip().lower()
        if side_panel == "auto":
            side_panel = "shared"  # legacy -> decisão explícita
        return cls(
            width_mm=None if width is None else _as_float(width, 0.0),
            weight=_as_float(data.get("weight"), 1.0) or 1.0,
            interior=[
                ZoneSpec.from_dict(zone)
                for zone in interior if isinstance(zone, dict)
            ],
            top_zone_mm=_as_float(data.get("top_zone_mm"), 0.0),
            front=str(data.get("front") or "none"),
            side_panel=side_panel,
        )

    def legacy_interior(self) -> dict[str, Any]:
        """Collapse the zones into the legacy ``interiores`` dictionary."""
        shelves = sum(
            max(0, int(zone.shelves))
            for zone in self.interior
            if zone.kind in (ZONE_SHELVES, ZONE_SHOE)
        )
        drawers = sum(
            max(0, int(zone.drawers))
            for zone in self.interior if zone.kind == ZONE_DRAWERS
        )
        hanging = any(zone.kind == ZONE_HANGING for zone in self.interior)

        if drawers and not shelves and not hanging:
            conteudo = "gavetas"
        elif hanging and not shelves and not drawers:
            conteudo = "cabideiro"
        elif shelves and not hanging and not drawers:
            conteudo = "prateleiras"
        elif hanging and shelves and not drawers:
            conteudo = "misto"
        elif not (drawers or hanging or shelves):
            conteudo = "vazio"
        else:
            conteudo = "personalizado"

        data: dict[str, Any] = {
            "conteudo": conteudo,
            "num_prateleiras": shelves,
            "num_gavetas": drawers,
            "cabideiro": hanging,
        }
        zones = [zone.to_legacy_zone() for zone in self.interior]
        if zones:
            data["zonas"] = zones
        return data


@dataclass
class WardrobeSpec:
    """Complete parametric wardrobe (the project-level source of truth)."""

    version: int = 1
    name: str = "Armário"
    width_mm: float = 2400.0
    height_mm: float = 2400.0
    depth_mm: float = 600.0
    plinth_mm: float = 100.0
    top_panel: bool = True
    carcass_material: str = "MDF Branco TX 15mm"
    front_material: str = "MDF Branco TX 18mm"
    side_panel_mm: float = 18.0
    door_clearance_mm: float = 70.0
    bays: list[BaySpec] = field(default_factory=list)
    fronts: str = "sliding"
    ambient: str | None = None

    # -- derived geometry -------------------------------------------------
    def bay_widths(self, gap_mm: float | None = None) -> list[float]:
        """Resolved bay widths, including the internal divider thickness."""
        gap = self.side_panel_mm if gap_mm is None else gap_mm
        return resolve_bay_widths(self.width_mm, self.bays, gap)

    def shared_panels(self) -> dict[str, str]:
        return resolve_shared_panels(self.bays)

    def door_count(self) -> int:
        """Door count used by the legacy ``armario_maleiro_tamponado`` shim."""
        if self.fronts == "sliding":
            from .wardrobe_templates import wardrobe_door_count
            return min(4, wardrobe_door_count(self.width_mm))
        if self.fronts == "hinged":
            return auto_door_count(self.width_mm)
        return 0

    # -- validation -------------------------------------------------------
    def validation_issues(self) -> list[str]:
        """Coded problems; the UI translates them."""
        issues: list[str] = []
        if self.width_mm <= 0:
            issues.append("width_non_positive")
        if self.height_mm <= 0:
            issues.append("height_non_positive")
        if self.depth_mm <= 0:
            issues.append("depth_non_positive")
        if self.side_panel_mm <= 0:
            issues.append("side_panel_non_positive")
        if not self.bays:
            issues.append("no_bays")
        if self.fronts not in FRONT_KINDS:
            issues.append("unsupported_front")
        for index, bay in enumerate(self.bays):
            if bay.width_mm is not None and bay.width_mm <= 0:
                issues.append(f"bay_{index}_width_non_positive")
            if bay.front not in FRONT_KINDS:
                issues.append(f"bay_{index}_unsupported_front")
            if bay.side_panel not in SIDE_PANEL_KINDS:
                issues.append(f"bay_{index}_unsupported_side_panel")
            for zone in bay.interior:
                if zone.kind not in ZONE_KINDS:
                    issues.append(f"bay_{index}_unsupported_zone")
                if zone.shelves < 0 or zone.drawers < 0:
                    issues.append(f"bay_{index}_negative_zone_count")
        return issues

    # -- serialization ----------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": int(self.version),
            "name": self.name,
            "width_mm": float(self.width_mm),
            "height_mm": float(self.height_mm),
            "depth_mm": float(self.depth_mm),
            "plinth_mm": float(self.plinth_mm),
            "top_panel": bool(self.top_panel),
            "carcass_material": self.carcass_material,
            "front_material": self.front_material,
            "side_panel_mm": float(self.side_panel_mm),
            "door_clearance_mm": float(self.door_clearance_mm),
            "bays": [bay.to_dict() for bay in self.bays],
            "fronts": self.fronts,
            "ambient": self.ambient,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> WardrobeSpec:
        data = data or {}
        if "bays" not in data and (
                "num_caixas" in data or "largura" in data or "tipo" in data):
            return cls.from_module_params(data)

        bays = data.get("bays")
        if not isinstance(bays, list):
            bays = []
        spec = cls(
            version=_as_int(data.get("schema", data.get("version")), 1),
            name=str(data.get("name") or "Armário"),
            width_mm=_as_float(data.get("width_mm"), 2400.0),
            height_mm=_as_float(data.get("height_mm"), 2400.0),
            depth_mm=_as_float(data.get("depth_mm"), 600.0),
            plinth_mm=_as_float(data.get("plinth_mm"), 100.0),
            top_panel=_as_bool(data.get("top_panel"), True),
            carcass_material=str(
                data.get("carcass_material") or "MDF Branco TX 15mm"),
            front_material=str(
                data.get("front_material") or "MDF Branco TX 18mm"),
            side_panel_mm=_as_float(data.get("side_panel_mm"), 18.0),
            door_clearance_mm=_as_float(
                data.get("door_clearance_mm"), 70.0),
            bays=[
                BaySpec.from_dict(bay)
                for bay in bays if isinstance(bay, dict)
            ],
            fronts=str(data.get("fronts") or "sliding"),
            ambient=data.get("ambient"),
        )
        return spec

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    @classmethod
    def from_json(cls, text: str) -> WardrobeSpec:
        return cls.from_dict(json.loads(text))

    # -- legacy migration -------------------------------------------------
    @classmethod
    def from_module_params(cls, params: dict[str, Any] | None) -> WardrobeSpec:
        """Build a spec from legacy ``armario_maleiro_tamponado`` parameters."""
        params = params or {}
        width = _as_float(params.get("largura", params.get("width")), 2400.0)
        height = _as_float(
            params.get("altura", params.get("height")), 2400.0)
        depth = _as_float(
            params.get("profundidade", params.get("depth")), 600.0)
        tipo = str(params.get("tipo") or params.get("template_of") or "")
        num_portas = max(0, _as_int(params.get("num_portas"), 0))

        if "correr" in tipo or tipo == LEGACY_WARDROBE_TYPE:
            fronts = "sliding"
        elif num_portas > 0:
            fronts = "hinged"
        else:
            fronts = "none"

        count = max(2, _as_int(params.get("num_caixas"), 2))
        interiores = params.get("interiores")
        if not isinstance(interiores, list):
            interiores = []
        top_zone = max(0.0, _as_float(params.get("alt_maleiro_mm"), 0.0))
        modo = str(params.get("modo_caixaria", "isoladas")).lower()
        side_panel = "own" if modo == "isoladas" else "shared"

        # Global legacy interior (quando não há config por vão).
        global_cfg = None
        if not interiores:
            has_any = any(
                _as_int(params.get(k), 0) for k in ("num_prateleiras", "num_gavetas_por_caixa")
            ) or _as_bool(params.get("cabideiro"), False)
            if has_any:
                global_cfg = {
                    "conteudo": "personalizado",
                    "num_prateleiras": _as_int(params.get("num_prateleiras"), 0),
                    "num_gavetas": _as_int(params.get("num_gavetas_por_caixa"), 0),
                    "cabideiro": _as_bool(params.get("cabideiro"), False),
                }

        # Se a lista de interiores é maior que num_caixas, ela já representa vãos
        # planejados (legado subdividiu por passo_vao_mm). Preserva 1:1 como vãos
        # explícitos — sem subdivisão oculta.
        if interiores and len(interiores) > count:
            bay_configs = list(interiores)
        else:
            bay_configs = [interiores[i] if i < len(interiores) else global_cfg for i in range(count)]

        bays: list[BaySpec] = []
        for config in bay_configs:
            bays.append(BaySpec(
                interior=zones_from_legacy_config(config),
                top_zone_mm=top_zone,
                front=fronts,
                side_panel=side_panel,
            ))

        return cls(
            name=str(params.get("nome") or params.get("name") or "Armário"),
            width_mm=width,
            height_mm=height,
            depth_mm=depth,
            plinth_mm=_as_float(params.get("rodape"), 100.0),
            top_panel=_as_bool(params.get("has_tampo"), True),
            carcass_material=str(
                params.get("material_caixa")
                or params.get("material")
                or "MDF Branco TX 15mm"),
            front_material=str(
                params.get("material_frentes")
                or params.get("material")
                or "MDF Branco TX 18mm"),
            side_panel_mm=_as_float(
                params.get("esp_tamponamento_mm"), 18.0),
            door_clearance_mm=_as_float(
                params.get("recuo_portas_correr_mm"), 70.0),
            bays=bays,
            fronts=fronts,
            ambient=params.get("ambiente"),
        )

    def to_module_params(self) -> dict[str, Any]:
        """Legacy ``armario_maleiro_tamponado`` parameters (compatibility shim)."""
        roles = self.shared_panels()
        dividers = [
            roles.get(f"divider_{index}")
            for index in range(max(0, len(self.bays) - 1))
        ]
        mode = (
            "unica"
            if len(self.bays) <= 1 or all(
                role == "shared" for role in dividers)
            else "isoladas"
        )
        top_zone = max(
            (bay.top_zone_mm for bay in self.bays), default=0.0)

        return {
            "tipo": LEGACY_WARDROBE_TYPE,
            "nome": self.name,
            "largura": self.width_mm,
            "altura": self.height_mm,
            "profundidade": self.depth_mm,
            "rodape": self.plinth_mm,
            "num_caixas": len(self.bays),
            "modo_caixaria": mode,
            "num_portas": self.door_count(),
            "passo_vao_mm": 650,
            "interiores": [bay.legacy_interior() for bay in self.bays],
            "alt_maleiro_mm": top_zone or 400,
            "esp_tamponamento_mm": self.side_panel_mm,
            "recuo_portas_correr_mm": self.door_clearance_mm,
            "material_caixa": self.carcass_material,
            "material_frentes": self.front_material,
            "has_tampo": self.top_panel,
            "has_portas": self.fronts != "none",
            "ambiente": self.ambient,
        }
