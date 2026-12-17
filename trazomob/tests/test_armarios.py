# SPDX-License-Identifier: GPL-3.0-or-later
from trazomob.builders.cabinet import CabinetBuilder


def _modulo(tipo, **overrides):
    params = {
        "tipo": tipo,
        "largura": 1600,
        "altura": 2200,
        "profundidade": 600,
        "material": "MDF Carvalho",
        "material_frentes": "MDF Grafite",
        "espessura_fita_frentes": 1.0,
    }
    params.update(overrides)
    mod = CabinetBuilder.build_module_group(params)
    assert mod is not None
    return mod


def test_roupeiro_correr_portas_herdam_material_e_fita_do_contexto():
    mod = _modulo("roupeiro_correr", num_vaos=3, num_portas=3, exibir_portas=True)
    portas = [c for c in mod.children if "Porta" in c.name]

    assert len(portas) == 3
    assert all(p.ext["trazomob"]["material"] == "MDF Grafite" for p in portas)
    assert all(p.ext["trazomob"]["espessura_fita"] == 1.0 for p in portas)


def test_armario_prateleiras_portas_herdam_material_e_fita_do_contexto():
    mod = _modulo("armario_prateleiras", num_portas=2, num_prateleiras=3)
    portas = [c for c in mod.children if "Porta" in c.name]
    prateleiras = [c for c in mod.children if "Prateleira" in c.name]

    assert len(portas) == 2
    assert all(p.ext["trazomob"]["material"] == "MDF Grafite" for p in portas)
    assert all(p.ext["trazomob"]["espessura_fita"] == 1.0 for p in portas)

    # Estrutura continua no material da caixa
    assert prateleiras
    assert all(p.ext["trazomob"]["material"] == "MDF Carvalho" for p in prateleiras)


def test_roupeiro_cabideiro_portas_herdam_material_e_fita_do_contexto():
    mod = _modulo("roupeiro", num_portas=2)
    portas = [c for c in mod.children if "Porta" in c.name]

    assert len(portas) == 2
    assert all(p.ext["trazomob"]["material"] == "MDF Grafite" for p in portas)
    assert all(p.ext["trazomob"]["espessura_fita"] == 1.0 for p in portas)


def test_armario_divisoria_estrutura_usa_material_da_caixa_na_fita():
    mod = _modulo("armario_2p_divisao")
    divisoria = next(c for c in mod.children if "Divisória Central" in c.name)
    meta = divisoria.ext["trazomob"]

    assert meta["material"] == "MDF Carvalho"
    assert meta["material_fita"] == "MDF Carvalho"


def test_armario_maleiro_tamponado_respeita_material_de_tamponamento():
    mod = _modulo(
        "armario_maleiro_tamponado",
        material_tamponamento="MDF Grafite",
    )
    tamponamentos = [c for c in mod.children if "Tamponamento Lateral" in c.name]

    assert len(tamponamentos) == 2
    assert all(t.ext["trazomob"]["material"] == "MDF Grafite" for t in tamponamentos)


def test_armario_maleiro_tamponado_num_caixas_e_modo_de_caixaria():
    # Compat: tipo legado migra para o motor único (armário contínuo). A decisão
    # de junção (compartilhada/própria) é do usuário no spec; aqui validamos que
    # o legado ainda constrói e respeita a escolha de caixaria.
    isoladas = _modulo(
        "armario_maleiro_tamponado",
        num_caixas=3,
        modo_caixaria="isoladas",
    )
    nomes_i = [c.name for c in isoladas.children]
    assert not any("Divisória Compartilhada" in n or "Divisoria Compartilhada" in n for n in nomes_i)

    unica = _modulo(
        "armario_maleiro_tamponado",
        num_caixas=3,
        modo_caixaria="unica",
    )
    nomes = [c.name for c in unica.children]
    assert sum(("Divisória Compartilhada" in n or "Divisoria Compartilhada" in n) for n in nomes) == 2


def test_armario_maleiro_tamponado_respeita_minimo_e_aceita_muitas_caixas():
    # Compat: motor único (armário contínuo). Mantém mínimo de 2 vãos e aceita muitos.
    for solicitado, esperado in ((1, 2), (9, 9)):
        mod = _modulo("armario_maleiro_tamponado", num_caixas=solicitado)
        nomes = [c.name for c in mod.children]
        # base contínua única + divisórias de maleiro por vão
        maleiro = [n for n in nomes if "Divisória Maleiro Vão" in n or "Divisoria Maleiro Vao" in n or "Divisória Maleiro V�o" in n]
        assert len(maleiro) >= esperado

