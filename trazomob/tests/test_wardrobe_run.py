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


def module_params_of(group) -> dict:
    from trazomob.domain.schema import module_params
    return module_params(group)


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

    # Legado: migra para o motor único (WardrobeSpec). Cada caixa vira um vão
    # explícito com a configuração do usuário preservada (sem subdivisão oculta).
    assert any("Tubo Cabideiro" in name for name in names)
    assert any("Prateleira 1" in name for name in names)
    assert any("Gavetas - Frente 1" in name or "Gaveta - Frente 1" in name for name in names)


# -- composer form ----------------------------------------------------------

def test_composer_form_builds_a_valid_spec():
    from trazomob.domain.wardrobe_composer import build_spec_from_form

    spec = build_spec_from_form({
        "width_mm": 3000,
        "height_mm": 2400,
        "depth_mm": 600,
        "plinth_mm": 100,
        "fronts": "hinged",
        "bays": [
            {"kind": "hanging", "count": 0},
            {"kind": "shelves", "count": 5},
            {"kind": "drawers", "count": 4},
            {"kind": "empty", "count": 0},
        ],
    })

    assert spec.width_mm == pytest.approx(3000.0)
    assert spec.fronts == "hinged"
    assert len(spec.bays) == 4
    assert spec.bays[0].interior[0].kind == "hanging"
    assert spec.bays[1].interior[0].shelves == 5
    assert spec.bays[2].interior[0].drawers == 4
    assert spec.bays[3].interior == []
    assert spec.validation_issues() == []


def test_composer_default_cycle_repeats_contents():
    from trazomob.domain.wardrobe_composer import default_bay_forms

    forms = default_bay_forms(5)

    assert [form["kind"] for form in forms] == [
        "hanging", "shelves", "drawers", "hanging", "shelves"]


def test_composer_module_data_uses_the_run_builder():
    from trazomob.domain.wardrobe_composer import (
        build_spec_from_form,
        spec_to_module_data,
    )

    spec = build_spec_from_form({"width_mm": 2600, "bay_count": 3})
    data = spec_to_module_data(spec)

    assert data["template_of"] == "armario_continuo"
    assert data["largura"] == 2600
    assert data["wardrobe_spec"]["width_mm"] == pytest.approx(2600.0)
    assert len(data["wardrobe_spec"]["bays"]) == 3


def test_catalog_exposes_only_the_empty_run_starter():
    from trazomob.domain.catalog import MODULE_CATALOG
    from trazomob.domain.wardrobe_templates import WARDROBE_COMPOSITION_CATEGORY

    items = MODULE_CATALOG[WARDROBE_COMPOSITION_CATEGORY]
    assert [item.get("id") for item in items] == ["composicao_run_vazio"]
    assert items[0].get("template_of") == "armario_continuo"
    assert items[0].get("wardrobe_spec")


# -- sidebar integration ----------------------------------------------------

def test_spec_to_form_round_trips_the_main_contents():
    from trazomob.domain.wardrobe_composer import build_spec_from_form, spec_to_form

    original = build_spec_from_form({
        "width_mm": 3000,
        "height_mm": 2450,
        "depth_mm": 620,
        "fronts": "hinged",
        "bays": [
            {"kind": "hanging", "count": 0},
            {"kind": "shelves", "count": 6},
            {"kind": "drawers", "count": 3},
        ],
    })

    form = spec_to_form(original)
    rebuilt = build_spec_from_form(form)

    assert form["bay_count"] == 3
    assert [bay["kind"] for bay in form["bays"]] == [
        "hanging", "shelves", "drawers"]
    assert rebuilt.width_mm == pytest.approx(3000.0)
    assert rebuilt.fronts == "hinged"
    assert rebuilt.bays[1].interior[0].shelves == 6
    assert rebuilt.bays[2].interior[0].drawers == 3


def test_set_wardrobe_data_keeps_both_mirrors_in_sync():
    spec = _spec()
    params = {
        "tipo": "armario_continuo",
        "largura": 3200.0,
        "altura": 2400.0,
        "profundidade": 600.0,
        "wardrobe": spec.to_dict(),
    }
    master = CabinetBuilder.build_module_group(params)
    assert master is not None

    set_wardrobe_data(master, spec)
    stored = module_params_of(master)

    assert stored["wardrobe"] == stored["wardrobe_spec"]
    assert WardrobeSpec.from_dict(wardrobe_params(master)).width_mm == pytest.approx(3200.0)


