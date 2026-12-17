# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Sidebar integration for continuous wardrobes (Fase 1).

Selecting a module built by ``armario_continuo`` shows a compact section in the
*Frentes & Estrutura* tab with a summary of the bays and an **Editar vãos…**
button. The button reopens the composer prefilled with the module's
``WardrobeSpec`` and rebuilds the module through the regular
``_apply_changes_to_selected`` path, so Undo/Redo and positioning keep working
exactly like every other module.
"""
from __future__ import annotations

from PySide6.QtWidgets import QDialog

from ..domain.i18n import tr
from ..domain.schema import module_params, set_wardrobe_data, wardrobe_params
from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_composer import RUN_BUILDER_TYPE


class SidebarWardrobeMixin:
    """Edition of the run wardrobe spec from the sidebar."""

    def _is_run_wardrobe(self, params: dict | None = None) -> bool:
        """Whether the module uses the continuous wardrobe engine.

        Legacy ``armario_maleiro_tamponado`` is included because it is migrated
        to the single run builder (no parallel engine / no parallel UI).
        """
        data = params if isinstance(params, dict) else {}
        tipo = str(data.get("tipo") or "").lower()
        return tipo in (RUN_BUILDER_TYPE, "wardrobe_run", "armario_maleiro_tamponado")

    def _prepare_run_dimension_limits(self, mod, params: dict | None = None) -> None:
        """Allows the width/height spin boxes to hold runs wider than one sheet.

        Regular modules are limited to the usable board length; a continuous
        run (catalog cards are 3.20 m) legitimately exceeds it, so its spec
        dimensions raise the limit while it is selected.
        """
        from ..domain.materials_catalog import CHAPA_MAX_COMPRIMENTO_UTIL_MM

        limit = int(CHAPA_MAX_COMPRIMENTO_UTIL_MM)
        if self._is_run_wardrobe(params):
            try:
                spec = self._run_wardrobe_spec(mod)
            except (AttributeError, KeyError, TypeError, ValueError):
                spec = None
            if spec is not None:
                limit = max(
                    limit,
                    round(max(float(spec.width_mm), float(spec.height_mm),
                              float(spec.depth_mm))),
                )
        for name in ("sp_largura", "sp_altura", "sp_prof"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setMaximum(limit)

    def _run_wardrobe_status_text(self, spec: WardrobeSpec) -> str:
        """Short summary shown under the section title."""
        bays = len(spec.bays)
        fronts = {
            "sliding": tr("Portas de correr"),
            "hinged": tr("Portas de giro"),
            "none": tr("Sem portas"),
        }.get(str(spec.fronts or "none"), str(spec.fronts))
        return tr(
            "{n} vãos · {w:.0f} × {h:.0f} mm · {fronts}",
            n=bays, w=float(spec.width_mm), h=float(spec.height_mm),
            fronts=fronts)

    def _run_wardrobe_spec(self, mod) -> WardrobeSpec:
        """Reads the stored spec, falling back to the legacy parameters."""
        params = module_params(mod)
        stored = wardrobe_params(mod)
        if stored:
            return WardrobeSpec.from_dict(stored)
        return WardrobeSpec.from_module_params(params)

    def _sync_run_form_dimensions(self, spec: WardrobeSpec) -> None:
        """Mirrors the spec dimensions into the sidebar spin boxes.

        ``extract_ui_module_params`` reads those widgets on apply, so they must
        carry the values chosen in the composer.
        """
        widgets = (
            ("sp_largura", spec.width_mm),
            ("sp_altura", spec.height_mm),
            ("sp_prof", spec.depth_mm),
            ("sp_rodape", spec.plinth_mm),
        )
        for name, value in widgets:
            widget = getattr(self, name, None)
            if widget is None:
                continue
            if round(float(value)) > widget.maximum():
                widget.setMaximum(round(float(value)))
            widget.blockSignals(True)
            widget.setValue(round(float(value)))
            widget.blockSignals(False)

    def _on_convert_legacy_wardrobe(self) -> None:
        """Converts the selected ``armario_maleiro_tamponado`` into a run.

        The legacy parameters are migrated once with
        ``WardrobeSpec.from_module_params`` and rebuilt by the continuous
        builder in a single history step, so ``Ctrl+Z`` restores the old module.
        """
        mod = self._active_selected_module()
        if mod is None:
            return
        params = module_params(mod)
        if str(params.get("tipo") or "") != "armario_maleiro_tamponado":
            return

        spec = WardrobeSpec.from_module_params(params)
        set_wardrobe_data(mod, spec)
        self._sync_run_form_dimensions(spec)
        self._apply_changes_to_selected(forced_tipo=RUN_BUILDER_TYPE)

        rebuilt = getattr(self, "_selected_module", None)
        if rebuilt is not None and hasattr(self, "load_module"):
            self.load_module(rebuilt)
        if hasattr(self, "lbl_status"):
            self.lbl_status.setText(
                "✨ " + tr("Armário maleiro convertido em armário contínuo.")
            )

    def apply_run_spec(self, spec: WardrobeSpec) -> bool:
        """Rebuilds the selected run wardrobe from *spec* in one Undo step.

        Shared by the composer, the legacy conversion and the 3D divider drag:
        the spec is stored on the module, the sidebar widgets are synced (the
        apply path reads them) and the regular ``_apply_changes_to_selected``
        rebuild runs inside a single history command.
        """
        mod = self._active_selected_module()
        if mod is None:
            return False
        set_wardrobe_data(mod, spec)
        self._sync_run_form_dimensions(spec)
        self._apply_changes_to_selected()
        rebuilt = getattr(self, "_selected_module", None)
        if rebuilt is not None and hasattr(self, "load_module"):
            self.load_module(rebuilt)
        return True

    def _edit_wardrobe_bays(self) -> None:
        """Opens the composer for the selected run wardrobe and applies it."""
        mod = self._active_selected_module()
        if mod is None:
            return
        from .wardrobe_composer_dialog import WardrobeComposerDialog

        current = self._run_wardrobe_spec(mod)
        dialog = WardrobeComposerDialog(parent=self.window(), spec=current)
        if dialog.exec() != QDialog.Accepted:
            return
        spec = dialog.spec()
        if spec is None:
            return

        # The spec is the source of truth; the rebuild normalizes the
        # dimensions from the sidebar widgets (already synced below).
        self.apply_run_spec(spec)
