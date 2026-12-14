# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Composer dialog for continuous wardrobes (Fase 1).

Collects the run dimensions, the bays (width, weight and side-panel policy) and
the stacked zones of every bay, then exposes a ``WardrobeSpec`` / module
dictionary ready to be inserted. The actual geometry is produced by
``armario_continuo`` (see ``builders.wardrobe_run``); this dialog never builds
meshes itself.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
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

_SIDE_PANEL_LABELS = (
    ("auto", "Automática"),
    ("shared", "Compartilhada"),
    ("own", "Própria"),
    ("none", "Sem lateral"),
)


class WardrobeComposerDialog(QDialog):
    """Form that produces a continuous wardrobe spec with multi-zone bays."""

    def __init__(self, parent=None, spec: WardrobeSpec | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Construtor de Armário Contínuo"))
        self.setMinimumWidth(760)
        self._bay_rows: list[dict[str, Any]] = []
        self._zone_rows: list[dict[str, Any]] = []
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

        layout.addWidget(QLabel(tr("Vãos (largura 0 = automática):")))
        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(
            [tr("Vão"), tr("Largura (mm):"), tr("Peso:"), tr("Lateral:")])
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        layout.addWidget(self.table, stretch=1)

        layout.addWidget(QLabel(tr("Zonas (de baixo para cima):")))
        self.table_zones = QTableWidget(0, 5, self)
        self.table_zones.setHorizontalHeaderLabels(
            [tr("Vão"), tr("Conteúdo:"), tr("Quantidade:"), tr("LED"), tr("Espelho")])
        self.table_zones.verticalHeader().setVisible(False)
        header_z = self.table_zones.horizontalHeader()
        header_z.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header_z.setSectionResizeMode(1, QHeaderView.Stretch)
        header_z.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header_z.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header_z.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        layout.addWidget(self.table_zones, stretch=1)

        zone_buttons = QHBoxLayout()
        self.btn_add_zone = QPushButton(tr("Adicionar zona"))
        self.btn_remove_zone = QPushButton(tr("Remover zona"))
        self.btn_apply_all_bays = QPushButton(tr("Aplicar vão 1 a todos"))
        self.btn_equal_widths = QPushButton(tr("Larguras iguais"))
        self.btn_add_zone.clicked.connect(self._add_zone)
        self.btn_remove_zone.clicked.connect(self._remove_zone)
        self.btn_apply_all_bays.clicked.connect(self._apply_first_bay_to_all)
        self.btn_equal_widths.clicked.connect(self._reset_widths)
        zone_buttons.addWidget(self.btn_add_zone)
        zone_buttons.addWidget(self.btn_remove_zone)
        zone_buttons.addWidget(self.btn_apply_all_bays)
        zone_buttons.addWidget(self.btn_equal_widths)
        zone_buttons.addStretch(1)
        layout.addLayout(zone_buttons)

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

        self.sp_bays.valueChanged.connect(
            lambda count: self._rebuild_bays(count))
        if spec is not None:
            self._load_spec(spec)
        else:
            self._rebuild_bays(self.sp_bays.value())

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
        self._rebuild_bays(int(form["bay_count"]), source=form["bays"])

    def _spin(self, minimum: int, maximum: int, value: int,
              step: int, tooltip: str) -> QSpinBox:
        spin = QSpinBox(self)
        spin.setRange(minimum, maximum)
        spin.setSingleStep(step)
        spin.setValue(value)
        spin.setToolTip(tooltip)
        return spin

    def _rebuild_bays(self, count: int, source: list[dict[str, Any]] | None = None) -> None:
        previous = list(source) if source is not None else self._current_bays()
        total = max(1, int(count))
        defaults = default_bay_forms(total)
        self.table.setRowCount(total)
        self._bay_rows = []

        for index in range(total):
            data = previous[index] if index < len(previous) else defaults[index]

            item = QTableWidgetItem(str(index + 1))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(index, 0, item)

            width = QSpinBox(self.table)
            width.setRange(0, 8000)
            width.setSingleStep(10)
            width.setSpecialValueText(tr("Auto"))
            width.setValue(max(0, round(float(data.get("width_mm") or 0.0))))
            self.table.setCellWidget(index, 1, width)

            weight = QDoubleSpinBox(self.table)
            weight.setRange(0.1, 50.0)
            weight.setSingleStep(0.1)
            weight.setDecimals(1)
            weight.setValue(max(0.1, float(data.get("weight") or 1.0)))
            self.table.setCellWidget(index, 2, weight)

            side = QComboBox(self.table)
            for kind, label in _SIDE_PANEL_LABELS:
                side.addItem(tr(label), kind)
            position = side.findData(data.get("side_panel") or "auto")
            side.setCurrentIndex(max(position, 0))
            self.table.setCellWidget(index, 3, side)

            self._bay_rows.append({
                "width": width, "weight": weight, "side": side,
            })

        zones: list[dict[str, Any]] = []
        per_bay = [0] * total
        for index, data in enumerate(previous[:total]):
            raw = data.get("zones")
            if isinstance(raw, list) and raw:
                for zone in raw:
                    if isinstance(zone, dict):
                        zones.append({"bay": index, **zone})
                        per_bay[index] += 1
            elif data.get("kind") and data.get("kind") != "empty":
                zones.append({"bay": index, "kind": data.get("kind"),
                              "count": data.get("count", 0)})
                per_bay[index] += 1
        for index in range(total):
            if per_bay[index] == 0:
                zones.append({"bay": index, **defaults[index]})
        self._rebuild_zones(total, zones)

    def _rebuild_zones(self, bay_count: int, zones: list[dict[str, Any]]) -> None:
        self.table_zones.setRowCount(0)
        self._zone_rows = []
        for zone in zones:
            self._append_zone_row(bay_count, zone)

    def _append_zone_row(self, bay_count: int, zone: dict[str, Any]) -> None:
        index = self.table_zones.rowCount()
        self.table_zones.insertRow(index)

        bay = QComboBox(self.table_zones)
        for number in range(1, max(1, bay_count) + 1):
            bay.addItem(str(number), number - 1)
        position = bay.findData(int(zone.get("bay", 0) or 0))
        bay.setCurrentIndex(max(position, 0))
        self.table_zones.setCellWidget(index, 0, bay)

        combo = QComboBox(self.table_zones)
        for kind, label in _CONTENT_LABELS:
            combo.addItem(tr(label), kind)
        position = combo.findData(zone.get("kind"))
        combo.setCurrentIndex(max(position, 0))
        self.table_zones.setCellWidget(index, 1, combo)

        spin = QSpinBox(self.table_zones)
        spin.setRange(0, 20)
        spin.setValue(max(0, int(zone.get("count", 0) or 0)))
        self.table_zones.setCellWidget(index, 2, spin)

        led = QCheckBox(self.table_zones)
        led.setChecked(bool(zone.get("led")))
        self.table_zones.setCellWidget(index, 3, led)

        mirror = QCheckBox(self.table_zones)
        mirror.setChecked(bool(zone.get("mirror")))
        self.table_zones.setCellWidget(index, 4, mirror)

        row = {"bay": bay, "combo": combo, "spin": spin, "led": led, "mirror": mirror}
        combo.currentIndexChanged.connect(
            lambda _idx, r=row: self._sync_count_state(r))
        self._zone_rows.append(row)
        self._sync_count_state(row)

    def _add_zone(self) -> None:
        bay_count = max(1, int(self.sp_bays.value()))
        current = self.table_zones.currentRow()
        bay = 0
        if 0 <= current < len(self._zone_rows):
            bay = int(self._zone_rows[current]["bay"].currentData() or 0)
        self._append_zone_row(bay_count, {"bay": bay, "kind": "shelves", "count": 4})

    def _remove_zone(self) -> None:
        row = self.table_zones.currentRow()
        if row < 0 or row >= len(self._zone_rows):
            row = len(self._zone_rows) - 1
        if row < 0:
            return
        self.table_zones.removeRow(row)
        self._zone_rows.pop(row)

    def _apply_first_bay_to_all(self) -> None:
        """Copies the first bay's attributes and zones to every other bay."""
        bays = self._current_bays()
        if not bays:
            return
        base = bays[0]
        source = [
            {
                "width_mm": base["width_mm"],
                "weight": base["weight"],
                "side_panel": base["side_panel"],
                "zones": [dict(zone) for zone in base["zones"]],
                "kind": base["kind"],
                "count": base["count"],
            }
            for _ in bays
        ]
        count = max(1, int(self.sp_bays.value()))
        self._rebuild_bays(count, source=source)

    def _reset_widths(self) -> None:
        """Returns every bay width to automatic (equal distribution)."""
        for row in self._bay_rows:
            row["width"].setValue(0)

    def _sync_count_state(self, row: dict[str, Any]) -> None:
        kind = row["combo"].currentData()
        row["spin"].setEnabled(kind in ("shelves", "drawers", "shoe"))

    def _current_bays(self) -> list[dict[str, Any]]:
        bays: list[dict[str, Any]] = []
        for index, row in enumerate(self._bay_rows):
            bays.append({
                "width_mm": float(row["width"].value()),
                "weight": float(row["weight"].value()),
                "side_panel": row["side"].currentData() or "auto",
                "zones": [],
                "kind": "empty",
                "count": 0,
            })
        for zone in self._zone_rows:
            bay_index = int(zone["bay"].currentData() or 0)
            if 0 <= bay_index < len(bays):
                bays[bay_index]["zones"].append({
                    "kind": zone["combo"].currentData(),
                    "count": int(zone["spin"].value()),
                    "led": bool(zone["led"].isChecked()),
                    "mirror": bool(zone["mirror"].isChecked()),
                })
        for bay in bays:
            if bay["zones"]:
                bay["kind"] = bay["zones"][0]["kind"]
                bay["count"] = bay["zones"][0]["count"]
        return bays

    def form_data(self) -> dict[str, Any]:
        return {
            "width_mm": self.sp_width.value(),
            "height_mm": self.sp_height.value(),
            "depth_mm": self.sp_depth.value(),
            "plinth_mm": self.sp_plinth.value(),
            "top_zone_mm": self.sp_top.value(),
            "bay_count": self.sp_bays.value(),
            "fronts": self.cb_fronts.currentData(),
            "bays": self._current_bays(),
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
