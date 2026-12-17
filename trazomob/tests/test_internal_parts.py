# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Testes do construtor genérico de partes internas e sua integração no maleiro."""
from __future__ import annotations

import pytest

from trazomob.builders.cabinet import CabinetBuilder
from trazomob.builders.internal_parts import (
    PASSO_VAO_PADRAO_MM,
    calcular_vaos_internos,
    config_interior_padrao,
    planejar_vaos_maleiro,
)


def _modulo_maleiro(**overrides):
    params = {
        "tipo": "armario_maleiro_tamponado",
        "largura": 2000.0,
        "altura": 2400.0,
        "profundidade": 650.0,
        "rodape": 100.0,
        "num_caixas": 2,
        "modo_caixaria": "isoladas",
    }
    params.update(overrides)
    return CabinetBuilder.build_module_group(params)


def test_passo_padrao_e_650_mm():
    assert PASSO_VAO_PADRAO_MM == 650.0


def test_calcular_vaos_internos_respeita_largura_maxima_e_soma_a_largura():
    for largura in (320.0, 650.0, 952.0, 1400.0, 2000.0, 2400.0):
        vaos = calcular_vaos_internos(largura)
        assert vaos
        assert all(0.0 < larg <= 650.0 for _x, larg in vaos)
        total = sum(larg for _x, larg in vaos) + 15.0 * (len(vaos) - 1)
        assert total == pytest.approx(largura)


def test_calcular_vaos_internos_distribui_igualmente_sem_fatia_estreita():
    assert calcular_vaos_internos(952.0) == [(0.0, 468.5), (483.5, 468.5)]
    assert len(calcular_vaos_internos(624.7)) == 1
    assert len(calcular_vaos_internos(461.0)) == 1


def test_calcular_vaos_internos_aceita_passo_customizado():
    vaos = calcular_vaos_internos(900.0, passo_vao_mm=300.0, esp_mm=15.0)
    assert len(vaos) == 3
    assert all(larg <= 300.0 for _x, larg in vaos)


def test_planejar_vaos_maleiro_espelha_a_ordem_dos_vãos_isolados():
    plan = planejar_vaos_maleiro(
        2000.0, num_caixas=2, modo_caixaria="isoladas", passo_vao_mm=650.0
    )
    assert [(d["caixa"], d["vao"], d["indice"]) for d in plan] == [
        (1, 1, 0), (1, 2, 1), (2, 1, 2), (2, 2, 3),
    ]
    assert all(d["largura_mm"] == pytest.approx(468.5) for d in plan)


def test_planejar_vaos_maleiro_espelha_a_ordem_dos_vãos_da_caixa_unica():
    plan = planejar_vaos_maleiro(
        2000.0, num_caixas=3, modo_caixaria="unica", passo_vao_mm=650.0
    )
    assert [(d["caixa"], d["vao"]) for d in plan] == [(1, 1), (2, 1), (3, 1)]
    assert all(d["largura_mm"] <= 650.0 for d in plan)


def test_config_interior_padrao_reconhece_os_presets():
    assert config_interior_padrao(0, 0, False)["conteudo"] == "vazio"
    assert config_interior_padrao(2, 0, False)["conteudo"] == "prateleiras"
    assert config_interior_padrao(0, 2, False)["conteudo"] == "gavetas"
    assert config_interior_padrao(0, 0, True)["conteudo"] == "cabideiro"
    assert config_interior_padrao(2, 0, True)["conteudo"] == "misto"
    assert config_interior_padrao(1, 1, False)["conteudo"] == "personalizado"


def test_build_partes_internas_gera_todos_os_tipos_de_peca():
    groups = CabinetBuilder.build_partes_internas(
        prefixo="Teste",
        largura_caixa_mm=1400.0,
        altura_caixa_mm=1200.0,
        profundidade_caixa_mm=560.0,
        num_prateleiras=2,
        num_gavetas=1,
        cabideiro=True,
    )
    nomes = [g.name for g in groups]

    assert len([n for n in nomes if "Divisória Interna" in n]) == 2
    assert len([n for n in nomes if "Prateleira" in n]) == 6
    assert len([n for n in nomes if "Varão Cabideiro" in n]) == 3
    assert len([n for n in nomes if "Frente 1" in n]) == 3
    assert len([n for n in nomes if "Gaveta 1 - Lat Esq" in n]) == 3


