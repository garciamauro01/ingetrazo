import pytest
from trazomob.builders.cabinet import CabinetBuilder


def _limites(group):
    xs, ys, zs = [], [], []

    def walk(node):
        mesh = getattr(node, "mesh", None)
        if mesh and getattr(mesh, "vertices", None):
            for v in mesh.vertices:
                p = v.position
                xs.append(float(p.x()) * 1000.0)
                ys.append(float(p.y()) * 1000.0)
                zs.append(float(p.z()) * 1000.0)
        for child in getattr(node, "children", []):
            walk(child)

    walk(group)
    assert xs, "grupo sem geometria"
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def test_alternar_opcao_montagem_mantem_dimensoes_e_alinhamentos():
    """Garante que alternar entre Opção A e Opção B preserva as dimensões globais sem deformar."""
    base_params = {
        "tipo": "peca_gaveteiro_avulso",
        "largura": 500.0,
        "altura": 900.0,
        "profundidade": 550.0,
        "rodape": 80.0,
        "espessura": 15.0,
        "opcao": "B",
        "larg_travessa_mm": 60.0,
        "offset": (0.0, 0.0, 0.0),
    }

    # 1. Constrói com Opção B
    mod_b = CabinetBuilder.build_module_group(dict(base_params))
    tampo_b = next(p for p in mod_b.children if "Tampo" in p.name)
    lat_esq_b = next(p for p in mod_b.children if "Lateral Esquerda" in p.name)
    frente_b = next(p for p in mod_b.children if "Gaveta - Frente 1" in p.name)

    lim_t_b = _limites(tampo_b)
    lim_lat_b = _limites(lat_esq_b)
    lim_f_b = _limites(frente_b)

    # 2. Constrói com Opção A
    params_a = dict(base_params, opcao="A")
    mod_a = CabinetBuilder.build_module_group(params_a)
    tampo_a = next(p for p in mod_a.children if "Tampo" in p.name)
    lat_esq_a = next(p for p in mod_a.children if "Lateral Esquerda" in p.name)
    frente_a = next(p for p in mod_a.children if "Gaveta - Frente 1" in p.name)

    lim_t_a = _limites(tampo_a)
    lim_lat_a = _limites(lat_esq_a)
    lim_f_a = _limites(frente_a)

    # Ambas as opções devem manter o tampo com a largura nominal de 500mm (sem abas sobressalentes)
    assert abs((lim_t_b[1] - lim_t_b[0]) - 500.0) < 0.1
    assert abs((lim_t_a[1] - lim_t_a[0]) - 500.0) < 0.1

    # Ambas as opções iniciam as laterais exatamente na altura do rodapé (Z = 80mm)
    assert abs(lim_lat_b[4] - 80.0) < 0.1
    assert abs(lim_lat_a[4] - 80.0) < 0.1

    # Frentes não têm geometria de puxador sobreposto
    assert frente_a.ext.get("trazomob", {}).get("puxador") == "sem_puxador"
    assert frente_b.ext.get("trazomob", {}).get("puxador") == "sem_puxador"

