# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Fase 1 backend: WardrobeSpec model, rules, serialization and migration."""
from __future__ import annotations

import pytest

from trazomob.domain.wardrobe import (
    LEGACY_WARDROBE_TYPE,
    BaySpec,
    WardrobeSpec,
    ZoneSpec,
    zones_from_legacy_config,
)
from trazomob.domain.wardrobe_rules import (
    auto_door_count,
    infer_hardware,
    resolve_bay_widths,
    resolve_shared_panels,
    split_bays,
    standard_shelf_heights,
)


def _legacy_params() -> dict:
    return {
        "tipo": LEGACY_WARDROBE_TYPE,
        "nome": "Closet Casal",
        "largura": 2400.0,
        "altura": 2400.0,
        "profundidade": 600.0,
        "rodape": 100.0,
        "num_caixas": 3,
        "modo_caixaria": "unica",
        "num_portas": 3,
        "alt_maleiro_mm": 400.0,
        "esp_tamponamento_mm": 18.0,
        "recuo_portas_correr_mm": 70.0,
        "material_caixa": "MDF Branco TX 15mm",
        "material_frentes": "MDF Branco TX 18mm",
        "interiores": [
            {"conteudo": "cabideiro", "num_prateleiras": 0,
             "num_gavetas": 0, "cabideiro": True},
            {"conteudo": "misto", "num_prateleiras": 2,
             "num_gavetas": 0, "cabideiro": True},
            {"conteudo": "gavetas", "num_prateleiras": 0,
             "num_gavetas": 4, "cabideiro": False},
        ],
    }


# -- pure rules -------------------------------------------------------------

def test_split_bays_keeps_widths_within_limits():
    widths = split_bays(2400.0)

    assert len(widths) == 3
    assert sum(widths) == pytest.approx(2400.0)
    assert all(350.0 <= width <= 900.0 for width in widths)


def test_split_bays_respects_explicit_weights():
    widths = split_bays(2000.0, weights=[1.0, 3.0])

    assert widths == pytest.approx([500.0, 1500.0])


def test_split_bays_never_goes_below_the_minimum_width():
    widths = split_bays(1000.0, max_bay_mm=300.0, min_bay_mm=400.0)

    assert widths == pytest.approx([500.0, 500.0])


def test_auto_door_count_balances_panel_width():
    assert auto_door_count(1200.0) == 2
    assert auto_door_count(2400.0) == 4
    assert auto_door_count(0.0) == 0


def test_standard_shelf_heights_are_evenly_distributed():
    heights = standard_shelf_heights(1200.0, 3)

    assert heights == pytest.approx([300.0, 600.0, 900.0])


def test_resolve_bay_widths_distributes_free_space_by_weight():
    bays = [
        BaySpec(width_mm=800.0),
        BaySpec(weight=1.0),
        BaySpec(weight=3.0),
    ]

    widths = resolve_bay_widths(2400.0, bays, gap_mm=18.0)

    assert widths[0] == pytest.approx(800.0)
    assert widths[1] + widths[2] == pytest.approx(2400.0 - 36.0 - 800.0)
    assert widths[2] == pytest.approx(widths[1] * 3.0)


def test_resolve_shared_panels_marks_internal_dividers():
    roles = resolve_shared_panels([BaySpec(), BaySpec(), BaySpec()])

    assert roles["outer_left"] == "own"
    assert roles["outer_right"] == "own"
    assert roles["divider_0"] == "shared"
    assert roles["divider_1"] == "shared"


def test_resolve_shared_panels_respects_own_sides():
    roles = resolve_shared_panels([
        BaySpec(), BaySpec(side_panel="own"), BaySpec()])

    assert roles["divider_0"] == "own"
    assert roles["divider_1"] == "own"


# -- zone conversion --------------------------------------------------------

def test_legacy_config_expands_into_zones():
    zones = zones_from_legacy_config({
        "conteudo": "misto", "num_prateleiras": 2,
        "num_gavetas": 0, "cabideiro": True})

    assert [zone.kind for zone in zones] == ["hanging", "shelves"]
    assert zones[1].shelves == 2


def test_zones_collapse_back_to_legacy_interior():
    bay = BaySpec(interior=[
        ZoneSpec("drawers", drawers=4),
    ])

    legacy = bay.legacy_interior()

    assert legacy["conteudo"] == "gavetas"
    assert legacy["num_gavetas"] == 4
    assert legacy["zonas"] == [{
        "tipo": "gaveteiro", "altura_mm": None, "num_gavetas": 4}]


