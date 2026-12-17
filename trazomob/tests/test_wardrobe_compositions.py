# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Fase 0 do construtor de armários: templates, auto-preenchimento e Meus Armários."""
from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication

from trazomob.builders.cabinet import CabinetBuilder
from trazomob.domain import catalog
from trazomob.domain.auto_layout import plan_wall_fill
from trazomob.domain.wardrobe_templates import (
    MAX_CONTINUOUS_BACK_MM,
    MAX_MODULE_WIDTH_MM,
    WARDROBE_COMPOSITION_CATEGORY,
    composition_templates,
    expand_interior_cycle,
    interior_config,
    is_composition_template,
    is_wardrobe_module,
    split_wardrobe_modules,
    wardrobe_bay_count,
    wardrobe_door_count,
    wardrobe_internal_bay_count,
)


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _base_module() -> dict:
    return next(
        item
        for items in catalog.MODULE_CATALOG.values()
        for item in items
        if item.get("id") == "armario_maleiro_tamponado"
    )


def test_composition_templates_stay_legacy_and_catalog_exposes_empty_run():
    assert WARDROBE_COMPOSITION_CATEGORY in catalog.MODULE_CATALOG
    catalog_items = catalog.MODULE_CATALOG[WARDROBE_COMPOSITION_CATEGORY]
    legacy = composition_templates()
    assert len(legacy) >= 3
    for template in legacy:
        assert is_composition_template(template)
        assert template["num_caixas"] == wardrobe_bay_count(template["largura"])
        assert template["num_portas"] == wardrobe_door_count(template["largura"])
        assert len(template["interiores"]) == wardrobe_internal_bay_count(
            template["largura"], template["num_caixas"],
            modo_caixaria=template["modo_caixaria"])

    assert [item.get("id") for item in catalog_items] == ["composicao_run_vazio"]
    run = catalog_items[0]
    assert is_composition_template(run)
    assert run["template_of"] == "armario_continuo"
    assert run["wardrobe_spec"]["width_mm"] == run["largura"]


def test_expand_interior_cycle_repeats_and_copies():
    cycle = [interior_config("cabideiro", cabideiro=True)]
    expanded = expand_interior_cycle(cycle, 3)
    assert len(expanded) == 3
    assert expanded[0] == expanded[2]
    expanded[0]["cabideiro"] = False
    assert expanded[2]["cabideiro"] is True


def test_plan_wall_fill_armario_is_one_continuous_module():
    modulos = plan_wall_fill(2400.0, categoria="armario")

    assert len(modulos) == 1
    modulo = modulos[0]
    # single model: auto-fill plans a WardrobeSpec (continuous wardrobe)
    assert modulo.tipo == "armario_continuo"
    assert modulo.largura_mm == pytest.approx(2400.0)
    assert modulo.num_caixas == 3
    assert modulo.num_portas == 3
    assert modulo.wardrobe is not None
    assert len(modulo.wardrobe.get("bays", [])) == wardrobe_bay_count(2400.0)


@pytest.mark.parametrize("vao,n_caixas,n_portas", [
    (1800.0, 2, 2),
    (2400.0, 3, 3),
    (2600.0, 3, 3),
])
def test_armario_bay_and_door_rules(vao, n_caixas, n_portas):
    modulo = plan_wall_fill(vao, categoria="armário")[0]
    assert modulo.num_caixas == n_caixas
    assert modulo.num_portas == n_portas


@pytest.mark.parametrize("vao", [2601.0, 3200.0, 6000.0, 12000.0])
def test_wide_wardrobe_is_split_into_sheet_sized_modules(vao):
    modulos = plan_wall_fill(vao, categoria="armario")

    assert len(modulos) > 1
    assert sum(m.largura_mm for m in modulos) == pytest.approx(vao)
    for modulo in modulos:
        assert modulo.largura_mm <= MAX_MODULE_WIDTH_MM
        assert modulo.largura_mm / modulo.num_caixas <= MAX_CONTINUOUS_BACK_MM
        # single-model: each planned module carries an explicit WardrobeSpec
        assert modulo.wardrobe is not None
        assert len(modulo.wardrobe.get("bays", [])) == modulo.num_caixas


def test_bay_count_no_longer_caps_at_four():
    assert wardrobe_bay_count(6000.0) == 8
    assert wardrobe_bay_count(2400.0) == 3
    assert len(split_wardrobe_modules(6000.0)) == 3


def test_armario_category_accepts_alias():
    modulos = plan_wall_fill(2400.0, categoria="closet")
    assert modulos[0].tipo == "armario_continuo"
    assert modulos[0].wardrobe is not None


def test_template_default_params_use_real_builder_type(qapp):
    from trazomob.ui.module_ribbon import build_default_module_params

    template = composition_templates()[0]
    params = build_default_module_params(dict(template))

    # template source may be legacy-typed; the single engine migrates on build
    assert params["tipo"] == "armario_maleiro_tamponado"
    assert params["largura"] == template["largura"]
    assert params["altura"] == template["altura"]
    assert params["num_caixas"] == template["num_caixas"]

    grupo = CabinetBuilder.build_module_group(params)
    assert grupo is not None
    # migrated to the single wardrobe engine
    assert grupo.ext["trazomob_module"]["tipo"] == "armario_continuo"
    assert grupo.ext["trazomob_module"].get("wardrobe")


def test_build_user_module_preserves_wardrobe_interiors():
    base = _base_module()
    interiors = [interior_config("misto", num_prateleiras=2, cabideiro=True)]
    params = {
        "num_caixas": 3,
        "modo_caixaria": "unica",
        "passo_vao_mm": 650,
        "interiores": interiors,
    }

    novo = catalog.build_user_module(base, params, "Meu Closet")

    assert novo["num_caixas"] == 3
    assert novo["modo_caixaria"] == "unica"
    assert novo["interiores"] == interiors
    assert novo["interiores"] is not interiors


