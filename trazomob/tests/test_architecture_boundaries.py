# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Regressões para as fronteiras de camada documentadas em ``docs/ARQUITETURA.md``."""
from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

DOMAIN_DIR = Path(__file__).resolve().parents[1] / "domain"
FORBIDDEN_LAYERS = {"ui", "builders", "wall", "interaction", "render"}


def _imported_top_levels(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                top = module.split(".")[0] if module else ""
            elif module.startswith("trazomob."):
                top = module.split(".")[1]
            else:
                top = module.split(".")[0] if module else ""
            if top:
                yield top
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                top = parts[1] if parts[0] == "trazomob" and len(parts) > 1 else parts[0]
                if top:
                    yield top


def test_domain_does_not_import_forbidden_layers():
    offenders: list[str] = []
    for path in sorted(DOMAIN_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for top in _imported_top_levels(tree):
            if top in FORBIDDEN_LAYERS:
                offenders.append(f"{path.name} -> {top}")

    assert not offenders, "domain depends on forbidden layers: " + ", ".join(offenders)


def test_scene_migration_accepts_injected_light_migration():
    from trazomob.domain.migration import migrate_scene_trazomob_entities

    calls: list[tuple] = []

    def fake_migrate_lights(scene, viewport) -> int:
        calls.append((scene, viewport))
        return 2

    scene = SimpleNamespace(groups=[])
    viewport = object()
    migrated = migrate_scene_trazomob_entities(
        scene, viewport, migrate_lights=fake_migrate_lights)

    assert migrated == 2
    assert calls == [(scene, viewport)]


def test_interaction_reexports_domain_bounds():
    from trazomob.domain.bounds import (
        get_bounds_min_projection,
        get_entity_world_bounds,
        get_module_bounds,
    )
    from trazomob.interaction.align_tools import get_entity_world_bounds as align_bounds
    from trazomob.interaction.magnetic_drag import (
        get_bounds_min_projection as snap_projection,
    )
    from trazomob.interaction.magnetic_drag import (
        get_module_bounds as snap_bounds,
    )

    assert align_bounds is get_entity_world_bounds
    assert snap_bounds is get_module_bounds
    assert snap_projection is get_bounds_min_projection
