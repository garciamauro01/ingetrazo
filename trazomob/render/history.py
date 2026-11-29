# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""Histórico dos renders do TrazoMob.

Cada render (ou preparação para o Blender) cria uma pasta com timestamp em
``<cache>/IngeTrazo/trazomob_renders`` contendo ``job.json``, o GLB, a imagem
quando houve render e o ``.blend`` da cena. Este módulo só lê esse histórico —
a escrita continua em ``render/engine.py``, que usa :func:`renders_root`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QStandardPaths

RENDER_NAME = "render_trazomob.png"
BLEND_NAME = "cena_marcenaria_trazomob.blend"


def renders_root() -> Path:
    """Pasta-mãe de todas as pastas de render, a mesma do engine."""
    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericCacheLocation)
    return Path(base) / "IngeTrazo" / "trazomob_renders"


@dataclass
class RenderEntry:
    """Uma renderização já pronta, lida do disco."""

    folder: Path
    image: Path | None = None
    blend: Path | None = None
    job: dict = field(default_factory=dict)

    @property
    def stamp(self) -> str:
        return self.folder.name


def list_renders() -> list[RenderEntry]:
    """Renderizações mais recentes primeiro. Pastas incompletas também
    aparecem: um prepare-only não tem imagem e um render cancelado pode não
    ter `.blend`."""
    root = renders_root()
    if not root.is_dir():
        return []
    out: list[RenderEntry] = []
    for folder in sorted((p for p in root.iterdir() if p.is_dir()),
                         key=lambda p: p.name, reverse=True):
        job: dict = {}
        job_path = folder / "job.json"
        if job_path.is_file():
            try:
                loaded = json.loads(job_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    job = loaded
            except (OSError, ValueError):
                pass
        image = folder / RENDER_NAME
        blend = folder / BLEND_NAME
        out.append(RenderEntry(
            folder=folder,
            image=image if image.is_file() else None,
            blend=blend if blend.is_file() else None,
            job=job,
        ))
    return out
