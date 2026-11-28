# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Orquestração da instalação do TrazoMob no host."""
from __future__ import annotations

import logging

from PySide6.QtCore import QTimer

from ...context_menu import build_context_menu
from ..library_links import set_host_window
from .context import BootstrapContext
from .host_features import setup_host_features
from .sidebar import setup_sidebar
from .toolbar import setup_toolbar
from .viewport import setup_document_sync

logger = logging.getLogger("trazomob")


def install(app, TrazoMobTool, CabinetInteractTool) -> None:
    """Inicializa o plugin registrando sidebar, toolbar, menus e integrações do host."""
    main_window = getattr(app, "window", None)
    viewport = getattr(app, "viewport", None)
    set_host_window(main_window)

    ctx = BootstrapContext(
        app=app,
        main_window=main_window,
        viewport=viewport,
        TrazoMobTool=TrazoMobTool,
        CabinetInteractTool=CabinetInteractTool,
    )

    if viewport is not None:
        # Preload hardware prototypes in the background for instant double-click
        def _warmup_hardware():
            try:
                from ...builders.hardware_geometry import _load_hinge_prototypes

                _load_hinge_prototypes()
            except Exception:
                logger.debug("Falha ao pré-carregar protótipos de ferragens", exc_info=True)

        QTimer.singleShot(100, _warmup_hardware)

    setup_sidebar(ctx)
    setup_document_sync(ctx)
    setup_host_features(ctx)
    setup_toolbar(ctx)

    app.add_context_menu(
        lambda menu, selection: build_context_menu(
            menu, selection, app, ctx.sidebar_panel, TrazoMobTool
        )
    )
