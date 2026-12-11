# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""3D parametric builder for cabinets and MDF boards (CabinetBuilder)."""
from __future__ import annotations

from PySide6.QtGui import QVector3D

from core.group import Group
from core.history import Command

from ..builders.chapa_builder import build_chapa, build_chapa_mm
from ..builders.mesh_utils import _make_board_mesh, create_board_group
from .cabinet_caixa import CaixaMixin
from .cabinet_delegates import DelegatesMixin
from .cabinet_module_group import ModuleGroupMixin
from .cabinet_transform import CabinetTransformMixin
from .wardrobe_run import WardrobeRunMixin

__all__ = [
    "CabinetBuilder",
    "RotateTrazoMobModuleCommand",
    "_make_board_mesh",
    "build_chapa",
    "build_chapa_mm",
    "create_board_group",
]


class RotateTrazoMobModuleCommand(Command):
    """Reversible (Undo/Redo) command for rotating modules and scene objects."""

    keeps_paint = True

    def __init__(
        self,
        module_group: Group,
        degrees: float,
        center: tuple[float, float, float] | QVector3D | None = None,
        axis: tuple[float, float, float] | QVector3D = (0.0, 0.0, 1.0),
        viewport=None,
    ):
        self.module_group = module_group
        self.degrees = float(degrees)
        self.center = center
        self.axis = axis
        self.viewport = viewport
        self._resolved_center: QVector3D | None = None

    def do(self, scene) -> None:
        if self.center is None and self._resolved_center is None and self.module_group is not None:
            self._resolved_center = CabinetBuilder.resolve_rotation_center(self.module_group)
        eff_center = self.center if self.center is not None else self._resolved_center
        CabinetBuilder.rotate_module(
            self.module_group, self.degrees, center=eff_center, axis=self.axis, scene=scene, viewport=self.viewport
        )

    def undo(self, scene) -> None:
        eff_center = self.center if self.center is not None else self._resolved_center
        CabinetBuilder.rotate_module(
            self.module_group, -self.degrees, center=eff_center, axis=self.axis, scene=scene, viewport=self.viewport
        )



class CabinetBuilder(
    DelegatesMixin,
    ModuleGroupMixin,
    CaixaMixin,
    CabinetTransformMixin,
    WardrobeRunMixin,
):
    """Generates dynamic modules and their component parts."""
