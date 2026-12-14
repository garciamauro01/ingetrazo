# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Hardware data model for TrazoMob modules.

Provides:

* ``HardwareItem`` — a hardware item (hinge, track, drawer slide, handle,
  fastener, etc.) with stable code, type, name, quantity, and unit price.
* ``infer_module_hardware(params)`` — infers a module's hardware list from
  its parameters (number of doors, drawers, sliding doors, handle type,
  depth, etc.). This is the automatic source of truth.
* Serialization to/from dictionaries, stored in
  ``group.ext["trazomob_hardware"]`` to survive reopenings/edits.
* Count aggregation for reports and quotes, replacing the part-name
  heuristic previously used in ``production/pricing.py`` and
  ``production/report.py``.

Rule: new code reads/writes hardware through here. Reading ``group.ext``
directly or inferring hardware from part names yields inconsistent results
across cutlist, quote, and report.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

# Stable code -> (type, friendly name, default unit price in BRL/R$)
# Type controls report section: dobradica | trilho | corredica | puxador | fixacao | outro
HARDWARE_CATALOG: dict[str, dict[str, Any]] = {
    "dobradica_35mm": {
        "tipo": "dobradica",
        "nome": "Dobradiça 35mm (caneco)",
        "preco": 3.50,
    },
    "calco_dobradica": {
        "tipo": "dobradica",
        "nome": "Calço de Dobradiça",
        "preco": 1.20,
    },
    "trilho_correr": {
        "tipo": "trilho",
        "nome": "Trilho Superior para Porta de Correr",
        "preco": 28.00,
    },
    "roldana_correr": {
        "tipo": "trilho",
        "nome": "Roldana / Guias para Porta de Correr",
        "preco": 7.50,
    },
    "corredica_40": {
        "tipo": "corredica",
        "nome": "Corrediça Telescópica 400 mm",
        "preco": 18.00,
    },
    "corredica_50": {
        "tipo": "corredica",
        "nome": "Corrediça Telescópica 500 mm",
        "preco": 22.00,
    },
    "puxador_perfil": {
        "tipo": "puxador",
        "nome": "Puxador Perfil de Alumínio",
        "preco": 12.00,
    },
    "puxador_ponto": {
        "tipo": "puxador",
        "nome": "Puxador Ponto / Botão",
        "preco": 8.00,
    },
    "puxador_embutido": {
        "tipo": "puxador",
        "nome": "Puxador Embutido (Cava)",
        "preco": 15.00,
    },
    "minifix_kit": {
        "tipo": "fixacao",
        "nome": "Kit Minifix + Cavilha",
        "preco": 4.00,
    },
    "parafuso_confirmat": {
        "tipo": "fixacao",
        "nome": "Parafuso Confirmat",
        "preco": 0.60,
    },
    "pino_cavilha_8": {
        "tipo": "fixacao",
        "nome": "Pino / Cavilha Ø8 mm",
        "preco": 0.40,
    },
    "pes_nivelador": {
        "tipo": "outro",
        "nome": "Pé Nivelador",
        "preco": 5.00,
    },
    "kit_porta_tempero_aramado": {
        "tipo": "outro",
        "nome": "Kit Porta-Tempero Aramado Telescópico",
        "preco": 140.00,
    },
    "tubo_cabideiro": {
        "tipo": "outro",
        "nome": "Tubo Cabideiro / Varão Cromado",
        "preco": 24.00,
    },
}

# Maps handle type saved in parameters to the catalog key.
_PUXADOR_KEY: dict[str, str | None] = {
    "alca": "puxador_ponto",
    "perfil": "puxador_perfil",
    "cava": "puxador_embutido",
    "ponto": "puxador_ponto",
    "sem_puxador": None,
    "toque": None,
    "nenhum": None,
}

# Number of hinges per door by height (woodworking standard).
_DOBRA_POR_ALTURA: list[tuple[float, int]] = [
    (2100.0, 5),
    (1600.0, 4),
    (900.0, 3),
    (0.0, 2),
]


