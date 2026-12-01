import pytest
from trazomob.builders.parts import CustomPartsBuilder


def test_gaveteiro_avulso_equal_height_drawers():
    num_gav = 3
    pieces = CustomPartsBuilder.build_gaveteiro_avulso(
        largura_mm=600.0,
        altura_mm=900.0,
        profundidade_mm=550.0,
        num_gavetas=num_gav,
        opcao="B",
        larg_travessa_mm=50.0,
        esp_mm=15.0,
        rodape_mm=80.0,
    )
    # Frentes de gavetas legítimas (excluindo travessas com "frente" no nome e contra-frentes)
    frentes = [p for p in pieces if "gaveta - frente" in p.name.lower()]
    assert len(frentes) == num_gav
    alturas = [round(float(f.ext["trazomob"]["largura"]), 1) for f in frentes]
    # Todas as alturas de frentes devem ser rigorosamente iguais
    assert len(set(alturas)) == 1
    # Verifica que o padrão é sem_puxador (sem ferragem sobreposta)
    for f in frentes:
        assert f.ext["trazomob"]["puxador"] == "sem_puxador"


def test_gaveteiro_avulso_rodape_zero():
    pieces = CustomPartsBuilder.build_gaveteiro_avulso(
        largura_mm=500.0,
        altura_mm=850.0,
        profundidade_mm=500.0,
        num_gavetas=4,
        opcao="B",
        larg_travessa_mm=60.0,
        esp_mm=15.0,
        rodape_mm=0.0,
    )
    # Lateral deve começar em z=0
    lats = [p for p in pieces if "lateral" in p.name.lower()]
    assert len(lats) == 2
    for lat in lats:
        # A altura da lateral quando rodape=0 é A - E = 850 - 15 = 835mm
        assert float(lat.ext["trazomob"]["comprimento"]) == 835.0


def test_gaveteiro_avulso_afastamento_opcao_a_e_b():
    # Opção A: engrosso com 2 travessas (1 interna, 1 externa): afastador = esp_travessa = 15mm
    pieces_a = CustomPartsBuilder.build_gaveteiro_avulso(
        largura_mm=500.0,
        altura_mm=900.0,
        profundidade_mm=550.0,
        num_gavetas=4,
        opcao="A",
        esp_mm=15.0,
        esp_travessa_mm=15.0,
        larg_travessa_mm=60.0,
    )
    tampo_a = [p for p in pieces_a if "tampo" in p.name.lower()][0]

    # Opção B: travessa perpendicular = larg_travessa
    pieces_b = CustomPartsBuilder.build_gaveteiro_avulso(
        largura_mm=500.0,
        altura_mm=900.0,
        profundidade_mm=550.0,
        num_gavetas=4,
        opcao="B",
        esp_mm=15.0,
        larg_travessa_mm=40.0,
    )
    tampo_b = [p for p in pieces_b if "tampo" in p.name.lower()][0]

    # Tampo na opção B cobre a largura L = 500 (dimensão largura da chapa)
    assert float(tampo_b.ext["trazomob"]["largura"]) == 500.0
    # E na opção A o tampo também cobre a largura L = 500 (sem abas sobressalentes)
    assert float(tampo_a.ext["trazomob"]["largura"]) == 500.0
