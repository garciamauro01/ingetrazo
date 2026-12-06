# SPDX-License-Identifier: GPL-3.0-or-later
"""Testes para explosão visual temporária de módulos do TrazoMob."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtGui import QMatrix4x4, QVector3D

from trazomob.interaction.explode import (
    collapse_module,
    explode_module,
    is_exploded,
    toggle_explode,
)


def _make_piece(name: str, cx: float, cy: float, cz: float):
    mesh = SimpleNamespace(vertices=[(cx, cy, cz)])
    xf = QMatrix4x4()
    return SimpleNamespace(name=name, mesh=mesh, xform=xf)


def _translation_of(xf: QMatrix4x4) -> tuple[float, float, float]:
    p = xf.map(QVector3D(0.0, 0.0, 0.0))
    return (round(float(p.x()), 5), round(float(p.y()), 5), round(float(p.z()), 5))


def test_explode_and_collapse_restores_exact_positions():
    lat_esq = _make_piece("Lateral Esquerda", -0.4, 0.0, 0.5)
    lat_dir = _make_piece("Lateral Direita", 0.4, 0.0, 0.5)
    tampo = _make_piece("Tampo", 0.0, 0.0, 0.9)
    porta = _make_piece("Porta", 0.0, 0.3, 0.5)

    mod = SimpleNamespace(
        name="Armário Teste",
        children=[lat_esq, lat_dir, tampo, porta],
        ext={"trazomob_module": {"width": 0.8}},
    )

    assert not is_exploded(mod)

    ok = explode_module(mod, factor=1.0)
    assert ok is True
    assert is_exploded(mod)

    # Todas as peças devem ter sido deslocadas visualmente
    assert _translation_of(lat_esq.xform)[0] < 0.0
    assert _translation_of(lat_dir.xform)[0] > 0.0
    assert _translation_of(tampo.xform)[2] > 0.0
    assert _translation_of(porta.xform)[1] > 0.0

    # Recolher deve restaurar exatamente a posição original (0, 0, 0)
    ok_collapse = collapse_module(mod)
    assert ok_collapse is True
    assert not is_exploded(mod)

    for piece in mod.children:
        assert _translation_of(piece.xform) == (0.0, 0.0, 0.0)

    # Dados originais do módulo permanecem intactos
    assert mod.ext["trazomob_module"]["width"] == 0.8


def test_toggle_explode_alternates_state():
    p1 = _make_piece("Lateral Esquerda", -0.3, 0.0, 0.4)
    p2 = _make_piece("Lateral Direita", 0.3, 0.0, 0.4)
    mod = SimpleNamespace(name="Balcão", children=[p1, p2], ext={})

    assert toggle_explode(mod) is True
    assert is_exploded(mod) is True

    assert toggle_explode(mod) is False
    assert is_exploded(mod) is False
    assert _translation_of(p1.xform) == (0.0, 0.0, 0.0)
    assert _translation_of(p2.xform) == (0.0, 0.0, 0.0)
