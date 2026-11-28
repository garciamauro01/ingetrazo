# SPDX-License-Identifier: GPL-3.0-or-later
"""Instalação do TrazoMob no host, dividida por responsabilidade."""
from __future__ import annotations

from .context import _LIGHT_DLGS, _RENDER_DLGS, BootstrapContext
from .install import install

__all__ = ["_LIGHT_DLGS", "_RENDER_DLGS", "BootstrapContext", "install"]
