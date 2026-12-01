# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Fachada pública do bootstrap do TrazoMob.

A instalação no host foi dividida em ``integrations/bootstrap/`` (contexto,
painel lateral, viewports, integrações opcionais e toolbar). Este módulo
permanece como ponto de entrada estável para o carregador de plugins e para
quem importa ``install`` ou os registros de diálogos por janela.
"""
from __future__ import annotations

from .integrations.bootstrap import _LIGHT_DLGS, _RENDER_DLGS, install

__all__ = ["_LIGHT_DLGS", "_RENDER_DLGS", "install"]