def test_meus_armarios_filters_user_modules(monkeypatch):
    armario = dict(_base_module(), id="user_meu_armario", nome="Meu Armário")
    balcao = {"id": "user_meu_balcao", "nome": "Meu Balcão", "tipo": "balcao"}
    monkeypatch.setattr(
        catalog, "modulos_usuario", lambda: [armario, balcao])

    resultado = catalog.modulos_usuario_armarios()

    assert [m["id"] for m in resultado] == ["user_meu_armario"]
    assert is_wardrobe_module(armario)
    assert not is_wardrobe_module(balcao)


class _FakeViewport:
    def __init__(self, scene):
        from core.history import History
        self.scene = scene
        self.history = History(scene)
        self.flash = ""

    def update(self):
        pass

    def notify_scene_changed(self):
        pass

    def flash_status(self, msg):
        self.flash = msg


class _FakeFace:
    def __init__(self):
        from PySide6.QtGui import QVector3D
        self.vertices = [
            QVector3D(0.0, 0.0, 0.0),
            QVector3D(3.0, 0.0, 0.0),
            QVector3D(3.0, 0.0, 2.6),
            QVector3D(0.0, 0.0, 2.6),
        ]


class _FakeWallManager:
    def __init__(self):
        from PySide6.QtGui import QVector3D

        from trazomob.wall.selection import WallFaceInfo
        self.selected_wall_face = WallFaceInfo(
            wall_group=None,
            face=_FakeFace(),
            segment_index=0,
            face_type="interna",
            normal=QVector3D(0.0, 1.0, 0.0),
            center=QVector3D(1.5, 0.0, 1.3),
        )
        self.active_placement_slot = None


def test_sidebar_auto_fill_armario_builds_one_continuous_module(qapp, monkeypatch):
    from core.scene import Scene
    from trazomob.ui.sidebar_panel import TrazoMobSidebarPanel
    from trazomob.wall.selection import WallSelectionManager

    fake_mgr = _FakeWallManager()
    monkeypatch.setattr(
        WallSelectionManager, "get_instance",
        classmethod(lambda cls, viewport=None, sidebar_panel=None: fake_mgr))

    scene = Scene()
    vp = _FakeViewport(scene)
    panel = TrazoMobSidebarPanel(None)
    panel._get_viewport = lambda: vp
    panel._get_scene = lambda: scene
    panel._ensure_form_built()
    panel.sp_parede_comprimento.setValue(2400)

    panel._auto_preencher_parede("armario")

    assert len(scene.groups) == 1
    params = scene.groups[0].ext["trazomob_module"]
    # Motor único: o armário é construído como wardrobe contínuo (spec explícita).
    assert params["tipo"] == "armario_continuo"
    assert float(params["largura"]) == pytest.approx(2400.0)
    spec = params.get("wardrobe") or params.get("wardrobe_spec") or {}
    bays = spec.get("bays", []) if isinstance(spec, dict) else []
    assert len(bays) >= 2
    assert "2400" in vp.flash


def test_builder_accepts_more_than_four_bays(qapp):
    # Motor único: legado migra para armário contínuo (sem limite de 4).
    from trazomob.domain.module_geometry import build_default_module_params

    params = build_default_module_params(dict(_base_module()))
    params.update({
        "largura": 2400.0,
        "altura": 2400.0,
        "profundidade": 600.0,
        "num_caixas": 6,
        "modo_caixaria": "isoladas",
        "num_portas": 3,
    })

    grupo = CabinetBuilder.build_module_group(params)

    nomes = [child.name for child in grupo.children]
    # 6 vãos => 5 divisórias (own/isoladas => 2 painéis por junção) ou 5 compartilhadas;
    # o invariante é: constrói os 6 vãos (divisórias de maleiro/topo por vão existem).
    assert len([n for n in nomes if "Divisória Maleiro Vão" in n or "Divisória Maleiro V�o" in n]) >= 6


def test_sidebar_auto_fill_wide_span_creates_several_modules(qapp, monkeypatch):
    from core.scene import Scene
    from trazomob.ui.sidebar_panel import TrazoMobSidebarPanel
    from trazomob.wall.selection import WallSelectionManager

    fake_mgr = _FakeWallManager()
    monkeypatch.setattr(
        WallSelectionManager, "get_instance",
        classmethod(lambda cls, viewport=None, sidebar_panel=None: fake_mgr))

    scene = Scene()
    vp = _FakeViewport(scene)
    panel = TrazoMobSidebarPanel(None)
    panel._get_viewport = lambda: vp
    panel._get_scene = lambda: scene
    panel._ensure_form_built()
    panel.sp_parede_comprimento.setValue(6000)

    panel._auto_preencher_parede("armario")

    assert len(scene.groups) > 1
    larguras = [
        float(g.ext["trazomob_module"]["largura"]) for g in scene.groups]
    assert sum(larguras) == pytest.approx(6000.0)
    assert max(larguras) <= MAX_MODULE_WIDTH_MM
    for grupo in scene.groups:
        params = grupo.ext["trazomob_module"]
        # single model: auto-fill generates a continuous wardrobe spec (no legacy caixaria flag)
        assert params.get("tipo") == "armario_continuo"
        wardrobe = params.get("wardrobe") or params.get("wardrobe_spec")
        assert isinstance(wardrobe, dict)
        bays = wardrobe.get("bays", [])
        assert len(bays) >= 2
        largura = float(params.get("largura") or wardrobe.get("width_mm") or 0)
        caixa = largura / max(1, len(bays))
        assert caixa <= MAX_CONTINUOUS_BACK_MM
    assert "6000" in vp.flash