@dataclass
class HardwareItem:
    """A hardware item."""

    key: str
    tipo: str
    nome: str
    quantidade: int = 1
    preco_unitario: float = 0.0
    posicao: dict[str, Any] | None = None
    visivel_3d: bool = True

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["preco_unitario"] = round(float(self.preco_unitario or 0.0), 2)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HardwareItem:
        return cls(
            key=str(data.get("key", "")),
            tipo=str(data.get("tipo", "outro")),
            nome=str(data.get("nome", "")),
            quantidade=int(data.get("quantidade", 1) or 1),
            preco_unitario=float(data.get("preco_unitario", 0.0) or 0.0),
            posicao=data.get("posicao"),
            visivel_3d=bool(data.get("visivel_3d", True)),
        )


def _catalogo(key: str) -> dict[str, Any]:
    return HARDWARE_CATALOG.get(key, {"tipo": "outro", "nome": key, "preco": 0.0})


def _n_dobradicas(altura_mm: float) -> int:
    h = float(altura_mm or 0.0)
    for limite, n in _DOBRA_POR_ALTURA:
        if h >= limite:
            return n
    return 2


def infer_module_hardware(params: dict[str, Any]) -> list[HardwareItem]:
    """Infer hardware items for a module from saved parameters.

    Automatic inference rules:

    * **Hinged doors**: ``n`` hinges per door (based on height), a mounting plate
      for each hinge, and one handle per door (based on selected type).
    * **Drawers**: one pair of drawer slides per drawer (400 mm or 500 mm based on
      depth) and one handle per drawer front.
    * **Sliding doors**: one track and two rollers per door.
    * **Carcass joints**: cam lock + dowel kit (or Confirmat) based on the
      selected fastening device.
    * **Shelves**: support pins/dowels.
    * **Leveling foot**: for floor-standing modules (base cabinets, drawer banks, tall cabinets, etc.).
    """
    params = params or {}
    hw: list[HardwareItem] = []

    tipo = str(params.get("tipo", "") or "").lower()
    if tipo == "armario_continuo":
        stored = params.get("wardrobe") or params.get("wardrobe_spec")
        if isinstance(stored, dict) and stored.get("bays"):
            # Stacked zones cannot be described by the flat keys below, so the
            # run has its own per-bay/per-zone inference.
            from .wardrobe import WardrobeSpec
            from .wardrobe_machining import wardrobe_hardware

            return wardrobe_hardware(WardrobeSpec.from_dict(stored))

    num_portas = int(params.get("num_portas", 0) or 0)
    tipo = str(params.get("tipo", "") or "").lower()
    if tipo in ("balcao_duplo", "balcao_ilha"):
        # Bilateral island base cabinet has front and back doors
        num_portas_verso = int(params.get("num_portas_verso", num_portas) or num_portas)
        num_portas = num_portas + num_portas_verso
    num_gavetas = int(params.get("num_gavetas", 0) or 0)
    num_prateleiras = int(params.get("num_prateleiras", 0) or 0)
    altura_mm = float(params.get("altura", 720) or 720)
    profundidade_mm = float(params.get("profundidade", 550) or 550)
    pux_tipo = str(params.get("puxador_tipo", "alca") or "alca").lower()
    dispositivo = str(params.get("dispositivo_fixacao", "minifix_cavilha") or "minifix_cavilha").lower()
    tipo = str(params.get("tipo", "") or "").lower()
    is_correr = "correr" in tipo

    # balcao_forno without a drawer has no slides or drawer handle.
    if tipo == "balcao_forno" and not bool(params.get("tem_gaveta", True)):
        num_gavetas = 0

    # porta_tempero: single sliding front (deep-drawer style).
    # If tipo_estrutura_tempero == "aramado", replace loose slides with full wirework kit.
    tipo_estrutura_tempero = str(params.get("tipo_estrutura_tempero", "mdf") or "mdf").lower()
    if tipo == "porta_tempero":
        if tipo_estrutura_tempero == "aramado":
            # Wirework kit already includes integrated slides in the mechanism
            num_gavetas = 0
            cat_kit = _catalogo("kit_porta_tempero_aramado")
            hw.append(HardwareItem(
                "kit_porta_tempero_aramado", "outro", cat_kit["nome"], 1, float(cat_kit["preco"]),
                posicao={"onde": "interno_caixa"},
            ))
            # Handle for the sliding front
            pux_key = _PUXADOR_KEY.get(pux_tipo)
            if pux_key:
                catp = _catalogo(pux_key)
                hw.append(HardwareItem(
                    pux_key, "puxador", catp["nome"], 1, float(catp["preco"]),
                    posicao={"por": "frente_gaveta"},
                ))
        else:
            # 100% MDF uses 1 pair of telescopic drawer slides
            num_gavetas = 1

    # Actual door height: on base cabinets the door does not cover the toe kick or
    # the top recess of the vertical stretcher (when present).
    altura_porta_mm = altura_mm
    if "balcao" in tipo:
        rodape_hw = float(params.get("rodape", 0.0) or 0.0)
        recuo_topo_hw = (
            float(params.get("recuo_porta_topo_mm", 0.0) or 0.0)
            if params.get("travessa_frontal_em_pe") else 0.0
        )
        altura_porta_mm = max(
            50.0, altura_mm - rodape_hw - recuo_topo_hw - 6.0)

    # ── Hinged doors: hinges, mounting plates, and handles ──────────────────
    if num_portas > 0 and not is_correr:
        n_por_porta = _n_dobradicas(altura_porta_mm)
        total_dobra = n_por_porta * num_portas
        cat_dobra = _catalogo("dobradica_35mm")
        hw.append(HardwareItem(
            "dobradica_35mm", "dobradica", cat_dobra["nome"],
            total_dobra, float(cat_dobra["preco"]),
            posicao={"por_porta": n_por_porta, "portas": num_portas},
        ))
        cat_calco = _catalogo("calco_dobradica")
        hw.append(HardwareItem(
            "calco_dobradica", "dobradica", cat_calco["nome"],
            total_dobra, float(cat_calco["preco"]),
            posicao={"por_porta": n_por_porta, "portas": num_portas},
        ))
        pux_key = _PUXADOR_KEY.get(pux_tipo)
        if pux_key:
            cat = _catalogo(pux_key)
            hw.append(HardwareItem(
                pux_key, "puxador", cat["nome"], num_portas, float(cat["preco"]),
                posicao={"por": "porta"},
            ))

    # ── Carcass joints: cam lock / dowel / Confirmat ────────────────────────
    if "minifix" in dispositivo:
        cat = _catalogo("minifix_kit")
        hw.append(HardwareItem(
            "minifix_kit", "fixacao", cat["nome"], 8, float(cat["preco"]),
            posicao={"onde": "juncao_caixa"},
        ))
    if any(k in dispositivo for k in ("soberba", "confirmat", "parafuso")):
        cat = _catalogo("parafuso_confirmat")
        hw.append(HardwareItem(
            "parafuso_confirmat", "fixacao", cat["nome"], 16, float(cat["preco"]),
            posicao={"onde": "juncao_caixa"},
        ))
    if "cavilha" in dispositivo and "minifix" not in dispositivo:
        cat = _catalogo("pino_cavilha_8")
        hw.append(HardwareItem(
            "pino_cavilha_8", "fixacao", cat["nome"], 16, float(cat["preco"]),
            posicao={"onde": "juncao_caixa"},
        ))

    # ── Drawers: slides and handles ─────────────────────────────────────────
    if num_gavetas > 0:
        chave = "corredica_50" if profundidade_mm > 500 else "corredica_40"
        cat = _catalogo(chave)
        hw.append(HardwareItem(
            chave, "corredica", cat["nome"], num_gavetas, float(cat["preco"]),
            posicao={"por": "gaveta"},
        ))
        pux_key = _PUXADOR_KEY.get(pux_tipo)
        if pux_key:
            catp = _catalogo(pux_key)
            hw.append(HardwareItem(
                pux_key, "puxador", catp["nome"], num_gavetas, float(catp["preco"]),
                posicao={"por": "frente_gaveta"},
            ))

    # ── Sliding doors: tracks and rollers ──────────────────────────────────
    if is_correr and num_portas > 0:
        cat_t = _catalogo("trilho_correr")
        hw.append(HardwareItem(
            "trilho_correr", "trilho", cat_t["nome"], num_portas, float(cat_t["preco"]),
            posicao={"por": "porta_correr"},
        ))
        cat_r = _catalogo("roldana_correr")
        hw.append(HardwareItem(
            "roldana_correr", "trilho", cat_r["nome"], num_portas * 2, float(cat_r["preco"]),
            posicao={"por": "porta_correr", "n_roldanas": 2},
        ))

    # ── Shelves: support pins ────────────────────────────────────────────────
    if num_prateleiras > 0:
        # Each bay has its own shelf and each shelf uses 4 pins
        # (2 on each side/divider). Bay count follows the same rule as
        # build_balcao: structural minimum for 3+ doors and maximum n_portas - 1.
        from .module_geometry import MAX_DOORS, auto_divisoes_for_doors

        n_p = max(0, min(MAX_DOORS, num_portas))
        min_divisoes_hw = auto_divisoes_for_doors(n_p) if n_p >= 3 else 0
        if params.get("num_divisoes") is not None:
            solicitadas_hw = max(0, int(params.get("num_divisoes") or 0))
            max_divisoes_hw = max(0, n_p - 1) if n_p > 0 else solicitadas_hw
            num_divisoes_hw = max(
                min_divisoes_hw, min(solicitadas_hw, max_divisoes_hw))
        else:
            num_divisoes_hw = min_divisoes_hw
        num_vaos = num_divisoes_hw + 1
        cat = _catalogo("pino_cavilha_8")
        hw.append(HardwareItem(
            "pino_cavilha_8", "fixacao", cat["nome"],
            num_prateleiras * 4 * num_vaos, float(cat["preco"]),
            posicao={"por": "prateleira", "n_pinos": 4, "vaos": num_vaos},
        ))

    # ── Leveling foot: only if explicitly requested in parameters ──
    tem_pes = bool(params.get("tem_pes_nivelador", False))
    if tem_pes:
        cat = _catalogo("pes_nivelador")
        hw.append(HardwareItem(
            "pes_nivelador", "outro", cat["nome"], 4, float(cat["preco"]),
            posicao={"onde": "base"},
        ))

    return hw


