# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Explosão visual temporária de peças para módulos do TrazoMob."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtGui import QMatrix4x4

_EXT_KEY = "trazomob_explode"
_DEFAULT_DISTANCE = 0.25  # metros de afastamento base quando factor == 1.0


def _copy_matrix(xf: QMatrix4x4 | None) -> QMatrix4x4:
    if xf is None:
        return QMatrix4x4()
    return QMatrix4x4(xf)


def _piece_local_center(piece: Any) -> tuple[float, float, float] | None:
    """Calcula o centro aproximado da peça no espaço local do módulo."""
    mesh = getattr(piece, "mesh", None)
    verts = getattr(mesh, "vertices", None) if mesh is not None else None
    if not verts:
        return None

    xf = getattr(piece, "xform", None)
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []

    for v in verts:
        if hasattr(v, "x") and hasattr(v, "y") and hasattr(v, "z"):
            vx, vy, vz = float(v.x), float(v.y), float(v.z)
        elif isinstance(v, (tuple, list)) and len(v) >= 3:
            vx, vy, vz = float(v[0]), float(v[1]), float(v[2])
        else:
            continue

        if xf is not None:
            from PySide6.QtGui import QVector3D

            p = xf.map(QVector3D(vx, vy, vz))
            vx, vy, vz = float(p.x()), float(p.y()), float(p.z())

        xs.append(vx)
        ys.append(vy)
        zs.append(vz)

    if not xs:
        return None

    return (
        (min(xs) + max(xs)) * 0.5,
        (min(ys) + max(ys)) * 0.5,
        (min(zs) + max(zs)) * 0.5,
    )


def _module_local_center(children: list[Any]) -> tuple[float, float, float]:
    centers = [c for c in (_piece_local_center(ch) for ch in children) if c is not None]
    if not centers:
        return (0.0, 0.0, 0.0)
    n = float(len(centers))
    return (
        sum(c[0] for c in centers) / n,
        sum(c[1] for c in centers) / n,
        sum(c[2] for c in centers) / n,
    )


def compute_piece_offset(
    piece: Any,
    module_center: tuple[float, float, float],
    factor: float = 1.0,
    base_distance: float = _DEFAULT_DISTANCE,
) -> tuple[float, float, float]:
    """Calcula o deslocamento visual (dx, dy, dz) de uma peça a partir do centro."""
    dist = float(base_distance) * float(factor)
    if abs(dist) < 1e-9:
        return (0.0, 0.0, 0.0)

    center = _piece_local_center(piece)
    if center is not None:
        vx = center[0] - module_center[0]
        vy = center[1] - module_center[1]
        vz = center[2] - module_center[2]
    else:
        vx, vy, vz = 0.0, 0.0, 0.0

    name = (getattr(piece, "name", "") or "").lower()
    # Reforço direcional semântico para peças de marcenaria
    if "porta" in name or "frente" in name or "gaveta" in name:
        vy += 0.20
    elif "fundo" in name:
        vy -= 0.20
    elif "tampo" in name or "topo" in name or "chapéu" in name or "chapeu" in name:
        vz += 0.20
    elif "base" in name or "rodape" in name or "rodapé" in name:
        vz -= 0.20
    elif "lateral" in name:
        if abs(vx) < 1e-4:
            vx = 0.20 if "dir" in name else -0.20

    norm = math.sqrt(vx * vx + vy * vy + vz * vz)
    if norm < 1e-6:
        return (0.0, 0.0, dist)

    scale = dist / norm
    return (vx * scale, vy * scale, vz * scale)


def is_exploded(module_group: Any) -> bool:
    """Retorna True se o módulo estiver atualmente em modo de vista explodida."""
    ext = getattr(module_group, "ext", None)
    if not isinstance(ext, dict):
        return False
    state = ext.get(_EXT_KEY)
    return isinstance(state, dict) and bool(state.get("active", False))


def explode_module(
    module_group: Any,
    factor: float = 1.0,
    viewport: Any = None,
) -> bool:
    """Aplica deslocamento visual temporário às peças do módulo."""
    children = getattr(module_group, "children", None)
    if not children:
        return False

    ext = getattr(module_group, "ext", None)
    if not isinstance(ext, dict):
        ext = {}
        module_group.ext = ext

    state = ext.get(_EXT_KEY)
    if isinstance(state, dict) and state.get("active", False):
        # Restaura antes de recalcular com novo fator
        collapse_module(module_group, viewport=None)

    saved_xforms: dict[int, QMatrix4x4] = {}
    for idx, child in enumerate(children):
        saved_xforms[idx] = _copy_matrix(getattr(child, "xform", None))

    mod_center = _module_local_center(list(children))

    for idx, child in enumerate(children):
        dx, dy, dz = compute_piece_offset(child, mod_center, factor=factor)
        orig = saved_xforms[idx]
        tr_mat = QMatrix4x4()
        tr_mat.translate(dx, dy, dz)
        child.xform = tr_mat * orig

    ext[_EXT_KEY] = {
        "active": True,
        "factor": float(factor),
        "original_xforms": saved_xforms,
    }

    if viewport is not None and hasattr(viewport, "update"):
        viewport.update()
    return True


def collapse_module(module_group: Any, viewport: Any = None) -> bool:
    """Recolhe as peças do módulo de volta às posições originais."""
    ext = getattr(module_group, "ext", None)
    if not isinstance(ext, dict):
        return False
    state = ext.get(_EXT_KEY)
    if not isinstance(state, dict) or not state.get("active", False):
        return False

    saved_xforms = state.get("original_xforms") or {}
    children = getattr(module_group, "children", None) or []
    for idx, child in enumerate(children):
        if idx in saved_xforms:
            child.xform = _copy_matrix(saved_xforms[idx])

    ext.pop(_EXT_KEY, None)

    if viewport is not None and hasattr(viewport, "update"):
        viewport.update()
    return True


def toggle_explode(
    module_group: Any,
    factor: float = 1.0,
    viewport: Any = None,
) -> bool:
    """Alterna entre vista explodida e recolhida. Retorna o novo estado (True = explodido)."""
    if is_exploded(module_group):
        collapse_module(module_group, viewport=viewport)
        return False
    explode_module(module_group, factor=factor, viewport=viewport)
    return True
