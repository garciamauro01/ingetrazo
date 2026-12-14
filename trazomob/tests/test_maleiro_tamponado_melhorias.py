# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Testes unitários para melhorias do armário maleiro tamponado e gaveteiro canônico."""

from trazomob.builders.cabinet import CabinetBuilder
from trazomob.builders.parts import CustomPartsBuilder


def _bounds_x(groups):
    xs: list[float] = []

    def _walk(node) -> None:
        mesh = getattr(node, "mesh", None)
        if mesh and getattr(mesh, "vertices", None):
            for vertex in mesh.vertices:
                xs.append(float(vertex.position.x()))
        for child in getattr(node, "children", []) or []:
            _walk(child)

    for group in groups:
        _walk(group)
    return (min(xs), max(xs)) if xs else (0.0, 0.0)


def _build_maleiro(**overrides):
    params = {
        "tipo": "armario_maleiro_tamponado",
        "largura": 2400.0,
        "altura": 2500.0,
        "profundidade": 600.0,
        "num_caixas": 3,
    }
    params.update(overrides)
    return CabinetBuilder.build_module_group(params)


def test_gaveteiro_afastamento_lateral_opcoes():
    for af in ("ambos", "esquerdo", "direito", "nenhum"):
        pecas = CustomPartsBuilder.build_gaveteiro_avulso(
            largura_mm=600.0,
            altura_mm=800.0,
            profundidade_mm=500.0,
            num_gavetas=4,
            afastamento_lateral=af,
            offset=(1.2, 0.3, 0.1),
        )
        assert pecas, f"Nenhuma peça gerada para afastamento_lateral={af}"
        nomes = [p.name for p in pecas]
        tem_esq = any("Travessa Perpendicular Esq" in n for n in nomes)
        tem_dir = any("Travessa Perpendicular Dir" in n for n in nomes)
        assert tem_esq == (af in ("ambos", "esquerdo"))
        assert tem_dir == (af in ("ambos", "direito"))

        # Garante que nenhuma frente/gaveta saltou para fora do offset X=1.2..1.8
        min_x, max_x = _bounds_x(pecas)
        assert min_x >= 1.19
        assert max_x <= 1.81


def test_maleiro_tamponado_portas_e_ocultar():
    com_portas = _build_maleiro(num_portas=3, ocultar_portas=False)
    sem_portas = _build_maleiro(num_portas=3, ocultar_portas=True)

    assert any("Trilho" in g.name for g in com_portas.children)
    assert not any("Trilho" in g.name for g in sem_portas.children)


def test_maleiro_tamponado_zonas_flexiveis():
    # Passo largo para manter um vão interno por caixa: as zonas são por vão.
    mod = _build_maleiro(
        largura=2000.0,
        altura=2400.0,
        num_caixas=2,
        modo_caixaria="unica",
        passo_vao_mm=1200.0,
        ocultar_portas=True,
        interiores=[
            {
                "zonas": [
                    {"tipo": "gaveteiro", "altura_mm": 900.0, "num_gavetas": 4, "alinhamento": "esquerda", "largura_mm": 600.0, "afastamento_lateral": "direito"},
                    {"tipo": "cabideiro"},
                ]
            },
            {
                "zonas": [
                    {"tipo": "prateleiras", "num_prateleiras": 3},
                ]
            },
        ],
    )
    nomes = [g.name for g in mod.children]
    assert any("Cabideiro" in n for n in nomes)
    assert any("Prateleira" in n for n in nomes)
    assert any("Gaveta" in n for n in nomes)
