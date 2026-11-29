# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Partes internas reaproveitáveis: vãos, divisórias, prateleiras, gavetas e cabideiro."""
from __future__ import annotations

from math import ceil

from core.group import Group

from ..builders.chapa_builder import build_chapa
from ..builders.chapa_spec import ChapaSpec, ModuloMaterialContext, PapelChapa
from ..builders.mesh_utils import create_board_group
from ..domain.materials_catalog import get_material_color
from .cabinet_caixa import CaixaMixin
from .drawers import CanonicalDrawerBuilder

#: Passo nominal de projeto. É uma largura *máxima* por vão: a largura final é
#: distribuída igualmente para não deixar uma fatia estreita no fim.
PASSO_VAO_PADRAO_MM = 650.0


def calcular_vaos_internos(
    largura_util_mm: float,
    passo_vao_mm: float = PASSO_VAO_PADRAO_MM,
    esp_mm: float = 15.0,
) -> list[tuple[float, float]]:
    """Divide a largura útil em vãos de no máximo ``passo_vao_mm``.

    Retorna ``(x_inicio, largura)`` relativo à origem da caixa, em milímetros.
    A espessura da divisória é descontada entre vãos, nunca dentro deles.
    """
    largura = max(0.0, float(largura_util_mm))
    if largura <= 0.0:
        return []

    passo = max(50.0, float(passo_vao_mm))
    esp = max(0.0, float(esp_mm))
    n_vaos = max(1, int(ceil((largura + esp) / (passo + esp))))
    larg_vao = (largura - (n_vaos - 1) * esp) / n_vaos
    if larg_vao <= 0.0:
        n_vaos = 1
        larg_vao = largura

    return [
        (v * (larg_vao + esp), larg_vao)
        for v in range(n_vaos)
    ]


class InternalPartsBuilder:
    """Construtor de peças internas para qualquer caixaria retangular."""

    @classmethod
    def build_partes_internas(
        cls,
        prefixo: str,
        largura_caixa_mm: float,
        altura_caixa_mm: float,
        profundidade_caixa_mm: float,
        passo_vao_mm: float = PASSO_VAO_PADRAO_MM,
        num_prateleiras: int = 0,
        num_gavetas: int = 0,
        cabideiro: bool = False,
        esp_mm: float = 15.0,
        material: str = "MDF Branco TX 15mm",
        material_fita: str | None = None,
        material_frentes: str | None = None,
        tipo_fundo: str = "rasgo",
        esp_fundo_mm: float = 6.0,
        recuo_fundo_mm: float = 10.0,
        gerar_furacao: bool = True,
        offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat_ctx: ModuloMaterialContext | None = None,
    ) -> list[Group]:
        """Gera divisórias, prateleiras, gavetas e cabideiro dentro de uma caixa.

        ``largura_caixa_mm``/``altura_caixa_mm``/``profundidade_caixa_mm`` já
        devem ser as medidas internas livres (sem laterais, tampo/base e fundo).
        """
        ox, oy, oz = offset
        A = max(0.0, float(altura_caixa_mm)) / 1000.0
        P = max(0.0, float(profundidade_caixa_mm)) / 1000.0
        E = max(0.0, float(esp_mm)) / 1000.0

        vaos = calcular_vaos_internos(largura_caixa_mm, passo_vao_mm, esp_mm)
        if not vaos or A <= 0.0 or P <= 0.0:
            return []

        # Peças internas param na face dianteira do fundo, nunca através dele.
        prof_util = max(
            0.05,
            P - CaixaMixin._calc_desconto_traseiro_fundo(
                tipo_fundo, esp_fundo_mm, recuo_fundo_mm
            ),
        )

        ctx = mat_ctx or ModuloMaterialContext(
            material_caixa=material,
            material_fita_caixa=material_fita,
            material_frentes=material_frentes,
        )
        cor = get_material_color(material)
        mat_frente = (ctx.material_frentes or material_frentes or material)
        groups: list[Group] = []

        # 1. Divisórias verticais entre os vãos de ~650 mm
        for d in range(len(vaos) - 1):
            x_div = ox + vaos[d + 1][0] / 1000.0 - E
            spec = ChapaSpec.resolve(
                nome=f"{prefixo} - Divisória Interna {d + 1}",
                papel=PapelChapa.DIVISORIA_VERTICAL,
                ctx=ctx,
                material_override=material,
                material_fita_override=material_fita,
                fita_override=(True, False, True, False),
            )
            groups.append(build_chapa(
                spec,
                (x_div, oy, oz),
                (E, prof_util, A),
                color=cor,
            ))

        for v_idx, (x_ini_mm, larg_vao_mm) in enumerate(vaos):
            x_vao = ox + x_ini_mm / 1000.0
            larg_vao = larg_vao_mm / 1000.0
            rotulo = f"{prefixo} - Vão {v_idx + 1}"

            # 2. Prateleiras distribuídas uniformemente no vão
            n_prat = max(0, int(num_prateleiras))
            for p in range(1, n_prat + 1):
                z_prat = oz + A * p / (n_prat + 1)
                groups.append(CaixaMixin.build_prateleira(
                    name=f"{rotulo} - Prateleira {p}",
                    origin=(x_vao, oy, z_prat),
                    size=(larg_vao, prof_util, E),
                    material=material,
                    fita_c1=True,
                    gerar_furacao=gerar_furacao,
                    material_fita=material_fita,
                    ctx=ctx,
                ))

            # 3. Pilha de gavetas do vão (frentes + caixas internas)
            n_gav = max(0, int(num_gavetas))
            if n_gav > 0:
                groups.extend(CanonicalDrawerBuilder.build_stack_gaveteiro(
                    prefixo=f"{rotulo} - Gavetas",
                    num_gavetas=n_gav,
                    x_vao=x_vao,
                    y_vao=oy,
                    z_vao=oz,
                    larg_vao=larg_vao,
                    prof_vao=prof_util,
                    alt_vao=A,
                    larg_frente=max(0.08, larg_vao - 0.006),
                    material_frente=mat_frente,
                    material_gaveta=material,
                    esp_gaveta_mm=float(esp_mm),
                    material_fita_gaveta=material_fita,
                    folga_corredica_mm=26.0,
                    mat_ctx=ctx,
                ))

            # 4. Varão de cabideiro na altura configurável do vão
            if cabideiro:
                z_cab = oz + A * 0.72
                groups.append(create_board_group(
                    f"{rotulo} - Varão Cabideiro",
                    (x_vao, oy + prof_util / 2.0, z_cab),
                    (larg_vao, 0.025, 0.015),
                    "Aluminio Anodizado",
                    color=(0.80, 0.82, 0.85),
                ))

        return groups
