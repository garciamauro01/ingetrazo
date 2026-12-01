# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Criação do painel lateral e do gerenciador de seleção de paredes."""
from __future__ import annotations

from PySide6.QtCore import Qt

from ...ui.sidebar_panel import TrazoMobSidebarPanel
from .. import platform as host
from .context import BootstrapContext


def setup_sidebar(ctx: BootstrapContext) -> None:
    """Registra o dock lateral do TrazoMob e instala o overlay de paredes."""
    from PySide6.QtWidgets import QDockWidget

    main_window = ctx.main_window
    sidebar_panel = TrazoMobSidebarPanel(ctx.app)
    sidebar_dock = None
    if hasattr(ctx.app, "add_panel"):
        sidebar_dock = ctx.app.add_panel("TrazoMob", sidebar_panel)
    elif main_window is not None and hasattr(main_window, "_register_extension_dock"):
        sidebar_dock = QDockWidget("TrazoMob", main_window)
        sidebar_dock.setObjectName("extension_trazomob")
        sidebar_dock.setWidget(sidebar_panel)
        host.register_extension_dock(main_window, sidebar_dock)
    elif main_window is not None and hasattr(main_window, "addDockWidget"):
        sidebar_dock = QDockWidget("TrazoMob", main_window)
        sidebar_dock.setObjectName("extension_trazomob")
        sidebar_dock.setWidget(sidebar_panel)
        main_window.addDockWidget(Qt.RightDockWidgetArea, sidebar_dock)

    if sidebar_dock is not None:
        sidebar_panel.set_dock(sidebar_dock)

    ctx.sidebar_panel = sidebar_panel
    ctx.sidebar_dock = sidebar_dock

    from ...wall.selection import WallSelectionManager

    ctx.wall_mgr = WallSelectionManager.get_instance(
        ctx.active_viewport(), sidebar_panel)
    ctx.wall_mgr.install_overlay()
