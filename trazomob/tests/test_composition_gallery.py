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


def test_catalog_lists_the_empty_run_starter():
    ids = {card["id"] for card in _run_cards()}

    assert ids == {"composicao_run_vazio"}


def test_every_run_card_has_a_valid_spec():
    for card in _run_cards():
        spec = WardrobeSpec.from_dict(card["wardrobe_spec"])
        assert spec.validation_issues() == []
        assert len(spec.bays) >= 2
        assert spec.width_mm > 0.0
        assert spec.height_mm > 0.0


def test_empty_starter_starts_with_empty_bays():
    card = _run_cards()[0]
    spec = WardrobeSpec.from_dict(card["wardrobe_spec"])

    assert len(spec.bays) == 3
    assert all(zone.kind == "empty" for bay in spec.bays for zone in bay.interior)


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

    icon = get_module_thumbnail("composicao_run_vazio")
    assert not icon.isNull()
