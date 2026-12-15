# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Continuous wardrobe run built from a :class:`WardrobeSpec`.

Unlike ``build_armario_maleiro_tamponado`` — which produces independent boxes
side by side, each carrying its own side panels — this builder treats the run
as one continuous carcass. Internal boundaries become a single shared panel
(or two only when the user explicitly asks for ``side_panel="own"``), so the
cut list stops counting the same divider twice.

The builder is a mixin used by ``CabinetBuilder``. It reuses the internal-parts
machinery from ``WardrobesSlidingMixin`` so drawers, rods and shelves keep the
same geometry as the rest of the plugin.
"""
from __future__ import annotations

import math
from typing import Any

from core.group import Group

from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_machining import wardrobe_machining
from ..domain.wardrobe_rules import auto_door_count
from ..domain.wardrobe_templates import MAX_BOARD_LENGTH_MM
from .cabinet_caixa import CaixaMixin
from .chapa_spec import ModuloMaterialContext
from .parts import CustomPartsBuilder
from .wardrobes import _chapa
from .wardrobes_sliding import WardrobesSlidingMixin

DEFAULT_PASSO_VAO_MM = 650.0


def _as_spec(spec: Any) -> WardrobeSpec:
    if isinstance(spec, WardrobeSpec):
        return spec
    if isinstance(spec, dict):
        return WardrobeSpec.from_dict(spec)
    raise TypeError(f"Unsupported wardrobe spec: {type(spec)!r}")


def wardrobe_run_layout(spec: Any, divider_mm: float | None = None) -> dict[str, Any]:
    """Pure layout of a run: widths, boundaries and bay origins (metres).

    Exposed separately from the 3D builder so tests and the future composer can
    validate the composition without creating meshes. ``divider_mm`` is the
    carcass thickness used for internal shared panels; it defaults to the
    cladding thickness. The millimetre maths lives in
    :func:`domain.wardrobe_rules.run_layout_mm` and is shared with the divider
    drag handles.
    """
    from ..domain.wardrobe_rules import run_layout_mm

    layout = run_layout_mm(_as_spec(spec), divider_mm)
    return {
        "usable": layout["usable"] / 1000.0,
        "x_start": layout["x_start"] / 1000.0,
        "widths": [value / 1000.0 for value in layout["widths"]],
        "gaps": [value / 1000.0 for value in layout["gaps"]],
        "origins": [value / 1000.0 for value in layout["origins"]],
        "roles": layout["roles"],
        "total": layout["total"] / 1000.0,
    }


class WardrobeRunMixin:
    """Builds a continuous wardrobe group from a ``WardrobeSpec``."""

    @classmethod
    def build_wardrobe_run(
        cls,
        spec: Any,
        *,
        esp_mm: float = 15.0,
        rodape_mm: float | None = None,
        recuo_rodape_mm: float = 30.0,
        passo_vao_mm: float = DEFAULT_PASSO_VAO_MM,
        material: str = "MDF Branco TX 15mm",
        material_frentes: str | None = None,
        material_tamponamento: str | None = None,
        tipo_fundo: str = "rasgo",
        esp_fundo_mm: float = 6.0,
        recuo_fundo_mm: float = 10.0,
        offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat_ctx: ModuloMaterialContext | None = None,
        ocultar_portas: bool = False,
        puxador_tipo: str = "perfil",
        puxador_cor: str = "preto",
        puxador_pos: str = "padrao",
        perfil_modelo: str = "gola",
        **_unused: Any,
    ) -> list[Group]:
        """Generate the 3D pieces of one continuous wardrobe run."""
        wardrobe = _as_spec(spec)
        ox, oy, oz = offset
        L = max(0.10, float(wardrobe.width_mm) / 1000.0)
        A = max(0.10, float(wardrobe.height_mm) / 1000.0)
        P = max(0.05, float(wardrobe.depth_mm) / 1000.0)
        E = max(0.001, float(esp_mm) / 1000.0)
        E_tamp = max(0.001, float(wardrobe.side_panel_mm) / 1000.0)
        R = max(0.0, float(
            wardrobe.plinth_mm if rodape_mm is None else rodape_mm) / 1000.0)
        recuo_correr = max(0.0, float(wardrobe.door_clearance_mm) / 1000.0)
        mat_tamp = material_tamponamento or material
        cor = cls.get_material_color(material)
        cor_tamp = cls.get_material_color(mat_tamp)

        groups: list[Group] = []

        layout = wardrobe_run_layout(wardrobe, divider_mm=esp_mm)
        usable = max(0.1, layout["usable"])
        x_start = ox + layout["x_start"]
        widths: list[float] = list(layout["widths"])
        origins = [ox + origin for origin in layout["origins"]]
        roles: dict[str, str] = layout["roles"]

        zone_ops = wardrobe_machining(wardrobe)

        # 1. Outer side cladding (also the structural sides of the run).
        # Left panel inner face is +X ("direita"); right panel inner face is -X ("esquerda").
        left_ops = [op.to_dict() for op in zone_ops.get("bay_0", [])
                    if op.face == "direita"]
        right_ops = [op.to_dict() for op in zone_ops.get(f"bay_{len(widths) - 1}", [])
                     if op.face == "esquerda"]
        groups.append(_chapa(
            "Armário - Tamponamento Lateral Esquerdo",
            (ox, oy, oz),
            (E_tamp, P, A),
            mat_tamp,
            fita_c1=True, fita_c2=True, fita_l1=True, fita_l2=True,
            color=cor_tamp,
            operacoes=left_ops or None,
        ))
        groups.append(_chapa(
            "Armário - Tamponamento Lateral Direito",
            (ox + L - E_tamp, oy, oz),
            (E_tamp, P, A),
            mat_tamp,
            fita_c1=True, fita_c2=True, fita_l1=True, fita_l2=True,
            color=cor_tamp,
            operacoes=right_ops or None,
        ))

        # 2. Segmented closed plinth (never longer than one sheet).
        if R > 0.02:
            max_seg = min(usable, MAX_BOARD_LENGTH_MM / 1000.0)
            n_seg = max(1, math.ceil(usable / max_seg - 1e-9))
            seg = usable / n_seg
            for s in range(n_seg):
                groups.extend(CustomPartsBuilder.build_rodape_fechado(
                    largura_mm=seg * 1000.0,
                    altura_mm=R * 1000.0,
                    prof_mm=P * 1000.0,
                    esp_mm=esp_mm,
                    larg_travessa_topo_mm=70.0,
                    recuo_frontal_mm=recuo_rodape_mm,
                    material=material,
                    offset=(x_start + s * seg, oy, oz),
                ))
        else:
            n_seg, seg = 1, usable

        part = (lambda s: f" (Parte {s + 1}/{n_seg})") if n_seg > 1 else (lambda s: "")
        larg_trav_acab = min(0.070, P * 0.3)
        for s in range(n_seg):
            groups.append(_chapa(
                "Armário - Travessa Deitada Inferior Frontal" + part(s),
                (x_start + s * seg, oy, oz + R),
                (seg, larg_trav_acab, E),
                material, fita_c1=True, color=cor,
            ))
            groups.append(_chapa(
                "Armário - Travessa Deitada Inferior Traseira" + part(s),
                (x_start + s * seg, oy + P - larg_trav_acab, oz + R),
                (seg, larg_trav_acab, E),
                material, color=cor,
            ))
        larg_trav_sup = max(0.100, larg_trav_acab)
        for s in range(n_seg):
            groups.append(_chapa(
                "Armário - Travessa Deitada Superior Frontal" + part(s),
                (x_start + s * seg, oy, oz + A - E),
                (seg, larg_trav_sup, E),
                material, fita_c1=True, color=cor,
            ))

        # 3. Carcass box: continuous base and top, shared vertical dividers.
        alt_caixaria = max(0.2, A - R - 2.0 * E)
        prof_caixaria = max(0.1, P - recuo_correr)
        y_caixaria = oy + recuo_correr
        z_caixaria = oz + R + E
        prof_util = prof_caixaria - CaixaMixin._calc_desconto_traseiro_fundo(
            tipo_fundo, esp_fundo_mm, recuo_fundo_mm)
        alt_interna = max(0.05, alt_caixaria - 2.0 * E)

        groups.append(_chapa(
            "Armário - Base Inferior Contínua",
            (x_start, y_caixaria, z_caixaria),
            (usable, prof_caixaria, E),
            material, fita_c1=True, color=cor,
        ))
        groups.append(_chapa(
            "Armário - Topo Superior Contínuo",
            (x_start, y_caixaria, z_caixaria + alt_caixaria - E),
            (usable, prof_caixaria, E),
            material, fita_c1=True, color=cor,
        ))

        zone_ops = wardrobe_machining(wardrobe)

        for index in range(len(widths) - 1):
            boundary_x = origins[index] + widths[index]
            if roles.get(f"divider_{index}") == "shared":
                # Bay on the left uses the divider's -X face ("esquerda");
                # bay on the right uses the divider's +X face ("direita").
                ops = [op.to_dict() for op in zone_ops.get(f"bay_{index}", [])
                       if op.face == "esquerda"]
                ops.extend(op.to_dict() for op in zone_ops.get(f"bay_{index + 1}", [])
                           if op.face == "direita")
                groups.append(_chapa(
                    f"Armário - Divisória Compartilhada {index + 1}",
                    (boundary_x, y_caixaria, z_caixaria + E),
                    (E, prof_util, alt_interna),
                    material, fita_c1=True, color=cor,
                    operacoes=ops or None,
                ))
            elif roles.get(f"divider_{index}") == "own":
                for side, face, bay_index in (
                    ("A", "esquerda", index),
                    ("B", "direita", index + 1),
                ):
                    ops = [op.to_dict() for op in zone_ops.get(f"bay_{bay_index}", [])
                           if op.face == face]
                    groups.append(_chapa(
                        f"Armário - Divisória {index + 1}{side}",
                        (boundary_x + (0.0 if side == "A" else E),
                         y_caixaria, z_caixaria + E),
                        (E, prof_util, alt_interna),
                        material, fita_c1=True, color=cor,
                        operacoes=ops or None,
                    ))

        # 4. One continuous back panel for the whole run.
        fundo = CaixaMixin.build_fundo_board(
            prefixo="Armário",
            largura_interna_m=usable,
            altura_interna_m=alt_interna,
            largura_total_m=usable,
            altura_total_caixa_m=alt_caixaria,
            prof_total_m=prof_caixaria,
            esp_lateral_m=E,
            origin_caixa=(x_start, y_caixaria, z_caixaria),
            z_interno_base_m=z_caixaria + E,
            material_fundo=material,
            tipo_fundo=tipo_fundo,
            esp_fundo_mm=esp_fundo_mm,
            recuo_fundo_mm=recuo_fundo_mm,
        )
        if fundo:
            groups.append(fundo)

        # 5. Top storage shelf and interior per bay.
        top_zone_mm = max(
            (bay.top_zone_mm for bay in wardrobe.bays), default=0.0)
        h_maleiro = min(
            alt_caixaria * 0.4,
            max(0.25, (top_zone_mm or 400.0) / 1000.0),
        )
        z_maleiro = z_caixaria + alt_caixaria - E - h_maleiro - E
        alt_inferior = max(0.05, z_maleiro - (z_caixaria + E))
        material_frente = material_frentes or material

        for index, bay in enumerate(wardrobe.bays):
            width = widths[index] if index < len(widths) else 0.0
            x_bay = origins[index] if index < len(origins) else x_start
            groups.append(_chapa(
                f"Armário - Divisória Maleiro Vão {index + 1}",
                (x_bay, y_caixaria, z_maleiro),
                (width, prof_util, E),
                material, fita_c1=True, color=cor,
            ))
            zones = [zone.to_legacy_zone() for zone in bay.interior]
            if not zones:
                continue
            groups.extend(WardrobesSlidingMixin._build_interior_vao_maleiro(
                prefixo=f"Armário - Vão {index + 1}",
                x_vao=x_bay,
                y_vao=y_caixaria,
                z_vao=z_caixaria + E,
                larg_vao_m=width,
                prof_vao_m=prof_util,
                alt_vao_m=alt_inferior,
                esp_mm=esp_mm,
                material=material,
                cor=cor,
                zonas=zones,
                mat_ctx=mat_ctx,
            ))

        # 6. Fronts.
        if not ocultar_portas:
            groups.extend(cls._build_run_fronts(
                wardrobe,
                widths=widths,
                origins=origins,
                x_start=x_start,
                y=oy,
                z=z_caixaria,
                height=alt_caixaria,
                depth=recuo_correr,
                material=material_frente,
                esp_mm=esp_mm,
                mat_ctx=mat_ctx,
                puxador_tipo=puxador_tipo,
                puxador_cor=puxador_cor,
                puxador_pos=puxador_pos,
                perfil_modelo=perfil_modelo,
            ))

        return groups

    @classmethod
    def _build_run_fronts(
        cls,
        wardrobe: WardrobeSpec,
        *,
        widths: list[float],
        origins: list[float],
        x_start: float,
        y: float,
        z: float,
        height: float,
        depth: float,
        material: str,
        esp_mm: float,
        mat_ctx: ModuloMaterialContext | None,
        puxador_tipo: str,
        puxador_cor: str,
        puxador_pos: str,
        perfil_modelo: str,
    ) -> list[Group]:
        front = str(wardrobe.fronts or "none").strip().lower()
        if front == "none":
            return []
        if front == "sliding":
            doors = int(wardrobe.door_count() or len(widths) or 1)
            return CustomPartsBuilder.build_portas_correr_avulsas(
                largura_mm=sum(widths) * 1000.0,
                altura_mm=height * 1000.0,
                prof_mm=depth * 1000.0,
                num_portas=max(1, min(4, doors)),
                esp_mm=esp_mm,
                material=material,
                offset=(x_start, y, z),
                puxador_tipo=puxador_tipo,
                puxador_cor=puxador_cor,
                puxador_pos=puxador_pos,
                perfil_modelo=perfil_modelo,
                mat_ctx=mat_ctx,
            )

        groups: list[Group] = []
        thickness = max(0.010, esp_mm / 1000.0)
        leaf_height = max(0.10, height - 0.004)
        for index, width in enumerate(widths):
            doors = auto_door_count(width * 1000.0)
            if doors <= 0:
                continue
            leaf = max(0.05, (width - 0.002 * doors) / doors)
            x_door = origins[index]
            for door_index in range(doors):
                name = f"Armário - Porta Vão {index + 1}.{door_index + 1}"
                origin = (x_door, y, z + 0.002)
                size = (leaf, thickness, leaf_height)
                builder = (
                    cls.build_porta_esquerda
                    if door_index % 2 == 0
                    else cls.build_porta_direita
                )
                groups.append(builder(
                    name,
                    origin,
                    size,
                    material,
                    is_upper=False,
                    ctx=mat_ctx,
                ))
                x_door += leaf + 0.002
        return groups
