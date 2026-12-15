# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Assembly report per bay for continuous wardrobes (Fase E3)."""
from __future__ import annotations

from pathlib import Path

from trazomob.builders.cabinet import CabinetBuilder
from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
from trazomob.production.wardrobe_assembly import (
    bay_assembly,
    generate_wardrobe_assembly_html,
    save_wardrobe_assembly_html,
    spec_from_group,
)


def _spec() -> WardrobeSpec:
    return WardrobeSpec(
        width_mm=2700.0,
        height_mm=2400.0,
        depth_mm=600.0,
        plinth_mm=100.0,
        bays=[
            BaySpec(interior=[ZoneSpec("drawers", drawers=3), ZoneSpec("hanging")],
                    top_zone_mm=400.0),
            BaySpec(interior=[ZoneSpec("shelves", shelves=4)], top_zone_mm=400.0,
                    front="hinged"),
            BaySpec(interior=[ZoneSpec("shoe", shelves=3)], top_zone_mm=400.0),
        ],
        fronts="sliding",
    )


def test_bay_assembly_lists_widths_zones_and_fronts():
    sections = bay_assembly(_spec())

    assert len(sections) == 3
    assert [section["bay"] for section in sections] == [0, 1, 2]
    assert sections[0]["width_mm"] == 876.0
    assert sections[0]["front"] == "Porta de correr"
    assert sections[1]["front"].startswith("Portas de giro")
    assert [zone["kind"] for zone in sections[0]["zones"]] == ["drawers", "hanging"]


def test_zones_are_listed_bottom_up_with_heights():
    zones = bay_assembly(_spec())[0]["zones"]

    assert zones[0]["z0_mm"] == 0.0
    assert zones[0]["z1_mm"] == zones[1]["z0_mm"]
    assert zones[0]["height_mm"] > 0.0
    assert "Gavetas (3 un.)" in zones[0]["label"]
    assert "Cabideiro" in zones[1]["label"]


def test_hardware_and_machining_are_attributed_to_the_right_bay():
    sections = bay_assembly(_spec())

    bay0 = {item["key"]: item for item in sections[0]["hardware"]}
    assert bay0["corredica_50"]["quantidade"] == 3
    assert bay0["tubo_cabideiro"]["quantidade"] == 1

    bay1 = {item["key"]: item for item in sections[1]["hardware"]}
    assert bay1["pino_cavilha_8"]["quantidade"] == 16
    assert "dobradica_35mm" in bay1

    assert sections[0]["machining_count"] > 0
    assert all("Vão 1" in text for text in sections[0]["machining_descriptions"])
    assert sections[1]["machining_count"] > 0


def test_assembly_html_has_one_block_per_bay():
    html = generate_wardrobe_assembly_html(_spec(), project_name="Teste")

    assert "Montagem por Vão" in html
    assert "Teste" in html
    for index in range(1, 4):
        assert f"Vão {index}" in html
    assert "Ferragens deste vão" in html
    assert "Gavetas (3 un.)" in html


def test_assembly_html_is_saved(tmp_path: Path):
    target = tmp_path / "montagem.html"

    assert save_wardrobe_assembly_html(_spec(), str(target)) is True
    assert target.exists()
    assert "Vão 1" in target.read_text(encoding="utf-8")


def test_spec_is_read_back_from_a_built_run_group():
    spec = _spec()
    group = CabinetBuilder.build_module_group({
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    })

    restored = spec_from_group(group)

    assert restored is not None
    assert len(restored.bays) == 3
    assert restored.width_mm == spec.width_mm