def test_legacy_zones_list_takes_precedence_over_aggregates():
    zones = zones_from_legacy_config({
        "conteudo": "personalizado",
        "zonas": [
            {"tipo": "gaveteiro", "altura_mm": 500, "num_gavetas": 3},
            {"tipo": "cabideiro", "altura_mm": 700},
        ],
    })

    assert [zone.kind for zone in zones] == ["drawers", "hanging"]
    assert zones[0].drawers == 3
    assert zones[0].height_mm == 500


# -- serialization and validation ------------------------------------------

def test_spec_serialization_round_trip_preserves_everything():
    spec = WardrobeSpec.from_module_params(_legacy_params())

    restored = WardrobeSpec.from_json(spec.to_json())

    assert restored.to_dict() == spec.to_dict()
    assert restored.width_mm == pytest.approx(2400.0)
    assert len(restored.bays) == 3
    assert [zone.kind for zone in restored.bays[1].interior] == [
        "hanging", "shelves"]


def test_validation_reports_coded_issues():
    spec = WardrobeSpec(width_mm=0.0, height_mm=-1.0, bays=[])
    spec.bays.append(BaySpec(width_mm=-10.0, front="magic", side_panel="?"))
    spec.bays[0].interior.append(ZoneSpec("unknown"))

    issues = spec.validation_issues()

    assert "width_non_positive" in issues
    assert "height_non_positive" in issues
    assert "bay_0_width_non_positive" in issues
    assert "bay_0_unsupported_front" in issues
    assert "bay_0_unsupported_side_panel" in issues
    assert "bay_0_unsupported_zone" in issues


def test_from_dict_accepts_legacy_module_params():
    spec = WardrobeSpec.from_dict(_legacy_params())

    assert spec.width_mm == pytest.approx(2400.0)
    assert len(spec.bays) == 3
    assert spec.fronts == "sliding"


# -- migration to/from legacy module parameters ----------------------------

def test_from_module_params_maps_dimensions_and_fronts():
    spec = WardrobeSpec.from_module_params(_legacy_params())

    assert spec.name == "Closet Casal"
    assert spec.width_mm == pytest.approx(2400.0)
    assert spec.height_mm == pytest.approx(2400.0)
    assert spec.plinth_mm == pytest.approx(100.0)
    assert spec.fronts == "sliding"
    assert spec.carcass_material == "MDF Branco TX 15mm"
    assert spec.front_material == "MDF Branco TX 18mm"
    assert len(spec.bays) == 3
    assert [zone.kind for zone in spec.bays[0].interior] == ["hanging"]
    assert [zone.kind for zone in spec.bays[1].interior] == [
        "hanging", "shelves"]
    assert spec.bays[2].interior[0].drawers == 4


def test_bay_widths_close_the_span_including_dividers():
    spec = WardrobeSpec.from_module_params(_legacy_params())

    widths = spec.bay_widths()

    assert len(widths) == 3
    assert sum(widths) + spec.side_panel_mm * 2 == pytest.approx(2400.0)
    assert all(width > 0 for width in widths)


def test_module_params_shim_round_trips_the_model():
    spec = WardrobeSpec.from_module_params(_legacy_params())

    params = spec.to_module_params()
    restored = WardrobeSpec.from_module_params(params)

    assert params["tipo"] == LEGACY_WARDROBE_TYPE
    assert params["num_caixas"] == 3
    assert params["modo_caixaria"] == "unica"
    assert params["num_portas"] == 3
    assert params["largura"] == pytest.approx(2400.0)
    assert params["interiores"][0]["conteudo"] == "cabideiro"
    assert params["interiores"][1]["conteudo"] == "misto"
    assert params["interiores"][2]["conteudo"] == "gavetas"
    assert restored.to_dict() == spec.to_dict()


def test_own_side_panels_switch_legacy_mode_to_isolated():
    spec = WardrobeSpec.from_module_params(_legacy_params())
    spec.bays[1].side_panel = "own"

    assert spec.to_module_params()["modo_caixaria"] == "isoladas"


def test_infer_hardware_from_fronts_and_zones():
    spec = WardrobeSpec.from_module_params(_legacy_params())

    hardware = infer_hardware(spec)

    assert sum(1 for item in hardware if item["kind"] == "sliding_track") == 3
    assert {"kind": "drawer_slide", "bay": 2, "count": 4} in hardware
    assert {"kind": "hanging_rod", "bay": 0, "count": 1} in hardware
