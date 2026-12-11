# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Fase 1 run builder: shared panels, layout closure and spec wiring."""
from __future__ import annotations

import pytest

from trazomob.builders.cabinet import CabinetBuilder
from trazomob.builders.wardrobe_run import wardrobe_run_layout
from trazomob.domain.schema import kind_of, set_wardrobe_data, wardrobe_params
from trazomob.domain.wardrobe import (
    LEGACY_WARDROBE_TYPE,
    BaySpec,
    WardrobeSpec,
    ZoneSpec,
)


def _spec(*, fronts: str = "sliding", own_bay: int | None = None) -> WardrobeSpec:
    bays = []
    for index in range(3):
        bays.append(BaySpec(
            interior=[ZoneSpec("shelves", shelves=3)],
            top_zone_mm=400.0,
            front=fronts,
            side_panel="own" if index == own_bay else "auto",
        ))
    return WardrobeSpec(
        name="Run 3.2m",
        width_mm=3200.0,
        height_mm=2400.0,
        depth_mm=600.0,
        side_panel_mm=18.0,
        bays=bays,
        fronts=fronts,
    )


def _names(pieces) -> list[str]:
    return [str(getattr(piece, "name", "")) for piece in pieces]


def test_layout_closes_the_span_including_shared_panels():
    layout = wardrobe_run_layout(_spec(), divider_mm=15.0)

    assert sum(layout["widths"]) == pytest.approx(layout["usable"] - sum(layout["gaps"]))
    assert layout["gaps"] == pytest.approx([0.015, 0.015])
    assert layout["roles"]["divider_0"] == "shared"
    assert layout["roles"]["divider_1"] == "shared"


def test_layout_uses_double_gap_for_own_boundaries():
    layout = wardrobe_run_layout(_spec(own_bay=1), divider_mm=15.0)

    assert layout["gaps"] == pytest.approx([0.030, 0.030])


def test_run_has_one_shared_divider_per_junction():
    pieces = CabinetBuilder.build_wardrobe_run(_spec())
    names = _names(pieces)

    assert sum(name.count("Divisória Compartilhada") for name in names) == 2
    assert not any("Divisória 1A" in name for name in names)


def test_own_boundary_builds_two_panels():
    pieces = CabinetBuilder.build_wardrobe_run(_spec(own_bay=1))
    names = _names(pieces)

    for boundary in ("1", "2"):
        assert sum(name.count(f"Divisória {boundary}A") for name in names) == 1
        assert sum(name.count(f"Divisória {boundary}B") for name in names) == 1
    assert not any("Divisória Compartilhada" in name for name in names)


def test_run_has_only_two_outer_cladding_panels():
    pieces = CabinetBuilder.build_wardrobe_run(_spec())
    names = _names(pieces)

    assert sum(name.count("Tamponamento Lateral") for name in names) == 2


def test_interior_zones_are_built_per_bay():
    pieces = CabinetBuilder.build_wardrobe_run(_spec())
    names = _names(pieces)

    for bay in range(1, 4):
        assert any(f"Vão {bay} - Prateleira 1" in name for name in names)


def test_sliding_fronts_are_generated_for_the_run():
    pieces = CabinetBuilder.build_wardrobe_run(_spec())
    names = _names(pieces)

    assert any("Porta Correr" in name for name in names)


def test_no_fronts_when_hidden():
    pieces = CabinetBuilder.build_wardrobe_run(_spec(), ocultar_portas=True)
    names = _names(pieces)

    assert not any("Porta Correr" in name for name in names)


def test_hinged_fronts_follow_the_bay_count():
    pieces = CabinetBuilder.build_wardrobe_run(_spec(fronts="hinged"))
    names = _names(pieces)

    doors = [name for name in names if "Porta Vão" in name]
    assert len(doors) == len(_spec().bay_widths()) * 2


def test_registry_builds_and_persists_the_spec():
    spec = _spec()
    params = {
        "tipo": "wardrobe_run",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe_spec": spec.to_dict(),
    }

    master = CabinetBuilder.build_module_group(params)

    assert master is not None
    assert master.children
    assert kind_of(master) == "module"

    set_wardrobe_data(master, spec)
    restored = WardrobeSpec.from_dict(wardrobe_params(master))
    assert restored.width_mm == pytest.approx(spec.width_mm)
    assert len(restored.bays) == 3


def test_legacy_params_migrate_through_the_run_builder():
    legacy = {
        "tipo": LEGACY_WARDROBE_TYPE,
        "largura": 2400.0,
        "altura": 2400.0,
        "profundidade": 600.0,
        "num_caixas": 3,
        "num_portas": 3,
        "interiores": [
            {"conteudo": "cabideiro", "cabideiro": True},
            {"conteudo": "prateleiras", "num_prateleiras": 4},
            {"conteudo": "gavetas", "num_gavetas": 3},
        ],
    }

    pieces = CabinetBuilder.build_wardrobe_run(legacy)
    names = _names(pieces)

    assert any("Divisória Compartilhada 1" in name for name in names)
    assert any("Tubo Cabideiro" in name for name in names)
    assert any("Vão 2 - Prateleira 1" in name for name in names)