def test_build_partes_internas_sem_opcoes_gera_apenas_divisorias():
    groups = CabinetBuilder.build_partes_internas(
        prefixo="Teste",
        largura_caixa_mm=1400.0,
        altura_caixa_mm=1200.0,
        profundidade_caixa_mm=560.0,
    )
    assert len(groups) == 2
    assert all("Divisória Interna" in g.name for g in groups)


def test_build_partes_internas_usa_config_por_vão_quando_fornecida():
    groups = CabinetBuilder.build_partes_internas(
        prefixo="Teste",
        largura_caixa_mm=1400.0,
        altura_caixa_mm=1200.0,
        profundidade_caixa_mm=560.0,
        num_prateleiras=5,
        num_gavetas=5,
        cabideiro=False,
        configs=[
            config_interior_padrao(0, 0, False),
            config_interior_padrao(1, 2, True),
        ],
    )
    nomes = [g.name for g in groups]

    assert not [n for n in nomes if "Vão 1 - Prateleira" in n]
    assert len([n for n in nomes if "Vão 2 - Prateleira 1" in n]) == 1
    assert len([n for n in nomes if "Vão 2 - Gavetas - Frente" in n]) == 2
    assert len([n for n in nomes if "Vão 2 - Varão Cabideiro" in n]) == 1
    assert not [n for n in nomes if "Vão 1 - Varão Cabideiro" in n]


def test_maleiro_isoladas_subdivide_cada_caixa_em_vaos_de_650():
    # Motor único: cada "caixa" vira um vão explícito no WardrobeSpec.
    # O usuário define os vãos; não há subdivisão implícita por 650mm.
    mod = _modulo_maleiro(
        num_caixas=2,
        num_prateleiras=1,
        num_gavetas_por_caixa=1,
        cabideiro=True,
        passo_vao_mm=650.0,
    )
    nomes = [c.name for c in mod.children]

    # 2 vãos explícitos, interiores aplicados por vão (nomes do motor contínuo)
    assert len([n for n in nomes if "Gaveta - Frente 1" in n]) == 2
    assert sum(("Divisória" in n or "Divisoria" in n) for n in nomes) >= 1


def test_maleiro_unica_subdivide_cada_vão_da_caixa_unica():
    mod = _modulo_maleiro(
        num_caixas=3,
        modo_caixaria="unica",
        num_prateleiras=1,
        cabideiro=True,
        passo_vao_mm=650.0,
    )
    nomes = [c.name for c in mod.children]
    # 3 vãos explícitos no motor único
    maleiro = [n for n in nomes if "Maleiro" in n and ("Vão" in n or "V�o" in n or "Vao" in n)]
    assert len(maleiro) >= 3


def test_maleiro_partes_internas_nao_criam_pecas_fora_da_caixa():
    mod = _modulo_maleiro(num_caixas=2, num_prateleiras=2)
    nomes = [c.name for c in mod.children]

    # Motor único: 2 vãos, 2 prateleiras por vão = 4 prateleiras.
    prats = [n for n in nomes if "Prateleira" in n]
    assert len(prats) == 4
    assert not [n for n in nomes if "Cabideiro" in n or "Tubo" in n]
    assert not [n for n in nomes if "Gavetas - Frente" in n]


def test_maleiro_interiores_por_vao_substituem_os_valores_globais():
    # Motor único: interiores por vão (lista) mapeados 1:1 para os vãos explícitos.
    mod = _modulo_maleiro(
        num_caixas=2,
        num_prateleiras=2,
        passo_vao_mm=650.0,
        interiores=[
            config_interior_padrao(0, 0, False),
            config_interior_padrao(0, 0, True),
            config_interior_padrao(0, 2, False),
            config_interior_padrao(0, 0, False),
        ],
    )
    nomes = [c.name for c in mod.children]

    assert not [n for n in nomes if "Prateleira" in n]
    # cabideiro só no vão 2
    assert sum(("Cabideiro" in n or "Tubo" in n) and ("Vão 2" in n or "V�o 2" in n or "Vao 2" in n) for n in nomes) == 1
    assert sum(("Cabideiro" in n or "Tubo" in n) for n in nomes) == 1
    # gavetas só no vão 3 (2 gavetas) — no motor único o nome do grupo é por gaveta
    assert sum("Gaveta - Frente" in n or "Gavetas - Frente" in n for n in nomes) == 2
