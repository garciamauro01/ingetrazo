# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Ligação de viewports, migração e sincronização de documentos."""
from __future__ import annotations

import logging
import weakref

from PySide6.QtCore import QTimer

from .. import platform as host
from .context import BootstrapContext

logger = logging.getLogger("trazomob")


def wire_viewport(ctx: BootstrapContext, vp) -> None:
    """Anexa sidebar, filtro de arraste, overlay e migração a uma viewport."""
    if vp is None:
        return

    vp._trazomob_sidebar = ctx.sidebar_panel
    mod_ribbon = (getattr(ctx.main_window, "_trazomob_module_ribbon", None)
                  if ctx.main_window is not None else None)
    if mod_ribbon is not None:
        vp._trazomob_ribbon = mod_ribbon
    if vp not in ctx.wired_viewports:
        ctx.wired_viewports.append(vp)

    drag_f = getattr(vp, "_trazomob_drag_filter", None)
    if drag_f is None:
        from ...interaction.magnetic_drag import MagneticModuleDragFilter

        drag_f = MagneticModuleDragFilter(vp, parent=vp)
        vp.installEventFilter(drag_f)
        vp._trazomob_drag_filter = drag_f
    drag_f.snap_enabled = bool(ctx.snap_enabled)

    divider_f = getattr(vp, "_trazomob_divider_drag", None)
    if divider_f is None:
        from ...interaction.divider_drag import DividerDragController

        panel = ctx.sidebar_panel

        def _commit_divider_spec(spec, panel=panel) -> None:
            apply_spec = getattr(panel, "apply_run_spec", None)
            if callable(apply_spec):
                apply_spec(spec)

        divider_f = DividerDragController(vp, commit=_commit_divider_spec)
        vp._trazomob_divider_drag = divider_f

    from ...wall.selection import WallSelectionManager

    WallSelectionManager.get_instance(vp, ctx.sidebar_panel).install_overlay()

    # Auto-migração: apenas uma vez por documento, nunca no signal recorrente.
    scene = getattr(vp, "scene", None)
    if scene is not None and not getattr(scene, "_trazomob_migrated", False):
        scene._trazomob_migrated = True
        from ...domain.migration import migrate_scene_trazomob_entities
        from ...render.lighting import migrate_legacy_lights

        # The pending timer must not keep a closed document alive: a tab can
        # be closed inside those 250 ms, and a strong reference here would
        # hold its viewport (and scene) after the C++ object is gone.
        scene_ref = weakref.ref(scene)
        viewport_ref = weakref.ref(vp)

        def migrate_when_due():
            live_scene = scene_ref()
            live_viewport = viewport_ref()
            if live_scene is None or live_viewport is None:
                return
            from shiboken6 import isValid
            if not isValid(live_viewport):   # C++ object retired with its tab
                return
            migrate_scene_trazomob_entities(
                live_scene, viewport=live_viewport,
                migrate_lights=migrate_legacy_lights)

        QTimer.singleShot(250, migrate_when_due)


def setup_document_sync(ctx: BootstrapContext) -> None:
    """Conecta abas existentes e mantém vãos de parede sincronizados."""
    for init_vp in host.all_viewports(
            window=ctx.main_window, viewport=ctx.viewport, app=ctx.app):
        wire_viewport(ctx, init_vp)

    resync_state = {"pending": False, "busy": False}

    def do_resync():
        resync_state["pending"] = False
        if resync_state["busy"]:
            return
        resync_state["busy"] = True
        try:
            vp = ctx.active_viewport()
            wire_viewport(ctx, vp)
            if vp is not None:
                ctx.wall_mgr.viewport = vp
                ctx.wall_mgr.sync_with_scene(getattr(vp, "scene", None))
                if hasattr(vp, "scene"):
                    from ...wall.mesh_builder import WallMeshBuilder

                    if WallMeshBuilder.sync_scene_wall_openings(vp.scene):
                        vp.update()
            if ctx.main_window is not None:
                dlg = getattr(ctx.main_window, "_trazomob_dialog", None)
                if dlg is not None and dlg.isVisible() and hasattr(dlg, "sync_to_active_document"):
                    dlg.sync_to_active_document(vp)
                light_dlg = getattr(ctx.main_window, "_trazomob_light_dlg", None)
                if light_dlg is not None and light_dlg.isVisible() and hasattr(light_dlg, "sync_to_active_document"):
                    light_dlg.sync_to_active_document(vp)
        except Exception as exc:  # noqa: BLE001 - resync never breaks the host signal
            logger.debug("re-sincronização dos vãos da parede falhou: %s", exc)
        finally:
            resync_state["busy"] = False

    def schedule_resync():
        if not resync_state["pending"] and not resync_state["busy"]:
            resync_state["pending"] = True
            QTimer.singleShot(0, do_resync)

    if hasattr(ctx.app, "on_document_changed"):
        ctx.app.on_document_changed(schedule_resync)
    if ctx.main_window is not None and hasattr(ctx.main_window, "documentChanged"):
        try:
            ctx.main_window.documentChanged.connect(schedule_resync)
        except Exception:  # noqa: BLE001, S110 - hosts may not expose this signal
            pass

    if hasattr(ctx.app, "on_document_closed"):
        def on_doc_closed(closed_scene):
            # A viewport original pode ter sido fechada: não manter o documento vivo.
            try:
                if (ctx.viewport is not None and closed_scene is not None
                        and getattr(ctx.viewport, "scene", None) is closed_scene):
                    ctx.viewport = None
            except RuntimeError:  # C++ object already deleted
                ctx.viewport = None

            surviving = []
            for tracked_vp in ctx.wired_viewports:
                try:
                    if closed_scene is not None and getattr(tracked_vp, "scene", None) is closed_scene:
                        drag_f = getattr(tracked_vp, "_trazomob_drag_filter", None)
                        if drag_f is not None and hasattr(drag_f, "cleanup"):
                            drag_f.cleanup()
                        divider_f = getattr(tracked_vp, "_trazomob_divider_drag", None)
                        if divider_f is not None and hasattr(divider_f, "cleanup"):
                            divider_f.cleanup()
                        continue
                    surviving.append(tracked_vp)
                except RuntimeError:
                    continue
            ctx.wired_viewports[:] = surviving

            active_vp = ctx.active_viewport()
            ctx.wall_mgr.viewport = active_vp
            ctx.wall_mgr.sync_with_scene(getattr(active_vp, "scene", None))

        ctx.app.on_document_closed(on_doc_closed)