def test_rebuild_persists_the_resized_spec():
    spec = _spec()
    params = {
        "tipo": "armario_continuo",
        "largura": 3200.0,
        "altura": 2400.0,
        "profundidade": 600.0,
        "wardrobe": spec.to_dict(),
        "wardrobe_spec": spec.to_dict(),
    }
    master = CabinetBuilder.build_module_group(params)
    assert master is not None

    stored = module_params_of(master)
    assert stored["wardrobe"]["width_mm"] == pytest.approx(3200.0)
    assert stored["wardrobe"]["bays"], "spec must survive the rebuild"


def test_composer_dialog_prefills_an_existing_spec(qapp):
    from trazomob.ui.wardrobe_composer_dialog import WardrobeComposerDialog

    spec = _spec()
    dialog = WardrobeComposerDialog(spec=spec)

    assert dialog.sp_width.value() == 3200
    assert dialog.sp_bays.value() == 3
    assert dialog.cb_fronts.currentData() == "sliding"
    data = dialog.module_data()
    assert data["template_of"] == "armario_continuo"
    assert len(data["wardrobe_spec"]["bays"]) == 3


def test_cutlist_counts_one_vertical_panel_per_shared_junction():
    """Acceptance: the cutlist has no duplicated side panels for shared bays."""
    from core.scene import Scene
    from trazomob.production.parts import extract_parts

    spec = _spec()
    mod = CabinetBuilder.build_module_group({
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    })
    scene = Scene()
    scene.groups.append(mod)
    scene.selection = {mod}

    parts = extract_parts(scene, selected_only=True)
    names = [part["nome"] for part in parts]

    # 3 bays share 2 dividers + 2 outer cladding panels = 4 vertical panels.
    vertices = [
        name for name in names
        if "Tamponamento Lateral" in name
        or "Divisória Compartilhada" in name
    ]
    assert len(vertices) == 4
    assert sum("Tamponamento Lateral" in name for name in vertices) == 2
    assert sum("Divisória Compartilhada" in name for name in vertices) == 2

    # Panels shared by the run are cut once, never once per bay.
    assert len([n for n in names if "Base Inferior Contínua" in n]) == 1
    assert len([n for n in names if "Topo Superior Contínuo" in n]) == 1
    assert len([n for n in names if "Divisória Maleiro" in n]) == 3


def test_composer_supports_multiple_zones_and_bay_attributes():
    """V2 form: stacked zones plus per-bay width, weight and side panel."""
    from trazomob.domain.wardrobe_composer import build_spec_from_form, spec_to_form

    spec = build_spec_from_form({
        "width_mm": 2600,
        "bays": [
            {
                "width_mm": 900,
                "weight": 2.0,
                "side_panel": "own",
                "zones": [
                    {"kind": "drawers", "count": 3},
                    {"kind": "hanging", "count": 0},
                    {"kind": "shelves", "count": 2},
                ],
            },
            {
                "width_mm": 0,
                "weight": 1.0,
                "side_panel": "shared",
                "zones": [{"kind": "shoe", "count": 4}],
            },
        ],
    })

    bay = spec.bays[0]
    assert [zone.kind for zone in bay.interior] == ["drawers", "hanging", "shelves"]
    assert bay.interior[0].drawers == 3
    assert bay.interior[2].shelves == 2
    assert bay.width_mm == pytest.approx(900.0)
    assert bay.weight == pytest.approx(2.0)
    assert bay.side_panel == "own"
    assert spec.bays[1].width_mm is None
    assert spec.bays[1].side_panel == "shared"

    form = spec_to_form(spec)
    assert [zone["kind"] for zone in form["bays"][0]["zones"]] == [
        "drawers", "hanging", "shelves"]
    rebuilt = build_spec_from_form(form)
    assert [zone.kind for zone in rebuilt.bays[0].interior] == [
        "drawers", "hanging", "shelves"]
    assert rebuilt.bays[0].width_mm == pytest.approx(900.0)
    assert rebuilt.bays[0].side_panel == "own"


