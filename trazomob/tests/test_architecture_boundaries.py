# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Regressões para as fronteiras de camada documentadas em ``docs/ARQUITETURA.md``."""
from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace
from typing import Any

PLUGIN_DIR = Path(__file__).resolve().parents[1]
DOMAIN_DIR = PLUGIN_DIR / "domain"
BUILDERS_DIR = PLUGIN_DIR / "builders"
FORBIDDEN_DOMAIN_LAYERS = {"ui", "builders", "wall", "interaction", "render", "production"}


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


def _offending_imports(directory: Path, forbidden: set[str]) -> list[str]:
    offenders: list[str] = []
    for path in sorted(directory.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for top in _imported_top_levels(tree):
            if top in forbidden:
                offenders.append(f"{path.name} -> {top}")
    return offenders


def test_domain_does_not_import_forbidden_layers():
    offenders = _offending_imports(DOMAIN_DIR, FORBIDDEN_DOMAIN_LAYERS)
    assert not offenders, "domain depends on forbidden layers: " + ", ".join(offenders)


def test_builders_do_not_import_production():
    offenders = _offending_imports(BUILDERS_DIR, {"production"})
    assert not offenders, "builders depend on production: " + ", ".join(offenders)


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


def test_production_shims_preserve_public_api():
    from trazomob.domain import machining as domain_machining
    from trazomob.domain.joint_resolver import JointResolver as DomainJointResolver
    from trazomob.production import machining as production_machining
    from trazomob.production.joint_resolver import JointResolver

    assert production_machining.MachiningOp is domain_machining.MachiningOp
    assert production_machining.make_hinge_cup_holes is domain_machining.make_hinge_cup_holes
    assert issubclass(JointResolver, DomainJointResolver)


def test_production_joint_resolver_shim_injects_default_renderer(monkeypatch):
    from trazomob.domain.joint_resolver import JointResolver as DomainJointResolver
    from trazomob.production import joint_resolver as shim

    seen: dict[str, Any] = {}

    def fake_resolve(cls, *args, **kwargs):
        seen.update(kwargs)

    def fake_apply(cls, pieces, render_ops):
        seen["render_ops"] = render_ops

    monkeypatch.setattr(DomainJointResolver, "resolve_module_joints", classmethod(fake_resolve))
    monkeypatch.setattr(DomainJointResolver, "apply_pending_machining_to_meshes", classmethod(fake_apply))

    shim.JointResolver.resolve_module_joints([])
    assert seen["render_ops"] is shim._default_render_ops

    shim.JointResolver.apply_pending_machining_to_meshes([])
    assert seen["render_ops"] is shim._default_render_ops


def test_bootstrap_facade_reexports_split_install():
    from trazomob import bootstrap
    from trazomob.integrations.bootstrap import (
        _LIGHT_DLGS,
        _RENDER_DLGS,
        install,
    )

    assert bootstrap.install is install
    assert bootstrap._LIGHT_DLGS is _LIGHT_DLGS
    assert bootstrap._RENDER_DLGS is _RENDER_DLGS
    assert len((PLUGIN_DIR / "bootstrap.py").read_text(encoding="utf-8").splitlines()) < 40


def test_bootstrap_context_follows_active_document(monkeypatch):
    from trazomob.integrations.bootstrap.context import BootstrapContext

    seen = []
    monkeypatch.setattr(
        "trazomob.integrations.bootstrap.context.active_viewport",
        lambda **kwargs: seen.append(kwargs) or "active",
    )
    ctx = BootstrapContext(app=object(), main_window=object(), viewport="initial")

    assert ctx.active_viewport() == "active"
    assert seen[-1]["viewport"] == "initial"

    ctx.viewport = None  # documento fechado
    ctx.active_viewport()
    assert seen[-1]["viewport"] is None
