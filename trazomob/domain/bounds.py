# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Cálculo de limites AABB compartilhado entre domínio, interação e UI.

As funções aqui são puramente geométricas: podem ser usadas por ``domain`` sem
puxar ``interaction/``, ``ui/`` ou ``builders/``. Os módulos de interação
reexportam os mesmos objetos para preservar a API pública existente.
"""
from __future__ import annotations

from core.group import Group, iter_placements
from PySide6.QtGui import QVector3D

_MESH_LOCAL_BOUNDS_CACHE: dict[int, tuple] = {}
_MAX_MESH_BOUNDS_CACHE = 4096


def _mesh_local_bounds(mesh) -> tuple[float, float, float, float, float, float] | None:
    """AABB local em cache de uma malha, sem materializar ``DeferredMesh``."""
    if mesh is None:
        return None
    mesh_id = id(mesh)
    mut_serial = getattr(mesh, "_mut_serial", 0)
    is_deferred = type(mesh).__name__ == "DeferredMesh"

    if is_deferred:
        d = mesh.__dict__
        src = d.get("_deferred_source")
        plan = d.get("_deferred_plan")
        key = ("deferred", mut_serial, id(src), id(plan))
        cached = _MESH_LOCAL_BOUNDS_CACHE.get(mesh_id)
        if cached is not None and cached[0] == key:
            return cached[1]
        try:
            from ..integrations import platform as host
            local_points = host.local_points
            pts = local_points(mesh)
        except Exception:  # noqa: BLE001 - host opcional pode não estar disponível
            pts = None
        if pts is None or len(pts) == 0:
            return None
        mn = pts.min(axis=0)
        mx = pts.max(axis=0)
        bounds = (float(mn[0]), float(mx[0]), float(mn[1]), float(mx[1]), float(mn[2]), float(mx[2]))
    else:
        verts = getattr(mesh, "vertices", None)
        if not verts:
            return None
        n_v = len(verts)
        p0 = getattr(verts[0], "position", verts[0])
        p_last = getattr(verts[-1], "position", verts[-1])
        key = (
            mut_serial,
            n_v,
            (float(p0.x()), float(p0.y()), float(p0.z())),
            (float(p_last.x()), float(p_last.y()), float(p_last.z())),
        )
        cached = _MESH_LOCAL_BOUNDS_CACHE.get(mesh_id)
        if cached is not None and cached[0] == key:
            return cached[1]

        min_x = min_y = min_z = float("inf")
        max_x = max_y = max_z = float("-inf")
        for v in verts:
            p = getattr(v, "position", v)
            x, y, z = p.x(), p.y(), p.z()
            min_x = min(min_x, x)
            max_x = max(max_x, x)
            min_y = min(min_y, y)
            max_y = max(max_y, y)
            min_z = min(min_z, z)
            max_z = max(max_z, z)
        bounds = (min_x, max_x, min_y, max_y, min_z, max_z)

    if len(_MESH_LOCAL_BOUNDS_CACHE) >= _MAX_MESH_BOUNDS_CACHE:
        _MESH_LOCAL_BOUNDS_CACHE.clear()
    _MESH_LOCAL_BOUNDS_CACHE[mesh_id] = (key, bounds)
    return bounds


def get_entity_world_bounds(entity) -> tuple[float, float, float, float, float, float] | None:
    """AABB (min_x, max_x, min_y, max_y, min_z, max_z) em metros no espaço global."""
    if entity is None:
        return None

    if isinstance(entity, Group):
        min_x, max_x = float("inf"), float("-inf")
        min_y, max_y = float("inf"), float("-inf")
        min_z, max_z = float("inf"), float("-inf")
        found = False

        for pg, xf in iter_placements(entity):
            lb = _mesh_local_bounds(getattr(pg, "mesh", None))
            if lb is None:
                continue
            lx0, lx1, ly0, ly1, lz0, lz1 = lb
            if xf is None or (hasattr(xf, "isIdentity") and xf.isIdentity()):
                min_x = min(min_x, lx0)
                max_x = max(max_x, lx1)
                min_y = min(min_y, ly0)
                max_y = max(max_y, ly1)
                min_z = min(min_z, lz0)
                max_z = max(max_z, lz1)
                found = True
            else:
                for cx in (lx0, lx1):
                    for cy in (ly0, ly1):
                        for cz in (lz0, lz1):
                            p = xf.map(QVector3D(cx, cy, cz))
                            px, py, pz = p.x(), p.y(), p.z()
                            min_x = min(min_x, px)
                            max_x = max(max_x, px)
                            min_y = min(min_y, py)
                            max_y = max(max_y, py)
                            min_z = min(min_z, pz)
                            max_z = max(max_z, pz)
                            found = True

        if found:
            return (min_x, max_x, min_y, max_y, min_z, max_z)

    points = []
    if hasattr(entity, "vertices"):
        points = [getattr(v, "position", v) for v in entity.vertices]
    elif hasattr(entity, "a") and hasattr(entity, "b"):
        points = [entity.a, entity.b]

    if points:
        xs = [p.x() for p in points]
        ys = [p.y() for p in points]
        zs = [p.z() for p in points]
        return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    return None


def get_module_bounds(mod: Group) -> tuple[float, float, float, float, float, float] | None:
    """Limites AABB do módulo em coordenadas globais."""
    return get_entity_world_bounds(mod)


def get_bounds_min_projection(
    bounds: tuple[float, float, float, float, float, float],
    direction: QVector3D,
) -> float:
    """Projeção mínima da AABB do móvel ao longo de ``direction``."""
    min_x, max_x, min_y, max_y, _, _ = bounds
    corners = (
        (min_x, min_y),
        (max_x, min_y),
        (min_x, max_y),
        (max_x, max_y),
    )
    dx, dy = direction.x(), direction.y()
    return min(x * dx + y * dy for x, y in corners)


__all__ = [
    "get_bounds_min_projection",
    "get_entity_world_bounds",
    "get_module_bounds",
]
