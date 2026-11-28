# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Estado compartilhado pelas etapas de instalação do plugin no host."""
from __future__ import annotations

import weakref
from dataclasses import dataclass, field
from typing import Any

from ...domain.i18n import source_text
from ..platform import active_viewport

_LIGHT_DLGS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()
_RENDER_DLGS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


@dataclass
class BootstrapContext:
    """Referências e estado mutable passados entre as etapas de ``install``."""

    app: Any
    main_window: Any
    viewport: Any
    TrazoMobTool: Any = None
    CabinetInteractTool: Any = None
    sidebar_panel: Any = None
    sidebar_dock: Any = None
    wall_mgr: Any = None
    snap_enabled: bool = True
    wired_viewports: list = field(default_factory=list)

    def active_viewport(self):
        """Viewport ativo no host (a aba atual pode mudar durante a sessão)."""
        return active_viewport(
            window=self.main_window, viewport=self.viewport, app=self.app)


def name_action(act) -> None:
    """Dá um ``objectName`` estável às ações para preservar atalhos entre idiomas."""
    if act.isSeparator() or act.objectName() or not act.text():
        return
    src = source_text(act.text())
    key = "".join(c if c.isalnum() else "_" for c in src).strip("_")
    act.setObjectName("trazomob_" + (key or "action"))
