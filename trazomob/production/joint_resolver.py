# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Compatibilidade: a lógica de juntas agora vive em ``domain.joint_resolver``.

A classe aqui injeta o renderizador de furações da camada ``builders`` para que
chamadores antigos continuem tendo as malhas atualizadas automaticamente.
Builders importam a implementação de domínio diretamente e fornecem o próprio
renderizador, sem depender de ``production/``.
"""
from __future__ import annotations

from typing import Any

from core.group import Group

from ..domain.joint_resolver import JointResolver as _DomainJointResolver
from ..domain.joint_resolver import get_piece_bounds, get_piece_operations


def _default_render_ops(mesh, origin, size, operacoes, piece_name: str = "") -> None:
    from ..builders.machining_mesh import _render_machining_holes_in_mesh

    _render_machining_holes_in_mesh(mesh, origin, size, operacoes, piece_name=piece_name)


class JointResolver(_DomainJointResolver):
    """Implementação de domínio com renderização de malha preservada por padrão."""

    @classmethod
    def resolve_module_joints(cls, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("render_ops", _default_render_ops)
        super().resolve_module_joints(*args, **kwargs)

    @classmethod
    def apply_pending_machining_to_meshes(
        cls,
        pieces: list[Group],
        render_ops: Any | None = None,
    ) -> None:
        super().apply_pending_machining_to_meshes(
            pieces, render_ops or _default_render_ops)


__all__ = ["JointResolver", "get_piece_bounds", "get_piece_operations"]
