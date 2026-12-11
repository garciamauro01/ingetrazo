# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Camada de acesso do TrazoMob às APIs do IngeTrazo.

O TrazoMob é first-party: o host chama as funções de
:mod:`integrations.host_calls` diretamente nos pontos de edição. Aqui ficam
apenas as consultas e ações que o TrazoMob ainda precisa fazer *sobre* o host
(janela ativa, estilos, diálogos, docks).

Regras (verificadas por ``tests/test_platform_contract.py``):

1. Nenhum outro módulo do TrazoMob acessa atributos privados do host
   (``main_window._*``, ``viewport._*``) por conta própria: chama este módulo.
2. Toda capacidade é detectada antes de usada e degrada com elegância: um
   host que mudou não derruba o TrazoMob.

Se o IngeTrazo mudar, este arquivo é o único que precisa mudar.
"""
from __future__ import annotations

import importlib
import logging
from typing import Any


def face_attrs_from_json(raw: Any) -> Any:
    """Wrapper público para ``formats.igz._face_attrs_from_json``."""
    from formats.igz import _face_attrs_from_json
    return _face_attrs_from_json(raw)


def dirty_group_chunks(scene: Any) -> None:
    """Wrapper público para ``core.history._dirty_group_chunks``."""
    from core.history import _dirty_group_chunks
    _dirty_group_chunks(scene)


def remap_uvws(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``core.group._remap_uvws``."""
    from core.group import _remap_uvws
    return _remap_uvws(*args, **kwargs)


def invalidate_viewport_caches(viewport: Any) -> None:
    """Invalida caches internos de renderização e picking do viewport."""
    if viewport is None:
        return
    if hasattr(viewport, "_group_chunks"):
        viewport._group_chunks.clear()
    if hasattr(viewport, "_inst_chunks"):
        viewport._inst_chunks.clear()
    if hasattr(viewport, "_placement_proxies"):
        viewport._placement_proxies.clear()
    viewport._placements_memo = None
    viewport._pick_block = None
    viewport._pick_memo = None
    viewport._face_any_memo = None
    if hasattr(viewport, "_dirty"):
        viewport._dirty = True


