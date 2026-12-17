# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import math
from typing import Any

from core.group import Group

from ..builders.chapa_builder import build_chapa
from ..builders.chapa_spec import ChapaSpec, ModuloMaterialContext, PapelChapa
from ..builders.fronts import FrentesKitBuilder
from ..builders.mesh_utils import create_board_group
from ..domain.wardrobe_templates import MAX_BOARD_LENGTH_MM

from .internal_parts import (
    PASSO_VAO_PADRAO_MM,
    InternalPartsBuilder,
    calcular_vaos_internos,
)
from .wardrobes import _chapa, _chapa_porta


class WardrobesSlidingMixin:
    """Builders de roupeiros com portas de correr e maleiro tamponado extraídos de ArmarioBuilder."""

    @classmethod
    def build_roupeiro_portas_correr(
        cls, largura_mm: float, altura_mm: float, prof_mm: float,
        num_portas: int = 2,
        num_vaos: int | None = None,
        esp_mm: float = 15.0, rodape_mm: float = 100.0,
        material: str = "MDF Branco TX 15mm", material_frentes: str | None = None,
        esp_frentes_mm: float | None = None,
        tipo_fundo: str = "rasgo", esp_fundo_mm: float = 6.0,
        recuo_fundo_mm: float = 10.0, prof_rasgo_mm: float = 5.0,
        folga_fundo_mm: float = 2.0,
        offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
        puxador_tipo: str = "perfil",
        puxador_cor: str = "preto", puxador_pos: str = "padrao", desconto_perfil_mm: float = 35.0,
        perfil_modelo: str = "gola",
        exibir_portas: bool = True,
        gerar_furacao: bool = True,
        dispositivo_fixacao: str = "minifix_cavilha",
        mat_ctx: ModuloMaterialContext | None = None,
    ) -> list[Group]:
        """Gera roupeiro de portas de correr com 2 ou 3 vaos/portas, trilhos duplos e maleiro continuo."""
        from PySide6.QtGui import QVector3D
        if mat_ctx is None:
            mat_ctx = ModuloMaterialContext(
                material_caixa=material,
                material_frentes=material_frentes or material,
            )
        mat_frente = material_frentes or material
        E_frente = (esp_frentes_mm or esp_mm) / 1000.0
        cor_frente = cls.get_material_color(mat_frente)

        # 2 ou 3 vaos (e respectivamente 2 ou 3 portas de correr)
        n_vaos = 3 if (num_vaos == 3 or num_portas == 3) else 2
        n_divisoes = n_vaos - 1  # 1 divisoria para 2 vaos, 2 divisorias para 3 vaos

        # Caixa estrutural modular do armario
        groups, info = cls.build_caixa_modular(
            prefixo=f"Roupeiro {n_vaos}V Correr",
            largura_mm=largura_mm,
            altura_mm=altura_mm,
            prof_mm=prof_mm,
            esp_mm=esp_mm,
            rodape_mm=rodape_mm,
            tipo_topo="fechado",
            material=material,
            offset=offset,
            tem_fundo=True,
            tipo_fundo=tipo_fundo,
            esp_fundo_mm=esp_fundo_mm,
            recuo_fundo_mm=recuo_fundo_mm,
            prof_rasgo_mm=prof_rasgo_mm,
            folga_fundo_mm=folga_fundo_mm,
            gerar_furacao=gerar_furacao,
            dispositivo_fixacao=dispositivo_fixacao,
        )

        ox, oy, oz = info["ox"], info["oy"], info["oz"]
        L = info["L"]
        A = info["A"]
        P = info["P"]
        E = info["E"]
        R = info["R"]
        cor = info["cor"]
        altura_caixa = info["altura_caixa"]
        larg_interna = info["largura_interna"]
        prof_util = P - cls._calc_desconto_traseiro_fundo(tipo_fundo, esp_fundo_mm, recuo_fundo_mm)

        # Recuo frontal de 65mm para acomodar trilhos duplos e portas de correr
        prof_sistema_correr = 0.065
        prof_int = prof_util - prof_sistema_correr
        recuo_trilhos = prof_sistema_correr

        # Largura util interna descontando as divisorias verticais
        larg_total_vaos = larg_interna - (n_divisoes * E)
        larg_vao = larg_total_vaos / n_vaos

        # Altura util interna da caixa
        alt_interna = altura_caixa - (2 * E)

        # Altura do maleiro superior (linha horizontal dos nichos de cima)
        # Padrao marcenaria: nicho de maleiro com ~400mm livre no topo
        h_maleiro_livre = min(0.45, max(0.35, alt_interna * 0.22))
        z_maleiro_base = oz + R + E + (alt_interna - h_maleiro_livre - E)
        h_divisoria_baixa = alt_interna - h_maleiro_livre - E

        # 1. Maleiro Superior continuo / com prateleiras em cada vao
        for v_i in range(n_vaos):
            x_prat = ox + E + v_i * (larg_vao + E)
            groups.append(_chapa(
                f"Roupeiro {n_vaos}V - Base Maleiro Vao {v_i + 1}",
                (x_prat, oy + recuo_trilhos, z_maleiro_base),
                (larg_vao, prof_int, E), material, fita_c1=True, color=cor
            ))

        # 2. Divisorias Verticais:
        # - Divisorias inferiores (do piso da caixa ate a base do maleiro)
        # - Divisorias superiores (do maleiro ate o teto da caixa)
        for d_i in range(n_divisoes):
            x_div = ox + E + (d_i + 1) * larg_vao + (d_i * E)

            # Divisoria Inferior
            groups.append(_chapa(
                f"Roupeiro {n_vaos}V - Divisoria Inferior {d_i + 1}",
                (x_div, oy + recuo_trilhos, oz + R + E),
                (E, prof_int, h_divisoria_baixa), material, fita_c1=True, color=cor
            ))

            # Divisoria Superior do Maleiro (separa os nichos superiores)
            groups.append(_chapa(
                f"Roupeiro {n_vaos}V - Divisoria Maleiro {d_i + 1}",
                (x_div, oy + recuo_trilhos, z_maleiro_base + E),
                (E, prof_int, h_maleiro_livre), material, fita_c1=True, color=cor
            ))

        # 3. Componentes internos por vao (Cabideiros / Sapateiras / Prateleiras):
        centro_y = oy + recuo_trilhos + (prof_int * 0.5)

        if n_vaos == 2:
            # Vao 1 (Esq): Cabideiro longo + Sapateira
            z_sap = oz + R + E + 0.35
            z_cab = z_maleiro_base - 0.06
            groups.append(_chapa(
                "Roupeiro 2V - Sapateira Esq",
                (ox + E, oy + recuo_trilhos, z_sap),
                (larg_vao, prof_int, E), material, fita_c1=True, color=cor
            ))
            groups.append(create_board_group(
                "Roupeiro 2V - Varao Cabideiro Esq",
                (ox + E, centro_y, z_cab),
                (larg_vao, 0.025, 0.015), "Aluminio Anodizado", color=(0.80, 0.82, 0.85)
            ))

            # Vao 2 (Dir): 4 Prateleiras organizadoras
            num_prat = 4
            espaco_p = h_divisoria_baixa / (num_prat + 1)
            x_dir = ox + E + larg_vao + E
            for idx in range(num_prat):
                zp = oz + R + E + espaco_p * (idx + 1)
                groups.append(_chapa(
                    f"Roupeiro 2V - Prateleira Dir {idx + 1}",
                    (x_dir, oy + recuo_trilhos, zp),
                    (larg_vao, prof_int, E), material, fita_c1=True, color=cor
                ))
        else:
            # 3 Vaos:
            # Vao 1 (Esq): Cabideiro para roupas longas / vestidos + Sapateira
            x_v1 = ox + E
            z_sap1 = oz + R + E + 0.35
            z_cab1 = z_maleiro_base - 0.06
            groups.append(_chapa(
                "Roupeiro 3V - Sapateira Vao 1",
                (x_v1, oy + recuo_trilhos, z_sap1),
                (larg_vao, prof_int, E), material, fita_c1=True, color=cor
            ))
            groups.append(create_board_group(
                "Roupeiro 3V - Varao Cabideiro Vao 1",
                (x_v1, centro_y, z_cab1),
                (larg_vao, 0.025, 0.015), "Aluminio Anodizado", color=(0.80, 0.82, 0.85)
            ))

            # Vao 2 (Centro): Torre de 4 Prateleiras
            x_v2 = ox + E + larg_vao + E
            num_prat = 4
            espaco_p = h_divisoria_baixa / (num_prat + 1)
            for idx in range(num_prat):
                zp = oz + R + E + espaco_p * (idx + 1)
                groups.append(_chapa(
                    f"Roupeiro 3V - Prateleira Central {idx + 1}",
                    (x_v2, oy + recuo_trilhos, zp),
                    (larg_vao, prof_int, E), material, fita_c1=True, color=cor
                ))

            # Vao 3 (Dir): Cabideiro Duplo (camisas em cima e calceiro embaixo)
            x_v3 = ox + E + (2 * (larg_vao + E))
            z_prat_meio = oz + R + E + (h_divisoria_baixa * 0.5)
            groups.append(_chapa(
                "Roupeiro 3V - Divisoria Horizontal Vao 3",
                (x_v3, oy + recuo_trilhos, z_prat_meio),
                (larg_vao, prof_int, E), material, fita_c1=True, color=cor
            ))
            groups.append(create_board_group(
                "Roupeiro 3V - Varao Cabideiro Superior Vao 3",
                (x_v3, centro_y, z_maleiro_base - 0.06),
                (larg_vao, 0.025, 0.015), "Aluminio Anodizado", color=(0.80, 0.82, 0.85)
            ))
            groups.append(create_board_group(
                "Roupeiro 3V - Varao Cabideiro Inferior Vao 3",
                (x_v3, centro_y, z_prat_meio - 0.06),
                (larg_vao, 0.025, 0.015), "Aluminio Anodizado", color=(0.80, 0.82, 0.85)
            ))

        # 4. Trilhos Duplos de Aluminio (Inferior e Superior)
        # Trilho Inferior
        groups.append(create_board_group(
            f"Roupeiro {n_vaos}V - Trilho Inferior",
            (ox + E, oy + 0.010, oz + R + E),
            (larg_interna, 0.045, 0.008), "Aluminio Anodizado", color=(0.75, 0.77, 0.80)
        ))
        # Trilho Superior
        groups.append(create_board_group(
            f"Roupeiro {n_vaos}V - Trilho Superior",
            (ox + E, oy + 0.010, oz + A - E - 0.035),
            (larg_interna, 0.045, 0.035), "Aluminio Anodizado", color=(0.75, 0.77, 0.80)
        ))

        # 5. Portas de Correr (se ativadas)
        if exibir_portas:
            # Transpasse entre folhas: 30mm por transpasse
            transpasse = 0.030
            larg_porta = (larg_interna + (n_divisoes * transpasse)) / n_vaos
            alt_porta = altura_caixa - (2 * E) - 0.015
            z_porta = oz + R + E + 0.008
            y_trilho_frontal = oy + 0.012
            y_trilho_traseiro = oy + 0.012 + E_frente + 0.012

            # Em portas de correr de roupeiros, o puxador/perfil padrão fica na lateral/extensão vertical da folha
            eff_pux_pos = puxador_pos
            if str(eff_pux_pos or "padrao").lower() in ("padrao", "auto", "superior", "topo"):
                eff_pux_pos = "extensao"

            if n_vaos == 2:
                # Porta 1: Esquerda (Trilho Traseiro) -> Desliza para a direita, puxador na esquerda
                p1 = _chapa_porta(
                    "Roupeiro Correr - Porta 1 Folha Traseira",
                    (ox + E, y_trilho_traseiro, z_porta),
                    (larg_porta, E_frente, alt_porta), mat_ctx,
                    color=cor_frente,
                    puxador_tipo=puxador_tipo, puxador_cor=puxador_cor, puxador_pos=eff_pux_pos,
                    desconto_perfil_mm=desconto_perfil_mm, perfil_modelo=perfil_modelo,
                    door_side="right"
                )
                if getattr(p1, "ext", None) is None:
                    p1.ext = {}
                p1.ext["slide_axis"] = QVector3D(1.0, 0.0, 0.0)
                p1.ext["slide_distance"] = float(larg_porta - transpasse - 0.02)
                groups.append(p1)

                # Porta 2: Direita (Trilho Frontal) -> Desliza para a esquerda, puxador na direita
                x_p2 = ox + E + larg_interna - larg_porta
                p2 = _chapa_porta(
                    "Roupeiro Correr - Porta 2 Folha Frontal",
                    (x_p2, y_trilho_frontal, z_porta),
                    (larg_porta, E_frente, alt_porta), mat_ctx,
                    color=cor_frente,
                    puxador_tipo=puxador_tipo, puxador_cor=puxador_cor, puxador_pos=eff_pux_pos,
                    desconto_perfil_mm=desconto_perfil_mm, perfil_modelo=perfil_modelo,
                    door_side="left"
                )
                if getattr(p2, "ext", None) is None:
                    p2.ext = {}
                p2.ext["slide_axis"] = QVector3D(-1.0, 0.0, 0.0)
                p2.ext["slide_distance"] = float(larg_porta - transpasse - 0.02)
                groups.append(p2)

            elif n_vaos == 3:
                # 3 Portas:
                # Porta 1 (Esq, trilho traseiro) -> corre para a direita, puxador na esquerda
                # Porta 2 (Centro, trilho frontal) -> corre para a direita, puxador na esquerda
                # Porta 3 (Dir, trilho traseiro) -> corre para a esquerda, puxador na direita
                x_p1 = ox + E
                p1 = _chapa_porta(
                    "Roupeiro Correr - Porta 1 Esq (Interna)",
                    (x_p1, y_trilho_traseiro, z_porta),
                    (larg_porta, E_frente, alt_porta), mat_ctx,
                    color=cor_frente,
                    puxador_tipo=puxador_tipo, puxador_cor=puxador_cor, puxador_pos=eff_pux_pos,
                    desconto_perfil_mm=desconto_perfil_mm, perfil_modelo=perfil_modelo,
                    door_side="right"
                )
                if getattr(p1, "ext", None) is None:
                    p1.ext = {}
                p1.ext["slide_axis"] = QVector3D(1.0, 0.0, 0.0)
                p1.ext["slide_distance"] = float(larg_porta)
                groups.append(p1)

                x_p2 = ox + E + (larg_interna * 0.5) - (larg_porta * 0.5)
                p2 = _chapa_porta(
                    "Roupeiro Correr - Porta 2 Centro (Externa)",
                    (x_p2, y_trilho_frontal, z_porta),
                    (larg_porta, E_frente, alt_porta), mat_ctx,
                    color=cor_frente,
                    puxador_tipo=puxador_tipo, puxador_cor=puxador_cor, puxador_pos=eff_pux_pos,
                    desconto_perfil_mm=desconto_perfil_mm, perfil_modelo=perfil_modelo,
                    door_side="both"
                )
                if getattr(p2, "ext", None) is None:
                    p2.ext = {}
                p2.ext["slide_axis"] = QVector3D(1.0, 0.0, 0.0)
                p2.ext["slide_distance"] = float(larg_porta - transpasse)
                groups.append(p2)

                x_p3 = ox + E + larg_interna - larg_porta
                p3 = _chapa_porta(
                    "Roupeiro Correr - Porta 3 Dir (Interna)",
                    (x_p3, y_trilho_traseiro, z_porta),
                    (larg_porta, E_frente, alt_porta), mat_ctx,
                    color=cor_frente,
                    puxador_tipo=puxador_tipo, puxador_cor=puxador_cor, puxador_pos=eff_pux_pos,
                    desconto_perfil_mm=desconto_perfil_mm, perfil_modelo=perfil_modelo,
                    door_side="left"
                )
                if getattr(p3, "ext", None) is None:
                    p3.ext = {}
                p3.ext["slide_axis"] = QVector3D(-1.0, 0.0, 0.0)
                p3.ext["slide_distance"] = float(larg_porta)
                groups.append(p3)

        return groups

    @classmethod
    def build_wardrobe_run(cls, *args, **kwargs):
        from .cabinet import CabinetBuilder
        return CabinetBuilder.build_wardrobe_run(*args, **kwargs)

    @classmethod
    def build_armario_maleiro_tamponado(
        cls,
        largura_mm: float,
        altura_mm: float,
        prof_mm: float,
        num_caixas: int = 2,
        modo_caixaria: str = "isoladas",  # "isoladas" ou "unica"
        esp_mm: float = 15.0,
        esp_tamponamento_mm: float = 18.0,
        tipo_tamponamento_esq: str = "fechado",  # "fechado" ou "regua"
        tipo_tamponamento_dir: str = "fechado",  # "fechado" ou "regua"
        larg_regua_tamponamento_mm: float = 100.0,
        recuo_portas_correr_mm: float = 70.0,
        rodape_mm: float = 100.0,
        recuo_rodape_mm: float = 30.0,
        alt_maleiro_mm: float = 400.0,
        num_prateleiras: int = 0,
        num_gavetas_por_caixa: int = 0,
        alt_gaveteiro_mm: float = 900.0,
        alinhamento_gaveteiro: str = "total",
        largura_gaveteiro_mm: float = 600.0,
        afastamento_gaveteiro: str = "ambos",
        cabideiro: bool = False,
        num_portas: int | None = None,
        ocultar_portas: bool = False,
        passo_vao_mm: float = 650.0,
        material: str = "MDF Branco TX 15mm",
        material_tamponamento: str | None = None,
        tipo_fundo: str = "rasgo",
        esp_fundo_mm: float = 6.0,
        recuo_fundo_mm: float = 10.0,
        offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat_ctx: ModuloMaterialContext | None = None,
        interiores: list[dict] | None = None,
    ) -> list[Group]:
        """Compatibilidade: delega ao motor único de armário contínuo (WardrobeSpec).

        Mantido apenas para compatibilidade de API; não é um caminho paralelo.
        """
        from ..domain.wardrobe import WardrobeSpec

        params = {
            "tipo": "armario_maleiro_tamponado",
            "largura": float(largura_mm),
            "altura": float(altura_mm),
            "profundidade": float(prof_mm),
            "num_caixas": int(num_caixas),
            "modo_caixaria": str(modo_caixaria),
            "espessura": float(esp_mm),
            "esp_tamponamento_mm": float(esp_tamponamento_mm),
            "tipo_tamponamento_esq": str(tipo_tamponamento_esq),
            "tipo_tamponamento_dir": str(tipo_tamponamento_dir),
            "larg_regua_tamponamento_mm": float(larg_regua_tamponamento_mm),
            "recuo_portas_correr_mm": float(recuo_portas_correr_mm),
            "rodape": float(rodape_mm),
            "recuo_rodape_mm": float(recuo_rodape_mm),
            "alt_maleiro_mm": float(alt_maleiro_mm),
            "num_prateleiras": int(num_prateleiras),
            "num_gavetas_por_caixa": int(num_gavetas_por_caixa),
            "alt_gaveteiro_mm": float(alt_gaveteiro_mm),
            "alinhamento_gaveteiro": str(alinhamento_gaveteiro),
            "largura_gaveteiro_mm": float(largura_gaveteiro_mm),
            "afastamento_gaveteiro": str(afastamento_gaveteiro),
            "cabideiro": bool(cabideiro),
            "num_portas": num_portas,
            "ocultar_portas": bool(ocultar_portas),
            "passo_vao_mm": float(passo_vao_mm),
            "material": str(material),
            "material_tamponamento": material_tamponamento,
            "tipo_fundo": str(tipo_fundo),
            "esp_fundo_mm": float(esp_fundo_mm),
            "recuo_fundo_mm": float(recuo_fundo_mm),
        }
        if interiores is not None:
            params["interiores"] = interiores
        spec = WardrobeSpec.from_module_params(params)
        spec.width_mm = float(largura_mm)
        spec.height_mm = float(altura_mm)
        spec.depth_mm = float(prof_mm)
        spec.plinth_mm = float(rodape_mm)
        return cls.build_wardrobe_run(
            spec,
            esp_mm=float(esp_mm),
            rodape_mm=float(rodape_mm),
            recuo_rodape_mm=float(recuo_rodape_mm),
            passo_vao_mm=float(passo_vao_mm),
            material=str(material),
            material_frentes=None,
            material_tamponamento=material_tamponamento,
            tipo_fundo=str(tipo_fundo),
            esp_fundo_mm=float(esp_fundo_mm),
            recuo_fundo_mm=float(recuo_fundo_mm),
            offset=offset,
            mat_ctx=mat_ctx,
            ocultar_portas=bool(ocultar_portas),
        )

    @classmethod
    def _build_interior_caixa_maleiro(
        cls,
        *,
        prefixo: str,
        x_caixa: float,
        y_caixa: float,
        z_caixa: float,
        larg_caixa_m: float,
        prof_m: float,
        alt_m: float,
        esp_mm: float,
        material: str,
        cor: tuple[float, float, float],
        passo_vao_mm: float,
        configs: list[dict] | None,
        num_gavetas: int = 0,
        alt_gaveteiro_mm: float = 900.0,
        alinhamento_gaveteiro: str = "total",
        largura_gaveteiro_mm: float = 600.0,
        afastamento_gaveteiro: str = "ambos",
        cabideiro: bool = False,
        num_prateleiras: int = 0,
        mat_ctx: ModuloMaterialContext | None = None,
    ) -> list[Group]:
        """Subdivide uma caixa/vão em vãos de até ``passo_vao_mm``.

        ``configs`` segue a ordem global dos vãos internos (a mesma de
        ``planejar_vaos_maleiro``); cada item configura o interior do seu vão.
        Sem zonas empilhadas, delega ao construtor canônico de partes internas
        (prateleiras, gavetas e cabideiro com a mesma geometria usada em todo
        o plugin). Configurações com ``zonas`` são empilhadas vão a vão.
        """
        zonas_presentes = any(
            isinstance(cfg, dict) and cfg.get("zonas") for cfg in (configs or [])
        )
        if not zonas_presentes:
            mat_fita = mat_ctx.material_fita_caixa if mat_ctx else None
            mat_frentes = mat_ctx.material_frentes if mat_ctx else None
            return InternalPartsBuilder.build_partes_internas(
                prefixo=prefixo,
                largura_caixa_mm=larg_caixa_m * 1000.0,
                altura_caixa_mm=alt_m * 1000.0,
                profundidade_caixa_mm=prof_m * 1000.0,
                passo_vao_mm=passo_vao_mm,
                num_prateleiras=num_prateleiras,
                num_gavetas=num_gavetas,
                cabideiro=cabideiro,
                esp_mm=esp_mm,
                material=material,
                material_fita=mat_fita,
                material_frentes=mat_frentes,
                tipo_fundo="nenhum",
                offset=(x_caixa, y_caixa, z_caixa),
                mat_ctx=mat_ctx,
                configs=configs,
            )

        groups: list[Group] = []
        vaos = calcular_vaos_internos(larg_caixa_m * 1000.0, passo_vao_mm, esp_mm)
        if not vaos:
            return groups

        E = esp_mm / 1000.0
        for d in range(len(vaos) - 1):
            x_div = x_caixa + vaos[d + 1][0] / 1000.0 - E
            groups.append(_chapa(
                f"{prefixo} - Divisória Interna {d + 1}",
                (x_div, y_caixa, z_caixa),
                (E, prof_m, alt_m),
                material, fita_c1=True, color=cor,
            ))

        for idx, (x_ini_mm, larg_mm) in enumerate(vaos):
            cfg = configs[idx] if (configs is not None and idx < len(configs)) else {}
            groups.extend(cls._build_interior_vao_maleiro(
                prefixo=f"{prefixo} - Vão {idx + 1}",
                x_vao=x_caixa + x_ini_mm / 1000.0,
                y_vao=y_caixa,
                z_vao=z_caixa,
                larg_vao_m=larg_mm / 1000.0,
                prof_vao_m=prof_m,
                alt_vao_m=alt_m,
                esp_mm=esp_mm,
                material=material,
                cor=cor,
                num_gavetas=int(cfg.get("num_gavetas", num_gavetas) or 0),
                alt_gaveteiro_mm=float(cfg.get("alt_gaveteiro_mm", alt_gaveteiro_mm) or 900.0),
                alinhamento_gaveteiro=str(cfg.get("alinhamento_gaveteiro", alinhamento_gaveteiro) or "total"),
                largura_gaveteiro_mm=float(cfg.get("largura_gaveteiro_mm", largura_gaveteiro_mm) or 600.0),
                afastamento_gaveteiro=str(cfg.get("afastamento_gaveteiro", afastamento_gaveteiro) or "ambos"),
                cabideiro=bool(cfg.get("cabideiro", cabideiro)),
                num_prateleiras=int(cfg.get("num_prateleiras", num_prateleiras) or 0),
                zonas=cfg.get("zonas"),
                rotulo_cabideiro="Varão Cabideiro",
                mat_ctx=mat_ctx,
            ))
        return groups

    @classmethod
    def _build_interior_vao_maleiro(
        cls,
        *,
        prefixo: str,
        x_vao: float,
        y_vao: float,
        z_vao: float,
        larg_vao_m: float,
        prof_vao_m: float,
        alt_vao_m: float,
        esp_mm: float,
        material: str,
        cor: tuple[float, float, float],
        num_gavetas: int = 0,
        alt_gaveteiro_mm: float = 900.0,
        alinhamento_gaveteiro: str = "total",
        largura_gaveteiro_mm: float = 600.0,
        afastamento_gaveteiro: str = "ambos",
        cabideiro: bool = False,
        num_prateleiras: int = 0,
        zonas: list[dict] | None = None,
        rotulo_cabideiro: str = "Tubo Cabideiro",
        mat_ctx: ModuloMaterialContext | None = None,
    ) -> list[Group]:
        """Constrói o interior de um vão do maleiro com divisão horizontal:
        - Se ``zonas`` for informado, empilha cada zona de baixo para cima
          (tipos: ``gaveteiro``, ``cabideiro``, ``prateleiras``, ``vao_livre``).
        - Caso contrário, usa a zona inferior de gaveteiro (se ``num_gavetas > 0``)
          e preenche o restante acima com cabideiro e/ou prateleiras.
        """
        from .parts import CustomPartsBuilder

        groups: list[Group] = []
        E = esp_mm / 1000.0

        def _add_gaveteiro(z_base: float, alt_m: float, n_gav: int, alin: str, larg_mm: float, afast: str) -> None:
            if n_gav <= 0 or alt_m <= 0.20:
                return
            alin_n = str(alin or "total").strip().lower()
            if alin_n in ("esquerda", "esq", "left"):
                larg_gav_m = min(larg_vao_m, max(0.25, larg_mm / 1000.0))
                x_gav = x_vao
            elif alin_n in ("direita", "dir", "right"):
                larg_gav_m = min(larg_vao_m, max(0.25, larg_mm / 1000.0))
                x_gav = x_vao + larg_vao_m - larg_gav_m
            else:
                larg_gav_m = larg_vao_m
                x_gav = x_vao

            groups.extend(CustomPartsBuilder.build_gaveteiro_avulso(
                largura_mm=larg_gav_m * 1000.0,
                altura_mm=alt_m * 1000.0,
                profundidade_mm=prof_vao_m * 1000.0,
                num_gavetas=n_gav,
                esp_mm=esp_mm,
                rodape_mm=0.0,
                afastamento_lateral=afast,
                material=material,
                material_frentes=(mat_ctx.material_frentes if mat_ctx else material),
                offset=(x_gav, y_vao, z_base),
                mat_ctx=mat_ctx,
            ))

        def _add_cabideiro(z_base: float, alt_m: float) -> None:
            if alt_m > 0.15:
                z_cab = z_base + alt_m - 0.060
                groups.append(_chapa(
                    f"{prefixo} - {rotulo_cabideiro}",
                    (x_vao, y_vao + prof_vao_m * 0.5 - 0.012, z_cab),
                    (larg_vao_m, 0.025, 0.025),
                    "Alumínio",
                    color=(0.75, 0.77, 0.80),
                ))

        def _add_prateleiras(z_base: float, alt_m: float, qtd: int) -> None:
            if qtd > 0 and alt_m > 0.15:
                passo = alt_m / (qtd + 1)
                for p_idx in range(qtd):
                    zp = z_base + (p_idx + 1) * passo - E / 2.0
                    groups.append(_chapa(
                        f"{prefixo} - Prateleira {p_idx + 1}",
                        (x_vao, y_vao, zp),
                        (larg_vao_m, prof_vao_m, E),
                        material,
                        fita_c1=True,
                        color=cor,
                    ))

        if zonas:
            z_cursor = z_vao
            z_topo = z_vao + alt_vao_m
            for idx_z, z_cfg in enumerate(zonas):
                restante = max(0.0, z_topo - z_cursor)
                if restante <= 0.05:
                    break
                tipo_z = str(z_cfg.get("tipo", "vao_livre")).strip().lower()
                alt_cfg = z_cfg.get("altura_mm")
                alt_z = min(restante, max(0.05, float(alt_cfg) / 1000.0)) if alt_cfg else restante
                if idx_z == len(zonas) - 1 and alt_cfg is None:
                    alt_z = restante

                if tipo_z == "gaveteiro":
                    _add_gaveteiro(
                        z_cursor,
                        alt_z,
                        int(z_cfg.get("num_gavetas", 4) or 4),
                        str(z_cfg.get("alinhamento", "total") or "total"),
                        float(z_cfg.get("largura_mm", largura_gaveteiro_mm) or 600.0),
                        str(z_cfg.get("afastamento_lateral", afastamento_gaveteiro) or "ambos"),
                    )
                elif tipo_z == "cabideiro":
                    _add_cabideiro(z_cursor, alt_z)
                elif tipo_z == "prateleiras":
                    _add_prateleiras(z_cursor, alt_z, int(z_cfg.get("num_prateleiras", 1) or 1))

                if bool(z_cfg.get("led")):
                    groups.append(_chapa(
                        f"{prefixo} - Zona {idx_z + 1} - LED",
                        (x_vao, y_vao, z_cursor + alt_z - 0.012),
                        (larg_vao_m, 0.020, 0.010),
                        "LED", color=(1.0, 0.95, 0.80),
                    ))
                if bool(z_cfg.get("mirror")):
                    groups.append(_chapa(
                        f"{prefixo} - Zona {idx_z + 1} - Espelho",
                        (x_vao, y_vao + prof_vao_m - 0.006, z_cursor + 0.020),
                        (larg_vao_m, 0.004, max(0.05, alt_z - 0.040)),
                        "Espelho", color=(0.85, 0.90, 0.95),
                    ))
                z_cursor += alt_z
            return groups

        z_sup_base = z_vao
        alt_sup = alt_vao_m
        if num_gavetas > 0 and alt_vao_m > 0.20:
            alt_gav_m = min(alt_vao_m - 0.05, max(0.20, alt_gaveteiro_mm / 1000.0))
            _add_gaveteiro(z_vao, alt_gav_m, num_gavetas, alinhamento_gaveteiro, largura_gaveteiro_mm, afastamento_gaveteiro)
            z_sup_base = z_vao + alt_gav_m
            alt_sup = max(0.05, alt_vao_m - alt_gav_m)

        if cabideiro:
            _add_cabideiro(z_sup_base, alt_sup)
        if num_prateleiras > 0:
            _add_prateleiras(z_sup_base, alt_sup, num_prateleiras)

        return groups



