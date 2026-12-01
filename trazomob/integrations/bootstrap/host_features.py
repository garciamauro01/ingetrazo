# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Registro de outliner, overlay de luzes, pickables e ação de menu do host."""
from __future__ import annotations

from ...domain.i18n import tr
from .. import host_calls
from .. import platform as host
from .context import BootstrapContext


def _outliner_provider(group):
    from ...domain.entity import get_trazomob

    tm = get_trazomob(group)
    if not tm:
        return None
    kind = tm.get("kind", "")
    if kind == "module":
        tipo = str(tm.get("tipo", "Modulo"))
        w = tm.get("largura", tm.get("largura_mm", 0))
        h = tm.get("altura", tm.get("altura_mm", 0))
        d = tm.get("profundidade", tm.get("profundidade_mm", 0))
        dim_str = f"{int(w)} x {int(h)} x {int(d)} mm" if w and h and d else "-"
        return {
            "type": tr("Movel"),
            "props": [
                (tr("Tipo"), tipo),
                (tr("Dimensoes"), dim_str),
            ],
        }
    if kind == "wall":
        alt = tm.get("altura", 2.6)
        esp = tm.get("espessura", 0.15)
        n_segs = len(tm.get("pontos", []))
        return {
            "type": tr("Parede"),
            "props": [
                (tr("Altura"), f"{float(alt):.2f} m"),
                (tr("Espessura"), f"{float(esp) * 100:.0f} cm"),
                (tr("Segmentos"), str(max(1, n_segs - 1))),
            ],
        }
    if kind == "esquadria":
        tipo = str(tm.get("tipo", "Esquadria"))
        w = tm.get("largura_mm", 0)
        h = tm.get("altura_mm", 0)
        p = tm.get("peitoril_mm", 0)
        med_str = f"{int(w)} x {int(h)} mm" if w and h else "-"
        return {
            "type": tr("Esquadria"),
            "props": [
                (tr("Tipo"), tipo),
                (tr("Medidas"), med_str),
                (tr("Peitoril"), f"{int(p)} mm" if p else "0 mm"),
            ],
        }
    if kind in ("floor", "ceiling", "bancada", "light"):
        nomes = {"floor": tr("Piso"), "ceiling": tr("Teto"),
                 "bancada": tr("Bancada"), "light": tr("Iluminacao")}
        return {"type": nomes.get(kind, "TrazoMob"), "props": []}
    return None


# First-party: lê apenas group.ext, então o host pode atualizar linhas
# incrementalmente (provedores de terceiros podem devolver dados arbitrários).
_outliner_provider.is_first_party = True


def setup_host_features(ctx: BootstrapContext) -> None:
    """Registra as integrações opcionais oferecidas pelo host."""
    if hasattr(ctx.app, "add_outliner_kind"):
        ctx.app.add_outliner_kind(_outliner_provider)

    if hasattr(ctx.app, "add_overlay"):
        from ...render.lighting import TrazoMobLightVisualizer

        ctx.app.add_overlay(
            lambda vp, painter: TrazoMobLightVisualizer.draw_trazomob_lights(vp, painter)
        )

    if hasattr(ctx.app, "add_pickable"):
        from ...render.lighting import TrazoMobLightVisualizer

        def pick_light(vp, px, py):
            res = TrazoMobLightVisualizer.pick_light_or_target(vp, px, py)
            return res if res is not None else None

        def on_light_selected(hit):
            vp = ctx.active_viewport()
            if hit is None:
                TrazoMobLightVisualizer.set_selected_index(None, vp)
                ctx.sidebar_panel.clear_light_selection()
                index = None
            else:
                _, idx = hit
                TrazoMobLightVisualizer.set_selected_index(idx, vp)
                ctx.sidebar_panel.load_light(idx)
                index = idx
            # A aba Render compartilha as luzes: manter a mesma seleção evita
            # que Delete atue sobre outra luz.
            host_calls.sync_render_light_selection(
                index, window=host.window_of(viewport=vp))

        def delete_light(hit):
            if hit is not None:
                _, idx = hit
                ctx.sidebar_panel.load_light(idx)
                ctx.sidebar_panel._delete_selected_light()

        ctx.app.add_pickable(
            pick=pick_light,
            on_select=on_light_selected,
            delete=delete_light,
        )

    if hasattr(ctx.app, "add_menu_action") and ctx.sidebar_dock is not None:
        ctx.app.add_menu_action(
            tr("Painel Lateral do TrazoMob"),
            ctx.sidebar_panel.focus_panel,
            tip=tr("Abre o editor de módulos dinâmicos na barra lateral."),
        )

    from PySide6.QtWidgets import QApplication
    win = (
        getattr(ctx.app, "_window", None)
        or getattr(ctx.app, "_win", None)
        or (ctx.sidebar_panel.window() if ctx.sidebar_panel is not None else None)
        or host.window_of(viewport=ctx.active_viewport())
        or next((x for x in QApplication.topLevelWidgets() if hasattr(x, "addToolBar")), None)
    )
    if win is not None and getattr(win, "_trazomob_module_ribbon", None) is None:
        from PySide6.QtCore import Qt
        from ...ui.module_ribbon import TrazoMobModuleRibbonBar

        vp = ctx.active_viewport() or getattr(win, "viewport", None)
        ribbon = TrazoMobModuleRibbonBar(win, vp, ctx.sidebar_panel)
        win._trazomob_module_ribbon = ribbon
        if hasattr(win, "addToolBar"):
            win.addToolBar(Qt.TopToolBarArea, ribbon)