def test_composer_dialog_edits_every_zone_of_a_bay(qapp):
    from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
    from trazomob.ui.wardrobe_composer_dialog import WardrobeComposerDialog

    spec = WardrobeSpec(
        width_mm=2400.0,
        bays=[
            BaySpec(interior=[ZoneSpec("drawers", drawers=3), ZoneSpec("hanging")],
                    width_mm=800.0, side_panel="own"),
            BaySpec(interior=[ZoneSpec("shelves", shelves=4)]),
        ],
        fronts="sliding",
    )
    dialog = WardrobeComposerDialog(spec=spec)

    assert dialog.table.rowCount() == 2
    assert dialog.table_zones.rowCount() == 3
    assert dialog._bay_rows[0]["side"].currentData() == "own"

    data = dialog.module_data()
    bays = data["wardrobe_spec"]["bays"]
    assert [zone["kind"] for zone in bays[0]["interior"]] == ["drawers", "hanging"]
    assert bays[0]["width_mm"] == pytest.approx(800.0)
    assert bays[0]["side_panel"] == "own"


def test_composer_dialog_bulk_actions_copy_and_reset_bays(qapp):
    from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
    from trazomob.ui.wardrobe_composer_dialog import WardrobeComposerDialog

    spec = WardrobeSpec(
        width_mm=3000.0,
        bays=[
            BaySpec(interior=[ZoneSpec("hanging")], width_mm=900.0, side_panel="own"),
            BaySpec(interior=[ZoneSpec("shelves", shelves=5)]),
            BaySpec(interior=[ZoneSpec("drawers", drawers=2)]),
        ],
        fronts="sliding",
    )
    dialog = WardrobeComposerDialog(spec=spec)
    dialog._apply_first_bay_to_all()
    bays = dialog._current_bays()
    assert all(bay["width_mm"] == pytest.approx(900.0) for bay in bays)
    assert all(bay["side_panel"] == "own" for bay in bays)
    assert all([z["kind"] for z in bay["zones"]] == ["hanging"] for bay in bays)

    dialog._reset_widths()
    bays = dialog._current_bays()
    assert all(bay["width_mm"] == pytest.approx(0.0) for bay in bays)


def test_composer_accessories_round_trip_into_the_model():
    from trazomob.domain.wardrobe_composer import build_spec_from_form, spec_to_form

    spec = build_spec_from_form({"width_mm": 2400, "bays": [{
        "zones": [
            {"kind": "hanging", "led": True, "mirror": True},
            {"kind": "shelves", "count": 2},
        ],
    }]})
    zone = spec.bays[0].interior[0]
    assert zone.led is True
    assert zone.mirror is True

    form = spec_to_form(spec)
    assert form["bays"][0]["zones"][0]["led"] is True
    assert form["bays"][0]["zones"][0]["mirror"] is True


def test_run_builds_led_and_mirror_accessories_per_zone():
    spec = WardrobeSpec(
        width_mm=2400.0,
        height_mm=2400.0,
        depth_mm=600.0,
        bays=[BaySpec(interior=[ZoneSpec("hanging", led=True, mirror=True)],
                      top_zone_mm=400.0)],
        fronts="sliding",
    )
    mod = CabinetBuilder.build_module_group({
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    })
    names = [piece.name for piece in mod.children]
    assert any("LED" in name for name in names)
    assert any("Espelho" in name for name in names)


def test_cutlist_counts_two_panels_for_an_own_boundary():
    """A bay that owns its side panel produces two separate cut pieces."""
    from core.scene import Scene
    from trazomob.production.parts import extract_parts

    spec = _spec(own_bay=1)
    mod = CabinetBuilder.build_module_group({
        "tipo": "armario_continuo",
        "largura": spec.width_mm,
        "altura": spec.height_mm,
        "profundidade": spec.depth_mm,
        "wardrobe": spec.to_dict(),
    })
    scene = Scene()
    scene.groups.append(mod)
    scene.selection = {mod}

    names = [part["nome"] for part in extract_parts(scene, selected_only=True)]
    assert sum("Divisória 1A" in name for name in names) == 1
    assert sum("Divisória 1B" in name for name in names) == 1
    assert not any("Divisória Compartilhada" in name for name in names)

