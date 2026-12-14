# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Composition library: curated run presets and their front-elevation thumbs."""
from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication

from trazomob.domain.catalog import MODULE_CATALOG
from trazomob.domain.wardrobe import WardrobeSpec
from trazomob.domain.wardrobe_templates import (
    WARDROBE_COMPOSITION_CATEGORY,
    wardrobe_run_templates,
)
from trazomob.ui.composition_thumbnails import (
    composition_pixmap,
    composition_thumbnail_path,
    get_composition_thumbnail,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _run_cards() -> list[dict]:
    return [
        item for item in MODULE_CATALOG[WARDROBE_COMPOSITION_CATEGORY]
        if item.get("template_of") == "armario_continuo"
    ]


def test_catalog_lists_the_new_composition_presets():
    ids = {card["id"] for card in _run_cards()}

    assert "composicao_run_closet_3zonas_3000" in ids
    assert "composicao_run_espelho_led_2400" in ids
    assert "composicao_run_divisorias_proprias_2700" in ids
    assert "composicao_run_torre_gavetas_1800" in ids
    assert len(ids) == len(_run_cards())


def test_every_run_card_has_a_valid_spec():
    for card in _run_cards():
        spec = WardrobeSpec.from_dict(card["wardrobe_spec"])
        assert spec.validation_issues() == []
        assert len(spec.bays) >= 2
        assert spec.width_mm > 0.0
        assert spec.height_mm > 0.0


def test_special_presets_carry_accessories_and_side_panels():
    cards = {card["id"]: card for card in _run_cards()}

    espelho = WardrobeSpec.from_dict(cards["composicao_run_espelho_led_2400"]["wardrobe_spec"])
    assert any(zone.mirror for bay in espelho.bays for zone in bay.interior)
    assert any(zone.led for bay in espelho.bays for zone in bay.interior)

    proprias = WardrobeSpec.from_dict(
        cards["composicao_run_divisorias_proprias_2700"]["wardrobe_spec"])
    assert all(bay.side_panel == "own" for bay in proprias.bays)

    zonas = WardrobeSpec.from_dict(cards["composicao_run_closet_3zonas_3000"]["wardrobe_spec"])
    assert any(len(bay.interior) > 1 for bay in zonas.bays)


def test_thumbnails_render_and_are_cached_to_png(qapp):
    for card in wardrobe_run_templates():
        spec = WardrobeSpec.from_dict(card["wardrobe_spec"])
        pixmap = composition_pixmap(spec, size=64)
        assert not pixmap.isNull()
        assert pixmap.width() == 64

        path = composition_thumbnail_path(card["id"])
        assert path.exists(), path
        icon = get_composition_thumbnail(card["id"])
        assert icon is not None
        assert not icon.isNull()


def test_module_thumbnail_uses_the_composition_drawing(qapp):
    from trazomob.ui.thumbnails import get_module_thumbnail

    icon = get_module_thumbnail("composicao_run_espelho_led_2400")
    assert not icon.isNull()