def serialize_hardware(items: Iterable[HardwareItem]) -> list[dict[str, Any]]:
    """Convert an iterable of ``HardwareItem`` to serializable dictionaries."""
    return [it.to_dict() for it in items]


def deserialize_hardware(data: Any) -> list[HardwareItem]:
    """Recreate ``HardwareItem`` instances from serialized data (ext/JSON)."""
    if not isinstance(data, list):
        return []
    itens: list[HardwareItem] = []
    for d in data:
        if not isinstance(d, dict) or not d.get("key"):
            continue
        try:
            itens.append(HardwareItem.from_dict(d))
        except (TypeError, ValueError):
            continue
    return itens


def consolidate_hardware(
    entries: Iterable[tuple[Any, list[HardwareItem]]],
) -> dict[str, dict[str, Any]]:
    """Aggregate hardware across multiple modules into a single count.

    ``entries`` is an iterable of ``(module_key, [HardwareItem, ...])``. The
    module key avoids counting the same hardware twice when multiple parts from
    the same module appear in the cutlist.

    Returns ``{code: {"tipo", "nome", "quantidade", "preco_unitario", "total"}}``.
    """
    resultado: dict[str, dict[str, Any]] = {}
    for _chave_modulo, items in entries:
        for it in items:
            if it.quantidade <= 0:
                continue
            entrada = resultado.setdefault(
                it.key,
                {
                    "tipo": it.tipo,
                    "nome": it.nome,
                    "quantidade": 0,
                    "preco_unitario": float(it.preco_unitario or 0.0),
                    "total": 0.0,
                },
            )
            entrada["quantidade"] += int(it.quantidade)
            entrada["total"] = round(
                entrada["quantidade"] * float(entrada["preco_unitario"]), 2
            )
    return resultado


def hardware_total_preco(consolidado: dict[str, dict[str, Any]]) -> float:
    """Sum the total price of all consolidated hardware items."""
    return round(sum(float(e.get("total", 0.0)) for e in consolidado.values()), 2)
