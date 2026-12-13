# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Parametric woodworking module catalog for TrazoMob."""
from __future__ import annotations

import re
import unicodedata

from ..assets.catalog import get_esquadrias_catalogo
from .wardrobe_templates import (
    WARDROBE_COMPOSITION_CATEGORY,
    composition_templates,
    is_wardrobe_module,
    wardrobe_run_templates,
)

MODULE_CATALOG = {
    "Cozinha — Inferiores": [
        {
            "id": "balcao",
            "nome": "Balcão com Portas",
            "desc": "Balcão inferior padrão de chão. Laterais, base, travessas superiores, prateleira e portas.",
            "largura": 800, "altura": 720, "profundidade": 550, "rodape": 100,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "travessa_traseira_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "balcao_duplo",
            "nome": "Balcão Ilha com Portas dos 2 Lados",
            "desc": "Balcão de ilha bilateral com portas na frente e no fundo (1 a 4 portas por lado), divisória central e prateleiras dos dois lados.",
            "largura": 1200, "altura": 720, "profundidade": 900, "rodape": 100,
            "has_portas": True, "num_portas": 2, "num_portas_verso": 2,
            "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": False, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "gaveteiro",
            "nome": "Balcão Gaveteiro",
            "desc": "Módulo gaveteiro completo. Caixas de gaveta internas com desconto real de 26mm para corrediças.",
            "largura": 450, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 4,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "balcao_misto",
            "nome": "Balcão Misto (Gaveteiro + Portas)",
            "desc": "Balcão inferior misto com gaveteiro de 4 gavetas à esquerda e vão com 2 portas e prateleira à direita.",
            "largura": 1200, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": True, "num_gavetas": 4,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "largura_gaveteiro": 450,
            "lado_gaveteiro": "esquerda",
            "travessa_frontal_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "balcao_canto",
            "nome": "Balcão de Canto Reto (L Cego)",
            "desc": "Balcão de canto com montante cego frontal para junção perpendicular e 1 porta de acesso ao fundo.",
            "largura": 1000, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 1, "fixed_portas": True, "has_gavetas": False, "num_gavetas": 0,
            "lado_cego": "esquerda",
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "travessa_traseira_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "balcao_canto_l",
            "nome": "Balcão Canto L (2 Portas 90°)",
            "desc": "Balcão de canto em L autêntico com duas faces frontais abertas, batente/coluna de quina 90°, duas portas articuladas e vão contínuo.",
            "largura": 1000, "altura": 720, "profundidade": 1000, "rodape": 0,
            "has_portas": True, "num_portas": 2, "fixed_portas": True, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "travessa_traseira_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "larg_asa_esq": 550, "larg_asa_dir": 550,
            "tem_batente_canto": False,
            "default_z": 0.0,
        },
        {
            "id": "balcao_canto_chanfrado",
            "nome": "Balcão Canto Chanfrado (Oblíquo)",
            "desc": "Balcão de canto pentagonal com frente chanfrada a 45°, base recortada, laterais retas de alinhamento com os módulos vizinhos e opção de 1 ou 2 portas.",
            "largura": 1000, "altura": 720, "profundidade": 1000, "rodape": 0,
            "has_portas": True, "num_portas": 1, "fixed_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "travessa_frontal_em_pe": False,
            "travessa_traseira_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "prof_lateral_esq": 550, "prof_lateral_dir": 550,
            "larg_asa_esq": 550, "larg_asa_dir": 550,
            "lado_abertura_porta": "esquerda",
            "default_z": 0.0,
        },
        {
            "id": "balcao_canto_gaveteiro_l",
            "nome": "Balcão Canto Gaveteiro em L (Space Corner)",
            "desc": "Gaveteiro especial de canto em L de 90° com frentes bi-partidas articuladas e gavetas angulares.",
            "largura": 1050, "altura": 720, "profundidade": 1050, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 4,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "prof_lateral_esq": 600, "prof_lateral_dir": 600,
            "default_z": 0.0,
        },
        {
            "id": "terminal_chanfrado",
            "nome": "Terminal Chanfrado Aberto (Esq/Dir)",
            "desc": "Módulo terminal de final de modulação chanfrado a 45° com prateleiras abertas e opção de lado Esquerdo ou Direito.",
            "largura": 300, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 2, "has_fundo": True, "has_rodape": True,
            "lado": "direita", "prof_frente_mm": 200,
            "default_z": 0.0,
        },
        {
            "id": "porta_panos",
            "nome": "Balcão Porta-Panos / Toalheiro",
            "desc": "Balcão estreito aberto com prateleiras horizontais para panos de prato, toalhas e garrafas.",
            "largura": 200, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 4, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "adega_colmeia",
            "nome": "Balcão Adega Colmeia em X (Losangos)",
            "desc": "Balcão de adega vertical com divisórias cruzadas a 45° em formato colmeia para garrafas de vinho.",
            "largura": 200, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "num_garrafas": 5,
            "default_z": 0.0,
        },
        {
            "id": "balcao_peninsula",
            "nome": "Balcão Península com Mesa e Pé Tubular",
            "desc": "Balcão inferior de 2 portas integrado com bancada de refeições arredondada (em cima do balcão ou frontal rebaixada) e pé tubular metálico.",
            "largura": 1200, "altura": 850, "profundidade": 600, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "posicao_peninsula": "em_cima", "rebaixo_peninsula_mm": 150,
            "tipo_apoio_portas": "travessa",
            "largura_mesa_mm": 800, "comprimento_mesa_mm": 1200, "esp_tampo_mm": 30,
            "default_z": 0.0,
        },
        {
            "id": "balcao_dente_traseiro",
            "nome": "Balcão com Dente Traseiro (Shaft/Pilar)",
            "desc": "Balcão inferior especial com recuo posterior (canto direito, esquerdo ou central) para desvio de colunas, pilares e shafts de hidráulica predial.",
            "largura": 800, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": True,
            "posicao_dente": "canto_direito",
            "largura_dente_mm": 250,
            "profundidade_dente_mm": 150,
            "travessa_frontal_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "porta_tempero",
            "nome": "Balcão Porta-Tempero / Toalheiro",
            "desc": "Módulo estreito para temperos e garrafas com frente única deslizante e opção 100% MDF ou Kit Aramado.",
            "largura": 200, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 1,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "tipo_estrutura_tempero": "mdf",
            "cor_aramado": "cromado",
            "travessa_frontal_em_pe": False,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "default_z": 0.0,
        },
        {
            "id": "balcao_forno",
            "nome": "Balcão Forno Embutido",
            "desc": "Caixa padrão de balcão com frente cega para embutimento do forno e opção de gaveta inferior com altura configurável.",
            "largura": 700, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 1,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": True,
            "travessa_frontal_em_pe": True,
            "larg_travessa_frontal_mm": 70, "larg_travessa_traseira_mm": 70,
            "recuo_porta_topo_mm": 50,
            "tem_gaveta": True,
            "alt_gaveta_mm": 150,
            "default_z": 0.0,
        },
    ],
    "Cozinha — Aéreos": [
        {
            "id": "aereo",
            "nome": "Aéreo com Portas",
            "desc": "Armário aéreo padrão para fixação superior na parede com portas de abrir e prateleira interna.",
            "largura": 800, "altura": 600, "profundidade": 350, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": False,
            "default_z": 1.4,
        },
        {
            "id": "aereo_basculante",
            "nome": "Aéreo Basculante (1 Porta)",
            "desc": "Aéreo horizontal com porta basculante única com abertura vertical por pistão a gás.",
            "largura": 800, "altura": 400, "profundidade": 350, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": False,
            "default_z": 1.5,
        },
        {
            "id": "aereo_basculante_duplo",
            "nome": "Aéreo Basculante Duplo (2 Portas)",
            "desc": "Aéreo alto com 2 portas basculantes horizontais sobrepostas e divisória central.",
            "largura": 800, "altura": 720, "profundidade": 350, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": False,
            "default_z": 1.4,
        },
        {
            "id": "aereo_correr",
            "nome": "Aéreo Portas de Correr",
            "desc": "Armário aéreo suspenso para portas de correr de 2 a 4 vãos com divisórias estruturais internas e trilhos duplos.",
            "largura": 1500, "altura": 600, "profundidade": 350, "rodape": 0,
            "has_portas": True, "num_portas": 3, "num_vaos": 3, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 0, "has_fundo": True, "has_rodape": False,
            "default_z": 1.4,
        },
        {
            "id": "aereo_microondas",
            "nome": "Aéreo Nicho Micro-ondas",
            "desc": "Módulo aéreo com nicho aberto para micro-ondas e compartimento superior fechado com porta.",
            "largura": 600, "altura": 720, "profundidade": 400, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": True, "has_rodape": False,
            "default_z": 1.4,
        },
    ],
    "Cozinha — Torres": [
        {
            "id": "torre_quente",
            "nome": "Torre Quente (Forno + Micro + Despensa)",
            "desc": "Torre completa de eletros embutidos. 2 gavetões inferiores, nicho para forno de embutir, nicho para micro-ondas e despenseiro superior.",
            "largura": 650, "altura": 2200, "profundidade": 580, "rodape": 100,
            "has_portas": True, "num_portas": 2, "has_gavetas": True, "num_gavetas": 2,
            "has_prateleiras": True, "num_prateleiras": 3, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "caixa_geladeira",
            "nome": "Torre para Geladeira",
            "desc": "Módulo torre com vão livre inferior para geladeira (sem base) e armário maleiro superior com portas e fundo.",
            "largura": 850, "altura": 2200, "profundidade": 600, "rodape": 0,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": False,
            "alt_nicho_geladeira_mm": 1800,
            "tipo_porta_superior": "duas_portas",
            "default_z": 0.0,
        },
    ],
    "Armários": [
                {
            "id": "roupeiro_correr",
            "nome": "Roupeiro Correr (2 ou 3 V?os)",
            "desc": "Arm?rio roupeiro base para portas de correr. Estrutura com maleiro superior cont?nuo, divis?rias verticais estruturais, 2 ou 3 v?os com cabideiros e prateleiras, e trilhos duplos de alum?nio.",
            "largura": 1800, "altura": 2200, "profundidade": 600, "rodape": 100,
            "has_portas": True, "num_portas": 2, "num_vaos": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 5, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "roupeiro_correr_3p",
            "nome": "Roupeiro Correr (3 V?os)",
            "desc": "Arm?rio roupeiro de 3 v?os com maleiro cont?nuo, cabideiro longo, torre central de prateleiras, cabideiro duplo ? direita e 3 portas de correr sobrepostas.",
            "largura": 2400, "altura": 2200, "profundidade": 600, "rodape": 100,
            "has_portas": True, "num_portas": 3, "num_vaos": 3, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 7, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "roupeiro",
            "nome": "Armário Cabideiro",
            "desc": "Módulo roupeiro com maleiro superior, varão cabideiro e sapateira inferior. Portas e medidas totalmente configuráveis.",
            "largura": 900, "altura": 2200, "profundidade": 580, "rodape": 100,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 2, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_prateleiras",
            "nome": "Armário com Prateleiras",
            "desc": "Módulo vertical multiuso / sapateira / despenseiro com prateleiras internas. Número de portas (1, 2, 3...) e prateleiras totalmente configuráveis.",
            "largura": 800, "altura": 2200, "profundidade": 550, "rodape": 100,
            "has_portas": True, "num_portas": 2, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 4, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_1p_prat",
            "nome": "Armário 1 Porta com Prateleiras",
            "desc": "Módulo estreito multiuso / despensa com 1 porta e 4 prateleiras internas.",
            "largura": 450, "altura": 2200, "profundidade": 550, "rodape": 100,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 4, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_1p_cabide",
            "nome": "Armário 1 Porta Cabideiro",
            "desc": "Módulo roupeiro estreito com 1 porta, maleiro superior e varão cabideiro.",
            "largura": 500, "altura": 2200, "profundidade": 580, "rodape": 100,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 2, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_2p_divisao",
            "nome": "Armário 2P com Divisória",
            "desc": "Armário com divisória vertical central, vão esquerdo com prateleiras e vão direito com cabideiro.",
            "largura": 1000, "altura": 2200, "profundidade": 580, "rodape": 100,
            "has_portas": True, "num_portas": 2, "fixed_portas": True, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 4, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_3p_divisao",
            "nome": "Armário 3 Portas Misto",
            "desc": "Roupeiro de 3 portas com 2 divisórias verticais, maleiro amplo, gavetas internas e cabideiro.",
            "largura": 1500, "altura": 2200, "profundidade": 580, "rodape": 100,
            "has_portas": True, "num_portas": 3, "fixed_portas": True, "has_gavetas": True, "num_gavetas": 2,
            "has_prateleiras": True, "num_prateleiras": 4, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "armario_maleiro_tamponado",
            "nome": "Armário Maleiro com Tamponamento e Rodapé",
            "desc": "Armário com base de rodapé fechado estruturado, caixarias superiores com divisórias de maleiro (2 a 4 caixas isoladas ou única), partes internas subdivididas em vãos de até 650 mm, tamponamento lateral e recuo de 70 mm para portas de correr.",
            "largura": 2000, "altura": 2400, "profundidade": 650, "rodape": 100,
            "num_caixas": 2, "modo_caixaria": "isoladas",
            "num_gavetas_por_caixa": 0, "cabideiro": False, "passo_vao_mm": 650,
            "interiores": [],
            "esp_tamponamento_mm": 18, "recuo_portas_correr_mm": 70, "alt_maleiro_mm": 400,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 2, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
    ],
    "Banheiro": [
        {
            "id": "gabinete_banheiro",
            "nome": "Gabinete Suspenso de Banheiro",
            "desc": "Gabinete moderno suspenso sem rodapé com 2 gavetões e recorte para cuba/sifão.",
            "largura": 800, "altura": 550, "profundidade": 450, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 2,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": False,
            "default_z": 0.25,
        },
    ],
    "Nichos & Estantes": [
        {
            "id": "nicho",
            "nome": "Nicho Aberto Decorativo",
            "desc": "Nicho ou estante aberta sem portas com moldura perimetral e divisórias internas configuráveis.",
            "largura": 600, "altura": 400, "profundidade": 300, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 1, "has_fundo": False, "has_rodape": False,
            "default_z": 1.4,
        },
    ],
    "Marmoraria & Pias": [
        {
            "id": "bancada_reta",
            "nome": "Bancada Reta de Pedra",
            "desc": "Tampo de pedra maciça com saia/testeira frontal e rodabanca traseiro para balcões e bancadas retas.",
            "largura": 1200, "altura": 40, "profundidade": 600, "rodape": 0,
            "esp_pedra": 20, "altura_saia": 40, "altura_frontao": 100,
            "has_cuba": False, "tipo_cuba": "sem_cuba",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.82,
        },
        {
            "id": "bancada_pia",
            "nome": "Bancada de Pia com Cuba",
            "desc": "Bancada completa de pia com cuba de inox embutida, válvula/ralo, torneira, frontão e área molhada.",
            "largura": 1200, "altura": 40, "profundidade": 600, "rodape": 0,
            "esp_pedra": 20, "altura_saia": 40, "altura_frontao": 100,
            "has_cuba": True, "tipo_cuba": "inox_simples",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.82,
        },
        {
            "id": "bancada_canto_l",
            "nome": "Bancada de Canto em L",
            "desc": "Bancada de pedra em L para cozinhas de canto, com frontões nas paredes e saia frontal contínua.",
            "largura": 1200, "altura": 40, "profundidade": 1200, "rodape": 0,
            "larg_asa": 600,
            "esp_pedra": 20, "altura_saia": 40, "altura_frontao": 100,
            "has_cuba": False, "tipo_cuba": "sem_cuba",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.82,
        },
        {
            "id": "bancada_ilha",
            "nome": "Ilha / Bancada Gourmet",
            "desc": "Bancada gourmet ampla com saias nos 4 lados e balanço para banquetas.",
            "largura": 1600, "altura": 60, "profundidade": 900, "rodape": 0,
            "esp_pedra": 20, "altura_saia": 60, "altura_frontao": 0,
            "has_cuba": False, "tipo_cuba": "sem_cuba",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.82,
        },
        {
            "id": "bancada_tampao_engrossado",
            "nome": "Tampão Engrossado de Pedra",
            "desc": "Tampão / painel engrossado de marmoraria em bloco único com largura, altura, espessura e tipo de pedra configuráveis.",
            "largura": 600, "altura": 860, "profundidade": 40, "rodape": 0,
            "esp_pedra": 20,
            "snap_parede": "nenhum",
            "has_cuba": False, "tipo_cuba": "sem_cuba",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
    ],
    "Portas & Janelas": get_esquadrias_catalogo(),
    "Peças Avulsas / Componentes": [
        {
            "id": "peca_tamponamento",
            "nome": "Tamponamento Vertical",
            "desc": "Painel vertical de fechamento/acabamento externo (plano YZ, espessura em X) com configuração de bordas e materiais.",
            "largura": 18, "altura": 720, "profundidade": 570, "rodape": 0,
            "fita_caixa_modo": "4L",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_lateral_esquerda",
            "nome": "Lateral Esquerda",
            "desc": "Chapa vertical lateral esquerda canônica para caixaria (plano YZ, espessura em X).",
            "largura": 15, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_lateral_direita",
            "nome": "Lateral Direita",
            "desc": "Chapa vertical lateral direita canônica para caixaria (plano YZ, espessura em X).",
            "largura": 15, "altura": 720, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_base",
            "nome": "Base Inferior",
            "desc": "Chapa horizontal canônica para base inferior de móvel (plano XY, espessura em Z).",
            "largura": 800, "altura": 15, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_tampo_superior",
            "nome": "Tampo Superior",
            "desc": "Chapa horizontal canônica para tampo superior fechado (plano XY, espessura em Z).",
            "largura": 800, "altura": 15, "profundidade": 550, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.705,
        },
        {
            "id": "peca_tampo_engrossado",
            "nome": "Tampo Engrossado",
            "desc": "Tampo de marcenaria com réguas inferiores de engrosso (camadas empilhadas) e fechamento inferior opcional.",
            "largura": 1200, "altura": 36, "profundidade": 600, "rodape": 0,
            "esp_chapa": 18, "qtd_engrosso": 1, "larg_engrosso": 70, "tipo_engrosso": "3_lados",
            "fechar_embaixo": False, "snap_parede": "auto",
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.82,
        },
        {
            "id": "peca_divisoria_vertical",
            "nome": "Divisória Vertical",
            "desc": "Divisória vertical intermediária interna para caixaria (plano YZ, espessura em X).",
            "largura": 15, "altura": 690, "profundidade": 530, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "cavilha_topo_superior": True, "cavilha_topo_inferior": True,
            "default_z": 0.015,
        },
        {
            "id": "peca_divisoria_horizontal",
            "nome": "Divisória Horizontal",
            "desc": "Divisória horizontal intermediária fixa de separação entre nichos e vãos (plano XY, espessura em Z).",
            "largura": 770, "altura": 15, "profundidade": 530, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.35,
        },
        {
            "id": "peca_prateleira",
            "nome": "Prateleira Interna",
            "desc": "Prateleira horizontal com recuo frontal e folgas de montagem (plano XY, espessura em Z).",
            "largura": 770, "altura": 15, "profundidade": 505, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.35,
        },
        {
            "id": "peca_prateleiras_avulsas",
            "nome": "Prateleiras Avulsas (Conjunto)",
            "desc": "Conjunto de prateleiras avulsas distribuídas uniformemente na altura total escolhida (padrão 2 intermediárias, com opção de primeira e última prateleira).",
            "largura": 800, "altura": 600, "profundidade": 300, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": True, "num_prateleiras": 2, "has_primeira": False, "has_ultima": False,
            "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_porta_esquerda",
            "nome": "Porta de Abrir Esquerda",
            "desc": "Porta de abrir com dobradiças na esquerda e puxador na direita (plano XZ, espessura em Y).",
            "largura": 395, "altura": 715, "profundidade": 15, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.003,
        },
        {
            "id": "peca_porta_direita",
            "nome": "Porta de Abrir Direita",
            "desc": "Porta de abrir com dobradiças na direita e puxador na esquerda (plano XZ, espessura em Y).",
            "largura": 395, "altura": 715, "profundidade": 15, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.003,
        },
        {
            "id": "peca_porta_basculante",
            "nome": "Porta Basculante",
            "desc": "Porta basculante articulada no topo com abertura para cima (plano XZ, espessura em Y).",
            "largura": 795, "altura": 355, "profundidade": 15, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.003,
        },
        {
            "id": "peca_gaveta_avulsa",
            "nome": "Gaveta Canônica Avulsa",
            "desc": "Gaveta completa avulsa de marcenaria (laterais passantes, contrafrente embutida, fundo e frente externa opcional).",
            "largura": 450, "altura": 150, "profundidade": 450, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 1,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "tem_frente": True, "tipo_fundo_gaveta": "rasgo", "esp_fundo_gaveta_mm": 6.0,
            "default_z": 0.0,
        },
        {
            "id": "peca_gaveteiro_avulso",
            "nome": "Gaveteiro Guarda-Roupa Avulso",
            "desc": ("Gaveteiro de guarda-roupa com laterais, fundo e tampo sobreposto avulso, "
                     "afastamento por engrosso ou travessa perpendicular, gavetas canônicas de alturas iguais. "
                     "O tampo não sobressai nas laterais."),
            "largura": 500, "altura": 900, "profundidade": 550, "rodape": 80, "espessura": 15,
            "opcao": "B", "larg_travessa_mm": 60,
            "material": "MDF Branco TX 15mm", "material_gaveta": "MDF Branco TX 15mm",
            "material_fundo_gaveta": "MDF Fundo 6mm",
            "puxador_tipo": "sem_puxador",
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 4,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "hardware_3d_visible": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_frente_gaveta",
            "nome": "Frente de Gaveta",
            "desc": "Frente de gaveta externa aparente com fita 4L (plano XZ, espessura em Y).",
            "largura": 795, "altura": 160, "profundidade": 15, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 1,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.003,
        },
        {
            "id": "peca_travessa_deitada",
            "nome": "Travessa Deitada (Horizontal)",
            "desc": "Régua/travessa de travamento deitada (largura em Y, espessura em Z).",
            "largura": 770, "altura": 15, "profundidade": 70, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.705,
        },
        {
            "id": "peca_travessa_em_pe",
            "nome": "Travessa em Pé (Vertical)",
            "desc": "Régua/travessa de travamento em pé frontal ou traseira (altura em Z, espessura em Y).",
            "largura": 770, "altura": 70, "profundidade": 15, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.65,
        },
        {
            "id": "peca_pilar_quina",
            "nome": "Pilar / Batente de Quina",
            "desc": "Régua vertical para junções de canto L ou travamento de coluna.",
            "largura": 50, "altura": 720, "profundidade": 15, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_fundo",
            "nome": "Fundo Avulso",
            "desc": "Chapa de fundo vertical traseira (plano XZ, espessura ao longo de Y).",
            "largura": 800, "altura": 720, "profundidade": 6, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "peca_portas_correr",
            "nome": "Conjunto Portas de Correr (2 a 4 Portas)",
            "desc": "Conjunto avulso de portas de correr (2 a 4 folhas) com trilhos duplos de alumínio superior e inferior e cálculo automático de transpasse.",
            "largura": 1800, "altura": 2200, "profundidade": 65, "rodape": 0,
            "has_portas": True, "num_portas": 2, "transpasse_mm": 30,
            "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
                {
            "id": "rodape_fechado",
            "nome": "Rodapé Fechado (Base)",
            "desc": "Base de rodapé fechado independente com frente recuada, laterais e travessa de reforço.",
            "largura": 800, "altura": 100, "profundidade": 550, "rodape": 0,
            "has_portas": False, "num_portas": 0,
            "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "recuo_frontal_mm": 30, "larg_travessa_topo_mm": 70,
            "default_z": 0.0,
        },
        {
            "id": "peca_tamponamento_linha",
            "nome": "Tamponamento Contínuo de Linha (Envoltório)",
            "desc": "Envoltório contínuo (topo e/ou laterais engrossadas) para envolver um ou vários módulos adjacentes.",
            "largura": 1600, "altura": 720, "profundidade": 570, "rodape": 0,
            "has_portas": False, "num_portas": 0,
            "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "espessura_tampo_mm": 18, "espessura_lateral_mm": 18,
            "tipo_envoltorio": "u_completo", "sobra_frontal_mm": 20,
            "default_z": 0.0,
        },
    ],
    "Dormitório — Mesa de Cabeceira": [
        {
            "id": "mesa_cabeceira",
            "nome": "Mesa de Cabeceira 3 Gavetas",
            "desc": "Mesa de cabeceira com laterais até o chão, rodapé, travessas superiores, fundo e 3 gavetas com corrediças telescópicas.",
            "largura": 500, "altura": 600, "profundidade": 450, "rodape": 70,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 3,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
        {
            "id": "mesa_cabeceira_nicho",
            "nome": "Mesa de Cabeceira com Nicho",
            "desc": "Mesa de cabeceira com nicho superior aberto, laterais até o chão, rodapé, tampo, fundo e gavetas com corrediças telescópicas.",
            "largura": 500, "altura": 650, "profundidade": 450, "rodape": 70,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 2,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": True,
            "default_z": 0.0,
        },
    ],
    "Dormitório — Camas": [
        {
            "id": "cama_gaveteiros",
            "nome": "Cama Box Plataforma com Gaveteiros",
            "desc": "Cama plataforma com caixaria reforçada, divisória central longitudinal e gavetões laterais embutidos.",
            "largura": 1400, "altura": 400, "profundidade": 1950, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 4,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "cama_bau",
            "nome": "Cama Box com Baú Articulado",
            "desc": "Cama box com baú fechado para armazenamento de malas e roupas de cama com estrado basculante superior.",
            "largura": 1400, "altura": 420, "profundidade": 1950, "rodape": 0,
            "has_portas": True, "num_portas": 1, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": True, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "cama_cabeceira",
            "nome": "Cama com Cabeceira Estendida e Mesinhas",
            "desc": "Cama plataforma integrada com grande painel de cabeceira de parede e 2 mesinhas suspensas laterais.",
            "largura": 2400, "altura": 1100, "profundidade": 2050, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "cama_box_cabeceira_bau",
            "nome": "Cama Box Cabeceira Baú",
            "desc": "Cama com cabeceira caixa/baú dupla, laterais elevadas, peseira, sarrafo central e estrado ripado.",
            "largura": 1400, "altura": 1100, "profundidade": 1950, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "cama_cabeceira_painel",
            "nome": "Cama Estrado Cabeceira Painel",
            "desc": "Cama com cabeceira painel simples, laterais elevadas, peseira, sarrafo central e estrado ripado.",
            "largura": 1400, "altura": 1100, "profundidade": 1950, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "bicama",
            "nome": "Bicama Solteiro com Auxiliar Deslizante",
            "desc": "Cama solteiro com cabeceira, peseira, painel traseiro e cama auxiliar inferior com rodízios embutidos.",
            "largura": 950, "altura": 500, "profundidade": 1950, "rodape": 0,
            "has_portas": False, "num_portas": 0, "has_gavetas": True, "num_gavetas": 1,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "beliche",
            "nome": "Beliche Planejado com Escada",
            "desc": "Beliche estruturado em MDF com leito inferior, leito superior com guarda-corpo de proteção e escada frontal.",
            "largura": 950, "altura": 1600, "profundidade": 2000, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
        {
            "id": "cama_colmeia",
            "nome": "Cama Colmeia Estrutural com Rodapé Recuado",
            "desc": "Cama plataforma estruturada com grade interna tipo colmeia em MDF, rodapé recuado e estrado superior bipartido.",
            "largura": 1400, "altura": 400, "profundidade": 1950, "rodape": 0,
            "has_portas": True, "num_portas": 2, "ocultar_portas": False, "has_gavetas": False, "num_gavetas": 0,
            "has_prateleiras": False, "num_prateleiras": 0, "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
    ],
    "Racks": [
        {
            "id": "rack_nicho_gaveta",
            "nome": "Rack Nicho com Gaveta",
            "desc": "Módulo de rack estruturado tipo nicho com tampo e base passando por cima/baixo das laterais e gaveta com lado e largura configuráveis.",
            "largura": 1600, "altura": 500, "profundidade": 450, "rodape": 0,
            "has_portas": False, "num_portas": 0,
            "has_gavetas": True, "num_gavetas": 1,
            "largura_gaveteiro": 600,
            "lado_gaveteiro": "esquerda",
            "has_prateleiras": False, "num_prateleiras": 0,
            "has_fundo": False, "has_rodape": False,
            "default_z": 0.0,
        },
    ],
    WARDROBE_COMPOSITION_CATEGORY: composition_templates() + wardrobe_run_templates(),
}


#: Virtual category where user-saved modules appear.
USER_MODULE_CATEGORY = "⭐ Meus Módulos"

#: Virtual category filtering only the user's saved wardrobes ("Meus Armários").
USER_WARDROBE_CATEGORY = "⭐ Meus Armários"


def modulos_usuario() -> list[dict]:
    """User-saved modules (loaded from persistent preferences)."""
    from .preferences import TrazoMobPreferencesManager

    return TrazoMobPreferencesManager.get_instance().get_user_modules()


def modulos_usuario_armarios() -> list[dict]:
    """User-saved modules that are wardrobes (for the "Meus Armários" view)."""
    return [dict(item) for item in modulos_usuario() if is_wardrobe_module(item)]


def iter_modulos_todos():
    """Iterate over the static catalog and user modules, tagging their origin.

    Each item receives ``usuario`` (bool) and ``categoria`` (the catalog
    category, or ``USER_MODULE_CATEGORY`` for personal modules). The gallery
    and ribbon use these fields to display the "My Modules" section.
    """
    for categoria, itens in MODULE_CATALOG.items():
        for item in itens:
            yield dict(item, usuario=False, categoria=categoria)
    for item in modulos_usuario():
        yield dict(item, usuario=True, categoria=USER_MODULE_CATEGORY)


def buscar_modulo(module_id: str, incluir_usuario: bool = True) -> dict | None:
    """Look up a module by ``id`` in the static catalog and (optionally) user modules."""
    for categoria, itens in MODULE_CATALOG.items():
        for item in itens:
            if item.get("id") == module_id:
                return dict(item, usuario=False, categoria=categoria)
    if incluir_usuario:
        for item in modulos_usuario():
            if item.get("id") == module_id:
                return dict(item, usuario=True, categoria=USER_MODULE_CATEGORY)
    return None


def _novo_id_usuario(nome: str, existentes: set[str]) -> str:
    """Generate a unique, readable ``id`` (slug) for a user module."""
    texto = unicodedata.normalize("NFKD", nome or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_") or "modulo"
    candidato = f"user_{slug}"
    indice = 2
    while candidato in existentes:
        candidato = f"user_{slug}_{indice}"
        indice += 1
    return candidato


def build_user_module(
    base: dict,
    params: dict,
    nome: str,
    existentes: set[str] | None = None,
) -> dict:
    """Build a personal module from a catalog item and form parameters.

    ``base`` is the source catalog item (provides flags such as ``has_portas``),
    ``params`` are the parameters collected from the UI, and ``nome`` is the name
    chosen by the user. The resulting ``id`` is unique within ``existentes``.
    """
    novo = dict(base)
    nome_base = str(novo.get("nome") or novo.get("id") or "módulo")

    # Window/door openings saved as "My Modules" must continue pointing to the
    # source .igz model: the generated id (``user_porta_*``) lacks the prefix
    # required by CabinetBuilder and does not exist in _ESQUADRIA_FILES.
    id_origem = str(base.get("id") or "")
    if id_origem.startswith(("porta_", "janela_")):
        novo["base_id"] = id_origem
        novo["origem_id"] = id_origem
        novo["kind"] = "esquadria"

    for chave in ("largura", "altura", "profundidade", "rodape"):
        if chave in params:
            try:
                novo[chave] = round(float(params[chave]))
            except (TypeError, ValueError):
                pass
    for chave in ("num_prateleiras", "num_portas", "num_gavetas"):
        if chave in params:
            try:
                novo[chave] = int(params[chave])
            except (TypeError, ValueError):
                pass
    for chave in ("material", "material_frentes", "puxador_tipo", "puxador_cor",
                  "puxador_pos", "tipo_fundo", "espessura", "espessura_frentes"):
        if chave in params and params[chave] is not None:
            novo[chave] = params[chave]

    # Wardrobe-specific configuration must survive "Meus Armários" so a saved
    # composition keeps its bays, interiors and maleiro settings.
    for chave in (
        "num_caixas",
        "modo_caixaria",
        "passo_vao_mm",
        "alt_maleiro_mm",
        "esp_tamponamento_mm",
        "recuo_portas_correr_mm",
        "larg_regua_tamponamento_mm",
        "tipo_tamponamento_esq",
        "tipo_tamponamento_dir",
        "num_gavetas_por_caixa",
        "cabideiro",
    ):
        if chave in params and params[chave] is not None:
            novo[chave] = params[chave]
    for chave in ("interiores", "zonas"):
        valor = params.get(chave)
        if isinstance(valor, list):
            novo[chave] = [dict(cfg) for cfg in valor if isinstance(cfg, dict)]

    novo["nome"] = (nome or "").strip() or nome_base
    novo["desc"] = f"Módulo pessoal salvo por você (base: {nome_base})."
    novo["id"] = _novo_id_usuario(novo["nome"], existentes or set())
    novo["usuario"] = True
    novo["categoria"] = USER_MODULE_CATEGORY
    return novo
