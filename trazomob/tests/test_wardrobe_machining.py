# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Per-zone hardware and drilling for continuous wardrobes (Fase E2)."""
from __future__ import annotations

from trazomob.domain.hardware import infer_module_hardware
from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
from trazomob.domain.wardrobe_machining import (
    wardrobe_hardware,
    wardrobe_machining,
    zone_bands,
    zone_machining,
)


def _spec() -> WardrobeSpec:
    return WardrobeSpec(
        width_mm=2700.0,
        height_mm=2400.0,
        depth_mm=600.0,
        plinth_mm=100.0,
        bays=[
            BaySpec(interior=[ZoneSpec("drawers", drawers=3), ZoneSpec("hanging")], top_zone_mm=400.0),
            BaySpec(interior=[ZoneSpec("shelves", shelves=4)], top_zone_mm=400.0),
            BaySpec(interior=[ZoneSpec("shoe", shelves=3)], top_zone_mm=400.0),
        ],
        fronts="sliding",
    )


def _by_key(items) -> dict[str, list]:
    out: dict[str, list] = {}
    for item in items:
        out.setdefault(item.key, []).append(item)
    return out


def test_zone_bands_stack_from_the_bay_floor():
    spec = _spec()
    bands = zone_bands(spec)

    bay0 = [band for band in bands if band.bay == 0]
    assert [band.zone_index for band in bay0] == [0, 1]
    assert bay0[0].z0_mm == 0.0
    assert bay0[0].z1_mm == bay0[1].z0_mm
    # Plinth and maleiro are removed from the usable height.
    assert bay0[1].z1_mm == 2400.0 - 100.0 - 400.0


def test_hardware_is_grouped_by_bay_and_zone():
    items = wardrobe_hardware(_spec())
    grouped = _by_key(items)

    drawers = grouped["corredica_50"]
    assert len(drawers) == 1
    assert drawers[0].quantidade == 3
    assert drawers[0].posicao == {"bay": 0, "zone": 0}

    rods = grouped["tubo_cabideiro"]
    assert len(rods) == 1
    assert rods[0].posicao == {"bay": 0, "zone": 1}

    pins = grouped["pino_cavilha_8"]
    assert sum(item.quantidade for item in pins if item.posicao and item.posicao["bay"] == 1) == 16
    assert {item.posicao["bay"] for item in pins} == {1, 2}

    tracks = grouped["trilho_correr"]
    assert len(tracks) == 3
    assert all(track.quantidade == 1 for track in tracks)


def test_hardware_uses_the_drawer_catalog_and_prices():
    items = wardrobe_hardware(_spec())
    drawers = next(item for item in items if item.key == "corredica_50")

    assert drawers.tipo == "corredica"
    assert drawers.preco_unitario > 0.0
    assert drawers.nome


def test_shallow_run_uses_short_slides():
    spec = _spec()
    spec.depth_mm = 450.0

    keys = {item.key for item in wardrobe_hardware(spec)}
    assert "corredica_40" in keys
    assert "corredica_50" not in keys


def test_leveling_feet_only_without_plinth():
    spec = _spec()
    spec.plinth_mm = 100.0
    assert "pes_nivelador" not in {item.key for item in wardrobe_hardware(spec)}

    spec.plinth_mm = 0.0
    assert "pes_nivelador" in {item.key for item in wardrobe_hardware(spec)}


def test_infer_module_hardware_delegates_for_continuous_runs():
    spec = _spec()
    params = {
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    }

    items = infer_module_hardware(params)

    assert {item.key for item in items} >= {
        "trilho_correr", "corredica_50", "tubo_cabideiro", "pino_cavilha_8",
    }
    assert all(item.posicao is not None for item in items)


def test_zone_machining_drills_both_sides_of_the_drawers():
    ops = zone_machining(_spec(), 0)

    slides = [op for op in ops if "Corrediça" in op.descricao]
    assert slides
    assert {op.face for op in slides} == {"esquerda", "direita"}
    assert all(op.descricao.startswith("Vão 1 / Zona 1") for op in slides)
    # Three drawers, three System-32 holes each, drilled on both laterals.
    assert len(slides) == 3 * 3 * 2


def test_zone_machining_drills_shelf_pins_only_for_shelf_zones():
    ops = zone_machining(_spec(), 1)

    assert ops
    assert all("Vão 2 / Zona 1" in op.descricao for op in ops)
    assert {op.face for op in ops} == {"esquerda", "direita"}

    empty = zone_machining(WardrobeSpec(width_mm=900.0, height_mm=2000.0,
                                      depth_mm=600.0, bays=[BaySpec()]), 0)
    assert empty == []


def test_wardrobe_machining_is_keyed_by_bay():
    machining = wardrobe_machining(_spec())

    assert set(machining) == {"bay_0", "bay_1", "bay_2"}
    assert machining["bay_0"]
    assert machining["bay_2"]


def test_hinged_bay_drills_hinge_cups():
    spec = _spec()
    spec.fronts = "none"
    for bay in spec.bays:
        bay.front = "hinged"

    ops = zone_machining(spec, 1)
    cups = [op for op in ops if "Porta" in op.descricao]

    assert cups
    # Two doors on the 876 mm bay and five cups per door at 2400 mm height;
    # the plate/screw holes use smaller diameters and are covered elsewhere.
    assert sum(1 for op in cups if op.diametro == 35.0) == 10

