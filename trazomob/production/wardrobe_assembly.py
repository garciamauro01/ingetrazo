# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Relatório de montagem **por vão** para armários contínuos.

Um armário contínuo é montado vão a vão: cada vão tem largura própria, uma
frente (porta de correr, portas de giro ou aberto) e uma pilha de zonas
(gavetas, cabideiro, prateleiras, sapateira). Este módulo lê o ``WardrobeSpec``
e monta um relatório estruturado — largura, zonas, ferragens e usinagens — que
vira um HTML pronto para a bancada, reaproveitando o estilo de
:mod:`production.assembly_manual`.
"""
from __future__ import annotations

from typing import Any

from ..domain.hardware import HardwareItem, consolidate_hardware
from ..domain.wardrobe import WardrobeSpec
from ..domain.wardrobe_machining import (
    wardrobe_hardware,
    wardrobe_machining,
    zone_bands,
)
from ..domain.wardrobe_rules import auto_door_count, run_layout_mm

_ZONE_LABELS = {
    "hanging": "Cabideiro",
    "shelves": "Prateleiras",
    "drawers": "Gavetas",
    "shoe": "Sapateira",
    "empty": "Vazio",
}

_FRONT_LABELS = {
    "sliding": "Porta de correr",
    "hinged": "Portas de giro",
    "none": "Aberto",
}


def _front_label(front: str) -> str:
    return _FRONT_LABELS.get(str(front or "").lower(), str(front or "—"))


def _front_detail(spec: WardrobeSpec, bay_index: int, width_mm: float) -> str:
    bay = spec.bays[bay_index]
    front = str(bay.front or "none").lower()
    if front == "none":
        front = str(spec.fronts or "none").lower()
    if front == "hinged":
        return f"{_front_label(front)} ({auto_door_count(width_mm)} un.)"
    if front == "sliding":
        return _front_label(front)
    return _front_label("none")


def _zone_description(zone: Any, width_mm: float, height_mm: float) -> str:
    kind = str(getattr(zone, "kind", "") or "").lower()
    label = _ZONE_LABELS.get(kind, kind.title() or "—")
    if kind == "drawers" and zone.drawers:
        label += f" ({int(zone.drawers)} un.)"
    elif kind in ("shelves", "shoe") and zone.shelves:
        label += f" ({int(zone.shelves)} un.)"
    extras = []
    if getattr(zone, "led", False):
        extras.append("LED")
    if getattr(zone, "mirror", False):
        extras.append("espelho")
    if extras:
        label += " + " + " + ".join(extras)
    return f"{label} · {height_mm:.0f} mm"


def bay_assembly(spec: WardrobeSpec) -> list[dict[str, Any]]:
    """Estrutura de montagem de cada vão, de baixo para cima."""
    layout = run_layout_mm(spec)
    widths = layout["widths"]
    bands = zone_bands(spec)
    hardware = wardrobe_hardware(spec)
    machining = wardrobe_machining(spec)

    hw_by_bay: dict[Any, list[HardwareItem]] = {}
    for item in hardware:
        bay_index = (item.posicao or {}).get("bay")
        hw_by_bay.setdefault(bay_index, []).append(item)
    consolidated = {
        bay: [
            {"key": code, **data}
            for code, data in consolidate_hardware([(bay, items)]).items()
        ]
        for bay, items in hw_by_bay.items()
    }

    sections: list[dict[str, Any]] = []
    for bay_index, bay in enumerate(spec.bays):
        width = float(widths[bay_index]) if bay_index < len(widths) else 0.0
        bays_bands = [band for band in bands if band.bay == bay_index]
        zones = []
        for band in bays_bands:
            zone = bay.interior[band.zone_index]
            zones.append({
                "index": band.zone_index,
                "kind": band.kind,
                "z0_mm": band.z0_mm,
                "z1_mm": band.z1_mm,
                "height_mm": band.z1_mm - band.z0_mm,
                "label": _zone_description(zone, width, band.z1_mm - band.z0_mm),
            })
        ops = machining.get(f"bay_{bay_index}", [])
        sections.append({
            "bay": bay_index,
            "width_mm": width,
            "top_zone_mm": float(bay.top_zone_mm),
            "front": _front_detail(spec, bay_index, width),
            "zones": zones,
            "hardware": consolidated.get(bay_index, []),
            "machining_count": len(ops),
            "machining_descriptions": [op.descricao for op in ops],
        })
    return sections


def _hardware_rows(items: list[dict[str, Any]]) -> str:
    rows = ""
    for item in items:
        rows += f"""
        <tr>
            <td><b>{item.get('nome', '')}</b></td>
            <td style="text-align: center;"><b>{item.get('quantidade', 0)}</b></td>
            <td style="text-align: center; text-transform: capitalize;">{item.get('tipo', '')}</td>
        </tr>
        """
    return rows


def generate_wardrobe_assembly_html(
    spec: WardrobeSpec,
    project_name: str = "Projeto TrazoMob",
) -> str:
    """HTML por vão com zonas, ferragens e resumo de usinagens."""
    sections = bay_assembly(spec)
    total_hw = sum(
        int(item.get("quantidade", 0))
        for section in sections
        for item in section["hardware"]
    )
    total_ops = sum(section["machining_count"] for section in sections)

    bay_blocks = ""
    for section in sections:
        zone_rows = "".join(
            f"""<tr>
                <td style="text-align: center;">{zone['index'] + 1}</td>
                <td><b>{zone['kind'].title()}</b></td>
                <td>{zone['label']}</td>
                <td style="text-align: right;">{zone['z0_mm']:.0f} – {zone['z1_mm']:.0f}</td>
            </tr>""" for zone in section["zones"]
        ) or """<tr><td colspan="4" style="text-align:center;color:#94A3B8;">Vão sem zonas internas</td></tr>"""

        hw_rows = _hardware_rows(section["hardware"])
        hw_block = f"""
        <div style="padding: 8px 14px; background: #FFF7ED; border-top: 1px solid #FDBA74;">
            <div style="font-weight: bold; color: #92400E; font-size: 12px; margin-bottom: 4px;">🔧 Ferragens deste vão</div>
            <table style="width: 100%; font-size: 11px; margin: 0;">
                <thead><tr style="background: #FEF3C7;">
                    <th style="padding: 4px 6px;">Item</th>
                    <th style="text-align: center; padding: 4px 6px;">Qtd</th>
                    <th style="text-align: center; padding: 4px 6px;">Tipo</th>
                </tr></thead>
                <tbody>{hw_rows}</tbody>
            </table>
        </div>
        """ if section["hardware"] else ""

        bay_blocks += f"""
        <div style="margin-bottom: 26px; border: 1px solid #E2E8F0; border-radius: 8px; overflow: hidden;">
            <div style="background: #F8FAFC; padding: 10px 14px; border-bottom: 1px solid #E2E8F0;">
                <div style="font-weight: bold; color: #0F172A;">Vão {section['bay'] + 1}</div>
                <div style="font-size: 12px; color: #64748B;">
                    📏 Largura: <b>{section['width_mm']:.0f} mm</b> &nbsp;|&nbsp;
                    🚪 Frente: <b>{section['front']}</b> &nbsp;|&nbsp;
                    🗄️ Maleiro: <b>{section['top_zone_mm']:.0f} mm</b> &nbsp;|&nbsp;
                    🧩 {len(section['zones'])} zona(s) &nbsp;|&nbsp;
                    🔩 {section['machining_count']} usinagem(ns)
                </div>
            </div>
            <table style="width: 100%; font-size: 12px; margin: 0;">
                <thead>
                    <tr style="background: #F1F5F9;">
                        <th style="text-align: center; padding: 6px 8px;">#</th>
                        <th style="padding: 6px 8px;">Zona</th>
                        <th style="padding: 6px 8px;">Conteúdo</th>
                        <th style="text-align: right; padding: 6px 8px;">Altura (mm)</th>
                    </tr>
                </thead>
                <tbody>{zone_rows}</tbody>
            </table>
            {hw_block}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Montagem por Vão — {project_name}</title>