def topology_key(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``core.topology._key``."""
    from core.topology import _key
    return _key(*args, **kwargs)


def paint_of(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``views.viewport._paint_of``."""
    from views.viewport import _paint_of
    return _paint_of(*args, **kwargs)


def proto_wrapper(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``views.viewport._proto_wrapper``."""
    from views.viewport import _proto_wrapper
    return _proto_wrapper(*args, **kwargs)


def viewport_build_ctx(viewport: Any, event: Any) -> Any:
    """Wrapper público para ``viewport._build_ctx(event)``."""
    return viewport._build_ctx(event)


def viewport_pixel_to_ray(viewport: Any, x: float, y: float) -> Any:
    """Wrapper público para ``viewport._pixel_to_ray(x, y)``."""
    return viewport._pixel_to_ray(x, y)


def viewport_ray_plane(viewport: Any, orig: Any, dirc: Any, c_world: Any, n_world: Any) -> Any:
    """Wrapper público para ``viewport._ray_plane(...)``."""
    return viewport._ray_plane(orig, dirc, c_world, n_world)


def clear_viewport_box_selection(viewport: Any) -> None:
    """Limpa estado de seleção em caixa no viewport."""
    if viewport is None:
        return
    viewport._box_active = False
    viewport._box_start = None
    viewport._box_cur = None


def register_viewport_overlay(viewport: Any, fn: Any) -> None:
    """Registra um callback de overlay na lista do viewport."""
    if viewport is None:
        return
    if not hasattr(viewport, "_ext_overlays") or viewport._ext_overlays is None:
        viewport._ext_overlays = []
    if fn not in viewport._ext_overlays:
        viewport._ext_overlays.append(fn)


def unregister_viewport_overlay(viewport: Any, fn: Any) -> None:
    """Remove um callback de overlay da lista do viewport."""
    if viewport is None:
        return
    overlays = getattr(viewport, "_ext_overlays", None)
    if isinstance(overlays, list) and fn in overlays:
        overlays.remove(fn)


def viewport_model_diag(viewport: Any, default: float = 1.0) -> float:
    """Retorna a diagonal do modelo no viewport de forma segura."""
    fn = getattr(viewport, "_model_diag", None)
    if callable(fn):
        try:
            return max(1.0, float(fn()))
        except Exception:
            pass
    return default


def clear_viewport_zoom_focus(viewport: Any) -> None:
    """Limpa o foco de zoom interno do viewport."""
    if viewport is not None and hasattr(viewport, "_zoom_focus"):
        viewport._zoom_focus = None


def viewport_context_pixel(viewport: Any) -> Any:
    """Retorna a posição do último clique de menu de contexto no viewport."""
    return getattr(viewport, "_context_pixel", None)


def local_points(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``core.group._local_points``."""
    from core.group import _local_points
    return _local_points(*args, **kwargs)


def plog(*args: Any, **kwargs: Any) -> Any:
    """Wrapper público para ``core.history._plog``."""
    from core.history import _plog
    return _plog(*args, **kwargs)


def invalidate_transform_viewport_caches(viewport: Any) -> None:
    """Invalida caches de posicionamento/silhueta após transformações."""
    if viewport is None:
        return
    viewport._placements_memo = None
    viewport._epoch_same = None
    viewport._static_occl_memo = None
    viewport._sil_table = None

logger = logging.getLogger("trazomob.platform")


# ---------------------------------------------------------------------------
# Versão e capacidades do host
# ---------------------------------------------------------------------------

def host_version() -> str | None:
    """Versão do IngeTrazo em execução, ou ``None`` fora do host."""
    try:
        from core.version import __version__
        return str(__version__)
    except Exception:
        return None


def api_version() -> int | None:
    """``API_VERSION`` da API de extensões, ou ``None`` fora do host."""
    try:
        from views.extension_api import API_VERSION
        return int(API_VERSION)
    except Exception:
        return None


def window_of(window: Any = None, viewport: Any = None) -> Any:
    """A janela principal, dada a janela, o viewport ou o ``app``."""
    if window is None:
        window = getattr(viewport, "window", None)
        window = window() if callable(window) else window
    return window


def active_viewport(window: Any = None, viewport: Any = None, app: Any = None) -> Any:
    """Retorna o viewport do documento atualmente ativo na janela principal."""
    win = window_of(window, viewport)
    if win is None and app is not None:
        win = getattr(app, "window", None)
    if win is not None and hasattr(win, "documents"):
        win_vp = getattr(win, "viewport", None)
        if win_vp is not None and not callable(win_vp):
            return win_vp
    if app is not None:
        app_vp = getattr(app, "viewport", None)
        if app_vp is not None and not callable(app_vp):
            return app_vp
    if win is not None and window is not None:
        win_vp = getattr(win, "viewport", None)
        if win_vp is not None and not callable(win_vp) and win_vp is not win:
            return win_vp
    return viewport


def all_viewports(window: Any = None, viewport: Any = None, app: Any = None) -> list[Any]:
    """Retorna todos os viewports de documentos abertos conhecidos pelo host."""
    win = window_of(window, viewport)
    if win is None and app is not None:
        win = getattr(app, "window", None)
    if win is not None:
        if hasattr(win, "all_viewports"):
            try:
                vps = [vp for vp in (win.all_viewports() or []) if vp is not None]
                if vps:
                    return vps
            except Exception:
                pass
        docs = getattr(win, "documents", None)
        if docs:
            vps = []
            for doc in docs:
                for attr in ("front_view", "viewport"):
                    vp = getattr(doc, attr, None)
                    if vp is not None and vp not in vps:
                        vps.append(vp)
            if vps:
                return vps
    vp = active_viewport(window=window, viewport=viewport, app=app)
    return [vp] if vp is not None else []


def capabilities(window: Any = None, viewport: Any = None) -> dict[str, bool]:
    """O que este host sabe fazer. Consulte em vez de usar ``hasattr`` solto."""
    win = window_of(window, viewport)
    if win is None:
        return {}
    return {
        "display_style": callable(getattr(win, "_apply_display_style", None)),
        "style_field": callable(getattr(win, "_set_style_field", None)),
        "style_menu": callable(getattr(win, "_sync_style_menu", None)),
        "xray": callable(getattr(win, "_toggle_xray", None)),
        "plugin_tool": callable(getattr(win, "_activate_plugin_tool", None)),
        "insert_component": callable(getattr(win, "_on_insert_component", None)),
        "insert_person": callable(getattr(win, "_on_insert_person_2d", None)),
        "insert_user_component": callable(
            getattr(win, "insert_user_component", None)),
        "save_user_geometry": callable(
            getattr(win, "save_user_component_geometry", None)),
        "import_user_component": callable(
            getattr(win, "import_user_component", None)),
        "open_user_library": callable(
            getattr(win, "_on_open_user_library", None)),
        "extension_dock": callable(getattr(win, "_register_extension_dock", None)),
    }


def supports(name: str, window: Any = None, viewport: Any = None) -> bool:
    return bool(capabilities(window, viewport).get(name, False))


def _scene(viewport: Any):
    return getattr(viewport, "scene", None)


# ---------------------------------------------------------------------------
# Estilos de visualização
# ---------------------------------------------------------------------------

def apply_display_style(window: Any, viewport: Any, preset: Any) -> bool:
    """Aplica um estilo de face. Usa a API do host quando existe; senão,
    escreve direto na cena (que é API pública do documento)."""
    viewport = active_viewport(window, viewport)
    win = window_of(window, viewport)
    apply_fn = getattr(win, "_apply_display_style", None)
    if callable(apply_fn):
        apply_fn(preset)
        return True
    scene = _scene(viewport)
    if scene is None or not hasattr(scene, "display_style"):
        logger.debug("host sem suporte a estilo de visualização")
        return False
    scene.display_style = preset.copy()
    sync_style_menu(win)
    update = getattr(viewport, "update", None)
    if callable(update):
        update()
    return True


def set_style_field(window: Any, viewport: Any, name: str, value: bool) -> bool:
    """Liga/desliga um campo booleano do estilo (edges, profiles, ...)."""
    viewport = active_viewport(window, viewport)
    win = window_of(window, viewport)
    setter = getattr(win, "_set_style_field", None)
    if callable(setter):
        setter(name, value)
        return True
    scene = _scene(viewport)
    style = getattr(scene, "display_style", None)
    if style is None or not hasattr(style, name):
        return False
    setattr(style, name, bool(value))
    update = getattr(viewport, "update", None)
    if callable(update):
        update()
    return True


def sync_style_menu(window: Any) -> bool:
    syncer = getattr(window_of(window), "_sync_style_menu", None)
    if callable(syncer):
        syncer()
        return True
    return False


def toggle_xray(window: Any, viewport: Any = None) -> bool:
    viewport = active_viewport(window, viewport)
    win = window_of(window, viewport)
    toggler = getattr(win, "_toggle_xray", None)
    if callable(toggler):
        toggler()
        return True
    return False


def legacy_style_toolbar(window: Any):
    """A barra ``igz_tb_style`` do host, se existir (o TrazoMob a esconde
    porque traz o próprio dropdown de estilos)."""
    win = window_of(window)
    if win is None or not callable(getattr(win, "findChildren", None)):
        return None
    from PySide6.QtWidgets import QToolBar
    for child in win.findChildren(QToolBar):
        if child.objectName() == "igz_tb_style":
            return child
    return None


# ---------------------------------------------------------------------------
# Ferramentas e componentes do host
# ---------------------------------------------------------------------------

def activate_plugin_tool(window: Any, viewport: Any, key: str,
                         fallback_factory: Any = None) -> bool:
    """Aciona uma ferramenta registrada (uma vez), com o caminho do host
    como preferido e o caminho direto do viewport como reserva.

    ``fallback_factory`` é chamado só quando o host não tem a ferramenta
    registrada, para não construir um ``Tool`` à toa.
    """
    viewport = active_viewport(window, viewport)
    win = window_of(window, viewport)
    activate = getattr(win, "_activate_plugin_tool", None)
    tools = getattr(win, "_tools", None)
    if callable(activate) and isinstance(tools, dict) and key in tools:
        activate(key)
        return True
    setter = getattr(viewport, "set_active_tool", None)
    if fallback_factory is not None and callable(setter):
        setter(fallback_factory())
        return True
    logger.debug("não foi possível ativar a ferramenta %r", key)
    return False


def insert_component(window: Any, key: str, name: str | None = None) -> bool:
    """Insere um componente nativo do IngeTrazo, pronto para posicionar."""
    fn = getattr(window_of(window), "_on_insert_component", None)
    if not callable(fn):
        logger.debug("host sem _on_insert_component: componente %r ignorado", key)
        return False
    fn(key, name)
    return True


def insert_person_2d(window: Any, image: str, height: float = 1.75,
                     name: str | None = None) -> bool:
    """Insere a figura humana em escala (billboard face-me)."""
    fn = getattr(window_of(window), "_on_insert_person_2d", None)
    if not callable(fn):
        logger.debug("host sem _on_insert_person_2d: figura %r ignorada", image)
        return False
    fn(image, height, name)
    return True


def insert_user_component(window: Any, entry: dict) -> bool:
    """Insere um componente da biblioteca do próprio usuário, pronto para
    posicionar. ``entry`` é uma ficha de :mod:`core.user_library`."""
    win = window_of(window)
    fn = getattr(win, "insert_user_component", None)
    if callable(fn):
        fn(entry)
        return True
    viewport = getattr(win, "viewport", None)
    start_place = getattr(win, "_start_place_shared", None)
    if viewport is None or not callable(start_place):
        logger.debug("host sem insert_user_component: componente %r ignorado",
                     (entry or {}).get("id"))
        return False
    from PySide6.QtWidgets import QMessageBox
    from core.i18n import tr
    from trazomob.integrations import component_loader, library_links

    def _build():
        try:
            loaded = component_loader.load_component(entry, strict=True)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(win, tr("Insert component"), str(exc))
            return None
        if loaded is None or loaded.group is None:
            return None
        library_links.mark_built_component(loaded.group, entry, library="user")
        return loaded.group

    viewport.end_group_edit()
    start_place("user_library:" + str((entry or {}).get("id", "")), _build)
    return True


def save_user_component_geometry(window: Any, group=None) -> bool:
    """Salva a geometria editada de um componente da biblioteca do usuário."""
    win = window_of(window)
    fn = getattr(win, "save_user_component_geometry", None)
    if callable(fn):
        fn(group)
        return True

    from PySide6.QtWidgets import QMessageBox
    from core.group import Group
    from core.i18n import tr
    from trazomob.integrations import user_library

    vp = getattr(win, "viewport", None)
    if group is None and vp is not None:
        scene = getattr(vp, "scene", None)
        sel = list(getattr(scene, "selection", ()) or ()) if scene is not None else []
        for obj in sel:
            if isinstance(obj, Group):
                group = obj
                break
        if group is None:
            ag = getattr(vp, "active_group", None)
            if isinstance(ag, Group):
                group = ag

    if group is None:
        QMessageBox.information(
            win,
            tr("Save geometry"),
            tr("Selecione um componente da biblioteca na cena para salvar sua geometria."),
        )
        return False

    ext = getattr(group, "ext", None)
    ident = ext.get("user_library_id") if isinstance(ext, dict) else None
    if not ident and isinstance(getattr(group, "source", None), dict):
        ident = group.source.get("user_library_id")
    if not ident or user_library.get(str(ident)) is None:
        QMessageBox.information(
            win,
            tr("Save geometry"),
            tr("O objeto selecionado não está vinculado a um componente da biblioteca do usuário."),
        )
        return False

    try:
        user_library.save_geometry(
            str(ident),
            group,
            render_materials=getattr(vp, "materials", None),
        )
    except Exception as exc:
        QMessageBox.warning(win, tr("Save geometry"), str(exc))
        return False
    return True


def import_user_component(window: Any, path: str | None = None) -> bool:
    """Abre a ficha de importação de um componente e, se confirmada, o
    posiciona. Um host sem o recurso cai no diálogo da própria biblioteca."""
    win = window_of(window)
    fn = getattr(win, "import_user_component", None)
    if callable(fn):
        fn(path)
        return True
    from trazomob.integrations.user_library_dialog import open_import_dialog
    return open_import_dialog(win, path=path) is not None


def open_user_library(window: Any, brand: str | None = None) -> bool:
    """Abre o gerenciador da biblioteca do usuário, opcionalmente já
    filtrado por marca (é o que o botão de cada marca no ribbon pede)."""
    fn = getattr(window_of(window), "_on_open_user_library", None)
    if not callable(fn):
        logger.debug("host sem _on_open_user_library")
        return False
    fn(brand)
    return True


def register_extension_dock(window: Any, dock: Any) -> bool:
    """Registra um dock na janela, pelo caminho público do host."""
    win = window_of(window)
    fn = getattr(win, "_register_extension_dock", None)
    if callable(fn):
        fn(dock)
        return True
    adder = getattr(win, "addDockWidget", None)
    if callable(adder):
        from PySide6.QtCore import Qt
        adder(Qt.RightDockWidgetArea, dock)
        return True
    return False


def import_module(name: str):
    """``importlib.import_module`` com log — para o host nunca derrubar o
    plugin por causa de um módulo que mudou de lugar."""
    try:
        return importlib.import_module(name)
    except Exception:
        logger.exception("módulo do host indisponível: %s", name)
        return None


__all__ = [
    "host_version", "api_version", "window_of", "active_viewport", "all_viewports",
    "capabilities", "supports",
    "apply_display_style", "set_style_field", "sync_style_menu", "toggle_xray",
    "legacy_style_toolbar", "activate_plugin_tool", "insert_component",
    "insert_person_2d", "insert_user_component", "save_user_component_geometry",
    "import_user_component", "open_user_library", "register_extension_dock",
    "import_module",
]
