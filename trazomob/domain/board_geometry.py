# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Primitivas de geometria de chapas simples para entidades do domínio.

Este módulo existe para que catálogos do domínio (aramados, pontos MEP, etc.)
não precisem importar ``builders.mesh_utils`` apenas para desenhar uma caixa.
Amalha gerada aqui replica o caminho padrão de ``create_board_group`` sem
fitas, texturas, puxadores nem usinagens — exatamente o subconjunto usado por
essas entidades. Builders continuam usando a API completa em ``mesh_utils``.
"""
from __future__ import annotations

from core.group import Group
from core.mesh import Mesh
from PySide6.QtGui import QVector3D

from .materials_catalog import clamp_peca_to_sheet_limits, get_material_color
from .materials_registry import MaterialsRegistry

_RAW_MDF_COLOR = (0.74, 0.58, 0.42)


def _make_simple_board_mesh(
    origin: tuple[float, float, float],
    size: tuple[float, float, float],
    color: tuple[float, float, float],
) -> Mesh:
    """Malha de uma chapa rectangular com a face virada ao material e bordas cruas."""
    ox, oy, oz = origin
    sx, sy, sz = size
    mesh = Mesh()

    p0 = QVector3D(ox, oy, oz)
    p1 = QVector3D(ox + sx, oy, oz)
    p2 = QVector3D(ox + sx, oy + sy, oz)
    p3 = QVector3D(ox, oy + sy, oz)
    p4 = QVector3D(ox, oy, oz + sz)
    p5 = QVector3D(ox + sx, oy, oz + sz)
    p6 = QVector3D(ox + sx, oy + sy, oz + sz)
    p7 = QVector3D(ox, oy + sy, oz + sz)

    dims = [abs(sx), abs(sy), abs(sz)]
    min_dim = min(dims)

    if abs(sy - min_dim) < 1e-5:
        # Frente vertical (portas/gavetas): frente e trás recebem a cor do material.
        faces_data = [
            ([p0, p3, p2, p1], _RAW_MDF_COLOR),
            ([p4, p5, p6, p7], _RAW_MDF_COLOR),
            ([p0, p1, p5, p4], color),
            ([p2, p3, p7, p6], color),
            ([p0, p4, p7, p3], _RAW_MDF_COLOR),
            ([p1, p2, p6, p5], _RAW_MDF_COLOR),
        ]
    elif abs(sx - min_dim) < 1e-5:
        # Lateral (espessura em X): esquerda e direita recebem a cor do material.
        faces_data = [
            ([p0, p3, p2, p1], _RAW_MDF_COLOR),
            ([p4, p5, p6, p7], _RAW_MDF_COLOR),
            ([p0, p1, p5, p4], _RAW_MDF_COLOR),
            ([p2, p3, p7, p6], _RAW_MDF_COLOR),
            ([p0, p4, p7, p3], color),
            ([p1, p2, p6, p5], color),
        ]
    else:
        # Horizontal (base/prateleira): topo e base recebem a cor do material.
        faces_data = [
            ([p0, p3, p2, p1], color),
            ([p4, p5, p6, p7], color),
            ([p0, p1, p5, p4], _RAW_MDF_COLOR),
            ([p2, p3, p7, p6], _RAW_MDF_COLOR),
            ([p0, p4, p7, p3], _RAW_MDF_COLOR),
            ([p1, p2, p6, p5], _RAW_MDF_COLOR),
        ]

    for pts, face_color in faces_data:
        face = mesh.add_face(pts)
        face.attrs["color"] = face_color
    return mesh


def create_simple_board_group(
    name: str,
    origin: tuple[float, float, float],
    size: tuple[float, float, float],
    material: str,
    color: tuple[float, float, float] | None = None,
) -> Group:
    """Cria uma peça ``Group`` simples com metadados ``trazomob`` canônicos."""
    sx, sy, sz = clamp_peca_to_sheet_limits(*size, material=material)
    eff_color = color if color is not None else get_material_color(material)
    mesh = _make_simple_board_mesh(origin, (sx, sy, sz), eff_color)
    group = Group(mesh, name=name)

    dims_mm = sorted([abs(sx) * 1000.0, abs(sy) * 1000.0, abs(sz) * 1000.0])
    meta = {
        "nome": name,
        "material": material,
        "comprimento": round(dims_mm[2], 1),
        "largura": round(dims_mm[1], 1),
        "espessura": round(dims_mm[0], 1),
        "fita_c1": False,
        "fita_c2": False,
        "fita_l1": False,
        "fita_l2": False,
        "espessura_fita": 0.45,
        "ignorar_veio": MaterialsRegistry.get_instance().allows_rotation(str(material or "")),
        "operacoes": [],
        "_rendered_ops_count": 0,
    }
    if getattr(group, "ext", None) is None:
        group.ext = {}
    group.ext["trazomob"] = meta
    return group


__all__ = ["create_simple_board_group"]