<style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 30px; color: #1E293B; background: #FFF; }}
    h1 {{ color: #0F172A; margin-bottom: 4px; font-size: 24px; }}
    .subtitle {{ color: #64748B; font-size: 13px; margin-bottom: 24px; }}
    .cards-row {{ display: flex; gap: 16px; margin-bottom: 24px; }}
    .card {{ flex: 1; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 14px; }}
    .card-title {{ font-size: 11px; font-weight: bold; color: #64748B; text-transform: uppercase; margin-bottom: 6px; }}
    .card-val {{ font-size: 20px; font-weight: bold; color: #0284C7; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 12px; }}
    th {{ background: #F1F5F9; color: #334155; font-weight: bold; text-align: left; padding: 8px 10px; border-bottom: 2px solid #CBD5E1; }}
    td {{ padding: 7px 10px; border-bottom: 1px solid #E2E8F0; }}
    .section-title {{ font-size: 15px; font-weight: bold; color: #0F172A; margin: 20px 0 8px 0; border-left: 4px solid #0284C7; padding-left: 8px; }}
    .footer {{ font-size: 11px; color: #94A3B8; text-align: center; margin-top: 40px; border-top: 1px solid #E2E8F0; padding-top: 12px; }}
    @media print {{ body {{ margin: 0; padding: 20px; }} }}
</style>
</head>
<body>
    <h1>🧩 Montagem por Vão</h1>
    <div class="subtitle">Projeto: <b>{project_name}</b> | Armário contínuo | Sistema IngeTrazo / TrazoMob</div>

    <div class="cards-row">
        <div class="card">
            <div class="card-title">Vãos</div>
            <div class="card-val">{len(sections)}</div>
        </div>
        <div class="card">
            <div class="card-title">Largura total</div>
            <div class="card-val">{float(spec.width_mm):.0f} mm</div>
        </div>
        <div class="card">
            <div class="card-title">Ferragens</div>
            <div class="card-val">{total_hw} un.</div>
        </div>
        <div class="card">
            <div class="card-title">Usinagens</div>
            <div class="card-val">{total_ops}</div>
        </div>
    </div>

    <div class="section-title">📦 Sequência de montagem</div>
    {bay_blocks}

    <div class="footer">
        Relatório de montagem por vão gerado automaticamente pelo TrazoMob — IngeTrazo.
        Monte da esquerda para a direita e confira as usinagens antes de fechar a caixa.
    </div>
</body>
</html>"""


def save_wardrobe_assembly_html(
    spec: WardrobeSpec,
    filepath: str,
    project_name: str = "Projeto TrazoMob",
) -> bool:
    """Grava o relatório em ``filepath``. Retorna True se salvou."""
    try:
        html = generate_wardrobe_assembly_html(spec, project_name=project_name)
        with open(filepath, "w", encoding="utf-8") as handle:
            handle.write(html)
        return True
    except OSError:
        return False


def spec_from_group(group: Any) -> WardrobeSpec | None:
    """Lê o ``WardrobeSpec`` armazenado num grupo ``armario_continuo``."""
    ext = getattr(group, "ext", None)
    if not isinstance(ext, dict):
        return None
    module = ext.get("trazomob_module")
    if not isinstance(module, dict):
        return None
    stored = module.get("wardrobe") or module.get("wardrobe_spec")
    if isinstance(stored, dict) and stored.get("bays"):
        return WardrobeSpec.from_dict(stored)
    return None
