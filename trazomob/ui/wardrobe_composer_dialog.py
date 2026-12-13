# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Composer dialog for continuous wardrobes (Fase 1).

Collects the run dimensions, the number of bays and the content of each bay,
then exposes a ``WardrobeSpec`` / module dictionary ready to be inserted. The
actual geometry is produced by ``armario_continuo`` (see
``builders.wardrobe_run``); this dialog never builds meshes itself.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..domain.i18n import tr
from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_composer import (
    build_spec_from_form,
    default_bay_forms,
    spec_to_form,
    spec_to_module_data,
)

_CONTENT_LABELS = (
    ("shelves", "Prateleiras"),
    ("drawers", "Gavetas"),
    ("hanging", "Cabideiro"),
    ("shoe", "Sapateira"),
    ("empty", "Vazio"),
)


class WardrobeComposerDialog(QDialog):
    """Small form that produces a continuous wardrobe spec."""

    def __init__(self, parent=None, spec: WardrobeSpec | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Construtor de Armário Contínuo"))
        self.setMinimumWidth(640)
        self._rows: list[dict[str, Any]] = []
        self._spec: WardrobeSpec | None = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr(
            "Personalize os vãos e clique em Criar armário. As divisórias "
            "entre vãos são compartilhadas para não duplicar painéis."
        )))

        form = QFormLayout()
        self.sp_width = self._spin(100, 8000, 3200, 10, tr("Largura (mm):"))
        self.sp_height = self._spin(100, 4000, 2400, 10, tr("Altura (mm):"))
        self.sp_depth = self._spin(200, 900, 600, 10, tr("Profundidade (mm):"))
        self.sp_plinth = self._spin(0, 400, 100, 10, tr("Rodapé (mm):"))
        self.sp_top = self._spin(0, 1200, 400, 10, tr("Maleiro (mm):"))
        self.sp_bays = self._spin(1, 16, 3, 1, tr("Número de vãos:"))

        self.cb_fronts = QComboBox()
        self.cb_fronts.addItem(tr("Portas de correr"), "sliding")
        self.cb_fronts.addItem(tr("Portas de giro"), "hinged")
        self.cb_fronts.addItem(tr("Sem portas"), "none")

        form.addRow(tr("Largura (mm):"), self.sp_width)
        form.addRow(tr("Altura (mm):"), self.sp_height)
        form.addRow(tr("Profundidade (mm):"), self.sp_depth)
        form.addRow(tr("Rodapé (mm):"), self.sp_plinth)
        form.addRow(tr("Maleiro (mm):"), self.sp_top)
        form.addRow(tr("Número de vãos:"), self.sp_bays)
        form.addRow(tr("Frentes:"), self.cb_fronts)
        layout.addLayout(form)

        self.table = QTableWidget(0, 3, self)
        self.table.setHorizontalHeaderLabels(
            [tr("Vão"), tr("Conteúdo:"), tr("Quantidade:")])
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        layout.addWidget(self.table, stretch=1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Criar armário"))
        buttons.button(QDialogButtonBox.Ok).setStyleSheet(
            "background-color: #7C3AED; color: white; font-weight: bold;"
            " padding: 6px 14px; border-radius: 4px;"
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.sp_bays.valueChanged.connect(self._rebuild_rows)
        if spec is not None:
            self._load_spec(spec)
        else:
            self._rebuild_rows(self.sp_bays.value())

    def _load_spec(self, spec: WardrobeSpec) -> None:
        """Prefills the form with an existing spec (sidebar/dialog reuse)."""
        form = spec_to_form(spec)
        self.sp_width.setValue(round(form["width_mm"]))
        self.sp_height.setValue(round(form["height_mm"]))
        self.sp_depth.setValue(round(form["depth_mm"]))
        self.sp_plinth.setValue(round(form["plinth_mm"]))
        self.sp_top.setValue(round(form["top_zone_mm"]))
        fronts = self.cb_fronts.findData(form["fronts"])
        self.cb_fronts.setCurrentIndex(max(fronts, 0))
        self.sp_bays.blockSignals(True)
        self.sp_bays.setValue(int(form["bay_count"]))
        self.sp_bays.blockSignals(False)
        self._rebuild_rows(int(form["bay_count"]), source=form["bays"])

    def _spin(self, minimum: int, maximum: int, value: int,
              step: int, tooltip: str) -> QSpinBox:
        spin = QSpinBox(self)
        spin.setRange(minimum, maximum)
        spin.setSingleStep(step)
        spin.setValue(value)
        spin.setToolTip(tooltip)
        return spin

    def _current_rows(self) -> list[dict[str, Any]]:
        state: list[dict[str, Any]] = []
        for row in self._rows:
            state.append({
                "kind": row["combo"].currentData(),
                "count": int(row["spin"].value()),
            })
        return state

    def _rebuild_rows(self, count: int, source: list[dict[str, Any]] | None = None) -> None:
        previous = list(source) if source is not None else self._current_rows()
        total = max(1, int(count))
        defaults = default_bay_forms(total)
        self.table.setRowCount(total)
        self._rows = []

        for index in range(total):
            source = previous[index] if index < len(previous) else defaults[index]

            item = QTableWidgetItem(str(index + 1))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(index, 0, item)

            combo = QComboBox(self.table)
            for kind, label in _CONTENT_LABELS:
                combo.addItem(tr(label), kind)
            position = combo.findData(source.get("kind"))
            combo.setCurrentIndex(max(position, 0))
            self.table.setCellWidget(index, 1, combo)

            spin = QSpinBox(self.table)
            spin.setRange(0, 20)
            spin.setValue(max(0, int(source.get("count", 0))))
            self.table.setCellWidget(index, 2, spin)

            row = {"combo": combo, "spin": spin}
            combo.currentIndexChanged.connect(
                lambda _idx, r=row: self._sync_count_state(r))
            self._rows.append(row)
            self._sync_count_state(row)

    def _sync_count_state(self, row: dict[str, Any]) -> None:
        kind = row["combo"].currentData()
        row["spin"].setEnabled(kind in ("shelves", "drawers", "shoe"))

    def form_data(self) -> dict[str, Any]:
        return {
            "width_mm": self.sp_width.value(),
            "height_mm": self.sp_height.value(),
            "depth_mm": self.sp_depth.value(),
            "plinth_mm": self.sp_plinth.value(),
            "top_zone_mm": self.sp_top.value(),
            "bay_count": self.sp_bays.value(),
            "fronts": self.cb_fronts.currentData(),
            "bays": self._current_rows(),
        }

    def _accept(self) -> None:
        spec = build_spec_from_form(self.form_data())
        issues = spec.validation_issues()
        if issues:
            QMessageBox.warning(
                self, tr("Construtor de Armário Contínuo"),
                tr("Verifique as medidas: largura, altura e profundidade "
                   "precisam ser positivas."),
            )
            return
        self._spec = spec
        self.accept()

    def spec(self) -> WardrobeSpec | None:
        return self._spec

    def module_data(self) -> dict[str, Any]:
        spec = self._spec or build_spec_from_form(self.form_data())
        return spec_to_module_data(spec)
