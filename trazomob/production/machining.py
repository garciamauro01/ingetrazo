# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Compatibilidade: os modelos de usinagem agora vivem em ``domain.machining``.

Os geradores de furação são geometria pura, sem dependência de cena ou de
builders, e por isso pertencem à camada de domínio. Este módulo mantém os
imports públicos existentes intactos.
"""
from __future__ import annotations

from ..domain.machining import (
    FaceType,
    MachiningOp,
    OpType,
    make_back_panel_groove,
    make_cabinet_joint_holes,
    make_drawer_box_joint_holes,
    make_hinge_cup_holes,
    make_hinge_plate_holes,
    make_horizontal_board_edge_holes,
    make_shelf_joint_holes,
    make_shelf_side_holes,
    make_slide_runner_holes,
    make_stretcher_joint_holes,
    make_vertical_divider_joint_holes,
)

__all__ = [
    "FaceType",
    "MachiningOp",
    "OpType",
    "make_back_panel_groove",
    "make_cabinet_joint_holes",
    "make_drawer_box_joint_holes",
    "make_hinge_cup_holes",
    "make_hinge_plate_holes",
    "make_horizontal_board_edge_holes",
    "make_shelf_joint_holes",
    "make_shelf_side_holes",
    "make_slide_runner_holes",
    "make_stretcher_joint_holes",
    "make_vertical_divider_joint_holes",
]
