# Proposta — Construtor de Armários estilo Promob no TrazoMob

**Status:** proposta de arquitetura e produto
**Escopo:** marcenaria de armários/roupeiros/closets (não substitui o fluxo de cozinha)
**Base analisada:** `domain/`, `builders/`, `ui/`, `wall/`, `interaction/`, `production/` do TrazoMob

---

## 1. Resumo executivo

O TrazoMob hoje é excelente em **módulos isolados**: um balcão, um aéreo, uma torre, um roupeiro. O fluxo é "escolher um módulo no catálogo → configurar na sidebar → inserir no 3D → encostar no vizinho". Para cozinha isso funciona bem, porque a cozinha é naturalmente uma sequência de caixas independentes.

Armário de quarto é diferente. O usuário não pensa em "cinco caixas": ele pensa em **um armário contínuo**, com um vão total, subdivisões internas, prateleiras, cabideiros, gavetas, maleiro e portas de correr. Montar isso hoje com módulos independentes custa caro:

- cada módulo nasce com **duas laterais próprias**, gerando painéis duplicados no plano de corte quando encostados;
- o **auto-preenchimento** atual (`domain/auto_layout.py`) só distribui balcões/aéreos genéricos com portas de 400 mm — não conhece vão, zona, cabideiro nem maleiro;
- a edição é **um módulo por vez**, em 5 abas de sidebar, sem "aplicar a todos" nem vãos vinculados;
- o único armário realmente "contínuo" (`armario_maleiro_tamponado`) é um **caso especial** com 2–4 caixas e parâmetros fixos, não uma abstração reutilizável.

A proposta é promover o armário a **cidadão de primeira classe**: um objeto de projeto (o *run* de armário) que guarda uma **árvore paramétrica** — vãos → zonas → frentes/acessórios — e gera a geometria e a cutlist a partir dela. A edição passa a ser no armário inteiro, com o módulo continuando editável por baixo.

O ganho esperado não é "mais um construtor". É reduzir o tempo de um roupeiro completo de **dezenas de cliques e ajustes manuais** para **um fluxo de 5–6 passos**, com peças corretas no plano de corte desde o início.

---

## 2. O que já existe e deve ser reaproveitado

| Capacidade atual | Onde está | Como entra na proposta |
| --- | --- | --- |
| Catálogo paramétrico estático | `domain/catalog.py` | O armário vira uma categoria com *templates* de composição |
| Registry de builders | `builders/registry.py` | Novo builder registrado por tipo `wardrobe_run` |
| Peças internas por vão (prateleiras, gavetas, cabideiro) | `builders/internal_parts.py` | Vira o construtor de **zona** do armário |
| Vãos com passo máximo de 650 mm | `calcular_vaos_internos` / `planejar_vaos_maleiro` | Reutilizado para dividir vãos automaticamente |
| Zonas empilhadas por vão | `wardrobes_sliding._build_interior_vao_maleiro` (`zonas=`) | Base do modelo `ZoneSpec` |
| Portas de correr 1–4 folhas | `CustomPartsBuilder.build_portas_correr_avulsas` | Frente do armário |
| Chapas canônicas com papel e fita | `builders/chapa_spec.py` (`ChapaSpec`, `PapelChapa`) | Painéis compartilhados e cutlist sem duplicidade |
| Snap magnético e frame de encaixe | `interaction/magnetic_drag*.py`, `wall/selection.py` | Posicionamento do run na parede/vão |
| Assembly com undo | `domain/assembly.py` | Agrupamento opcional do run |
| Metadados versionados | `domain/schema.py` + `domain/param_mapper.py` | Persistência da árvore e migração |
| Cutlist / nesting / etiquetas / DXF | `production/` | Consome o run sem mudanças de formato |
| Meus Módulos | `domain/catalog.py` + `preferences.py` | Vira "Meus Armários" (composições salvas) |

Regra de ouro: **nada disso é reescrito**. O construtor novo é uma camada de composição por cima do que já produz geometria e peças.

---

## 3. Diagnóstico — onde o fluxo atual perde tempo

### 3.1 O modelo mental é "módulo", o produto é "armário"

Inserir um roupeiro de 2,40 m hoje significa inserir 3–4 módulos, alinhar, igualar profundidade/altura, e conviver com laterais duplicadas. O usuário faz o trabalho que o software deveria fazer.

### 3.2 Painéis duplicados entre módulos vizinhos

Cada `build_roupeiro_*`/`build_armario_*` cria suas próprias laterais e fundo. Ao encostar dois módulos, o plano de corte lista **duas laterais** onde deveria haver **uma divisória compartilhada**. Isso encarece o orçamento e confunde a produção.

### 3.3 Auto-preenchimento genérico

`plan_wall_fill` distribui portas de 400 mm e gaveteiros de 450 mm. Ele não pergunta "que armário é este?", não tem maleiro, não distribui vãos internos, não aplica portas de correr.

### 3.4 Edição fragmentada

A sidebar (`ui/sidebar_panel.py` + 5 controllers) edita **um módulo**. Não há:
- seleção de vários vãos;
- "aplicar o interior deste vão a todos";
- vãos espelhados/vinculados;
- uma visão de árvore do armário.

### 3.5 Sem biblioteca de composições

"Meus Módulos" salva a configuração de **um** módulo. Não existe salvar "Closet casal 3,20 m com 4 vãos, maleiro e correr" como um todo reutilizável.

### 3.6 Sem atalhos de teclado para o fluxo

Hoje o fluxo é mouse → ribbon → diálogo → sidebar. Para quem projeta dezenas de armários por semana, faltam comandos rápidos (adicionar vão, trocar conteúdo, aplicar portas).

### 3.7 Rebuild total a cada ajuste

Alterar uma prateleira reconstrói o módulo inteiro. Em armários grandes isso encarece a interação e desencoraja o ajuste fino.

### 3.8 O caso especial já aponta o caminho

`armario_maleiro_tamponado` já tem caixas, passo de vão, `interiores` por vão e `zonas`. A proposta é **generalizar exatamente esse modelo**, em vez de criar outro paralelo.

---

## 4. A proposta — `Wardrobe Composer`

### 4.1 Princípio

> **Uma árvore paramétrica é a fonte de verdade; a malha 3D é derivada.**

O armário (run) guarda apenas intenção de projeto: vãos, larguras, zonas, frentes, materiais e acessórios. O builder transforma isso em grupos 3D e em peças de cutlist. Editar é editar a árvore; reconstruir é derivar de novo — idealmente só o vão afetado.

### 4.2 Modelo de dados

Novo `domain/wardrobe.py` (nomes em inglês, conforme a convenção do projeto):

```python
@dataclass
class ZoneSpec:            # faixa horizontal dentro de um vão
    kind: str              # "shelves" | "drawers" | "hanging" | "shoe" | "empty"
    height_mm: float | None = None   # None = absorve o restante
    shelves: int = 0
    drawers: int = 0
    hanging: str = "single"          # "single" | "double"
    rod_offset_mm: float = 60.0

@dataclass
class BaySpec:             # vão interno (caixa)
    width_mm: float | None = None    # None = proporcional/automática
    weight: float = 1.0
    interior: list[ZoneSpec] = field(default_factory=list)
    top_zone_mm: float = 0.0         # maleiro
    front: str = "none"              # "none" | "hinged" | "sliding" | "open"
    side_panel: str = "auto"         # "auto" | "shared" | "own" | "none"

@dataclass
class WardrobeSpec:
    version: int = 1
    name: str = "Armário"
    width_mm: float = 2400.0
    height_mm: float = 2400.0
    depth_mm: float = 600.0
    plinth_mm: float = 100.0
    top_panel: bool = True
    carcass_material: str = "MDF Branco TX 15mm"
    front_material: str = "MDF Branco TX 18mm"
    side_panel_mm: float = 18.0
    door_clearance_mm: float = 70.0
    bays: list[BaySpec] = field(default_factory=list)
    fronts: str = "sliding"          # frente do run inteiro
    ambient: str | None = None
```

Persistência: `group.ext["trazomob_wardrobe"]` (canônico) + espelho em `trazomob_module` para compatibilidade, exatamente como o `schema.py` já faz. A serialização fica em `domain/wardrobe.py` (`to_dict`/`from_dict`) e a leitura no `schema.py` (`wardrobe_params`).

Exemplo persistido:

```json
{
  "schema": 1,
  "name": "Closet Casal",
  "width_mm": 3200, "height_mm": 2450, "depth_mm": 600, "plinth_mm": 100,
  "fronts": "sliding", "door_clearance_mm": 70,
  "bays": [
    {"width_mm": 800, "front": "sliding",
     "interior": [
       {"kind": "drawers", "drawers": 4, "height_mm": 900},
       {"kind": "hanging", "hanging": "double"}
     ]},
    {"width_mm": 800, "front": "sliding",
     "interior": [{"kind": "hanging"}, {"kind": "shelves", "shelves": 4, "height_mm": 1000}]},
    {"width_mm": 800, "front": "sliding",
     "interior": [{"kind": "shelves", "shelves": 6}]},
    {"width_mm": 800, "front": "sliding",
     "interior": [{"kind": "shoe", "shelves": 6}]}
  ]
}
```

### 4.3 Builder

Novo `builders/wardrobe_run.py`:

```python
class WardrobeRunBuilder:
    @classmethod
    def build(cls, spec: WardrobeSpec, *, offset=(0, 0, 0), ctx=None) -> Group:
        """Monta um grupo-raiz com um subgrupo por vão e painéis compartilhados."""

    @classmethod
    def rebuild_bay(cls, run: Group, index: int, spec: WardrobeSpec) -> None:
        """Substitui apenas o subgrupo daquele vão (edição incremental)."""
```

Decisões de geometria:

- **Painéis compartilhados**: o run gera o tampo, a base, o rodapé e o fundo **uma vez**; as laterais internas entre vãos são **divisórias compartilhadas**. Só o primeiro e o último vão ganham lateral externa. Cada peça recebe `PapelChapa` e um `shared_id` estável para a cutlist deduplicar.
- **Vão = subgrupo**: o grupo-raiz contém `children` por vão. Isso permite rebuild incremental, seleção por vão e "duplo clique para editar o vão".
- **Frentes**: portas de correr usam `CustomPartsBuilder.build_portas_correr_avulsas`; portas de giro usam o caminho canônico de `wardrobes.py`.
- **Migração**: `armario_maleiro_tamponado` vira um template de `WardrobeSpec` (`modo_caixaria="unica"`); documentos antigos continuam abrindo.

### 4.4 Regras puras (testáveis sem Qt)

Novo `domain/wardrobe_rules.py`:

```python
def split_bays(width_mm, max_bay=900, min_bay=350, weights=None) -> list[float]
def auto_door_count(width_mm, panel_max=700) -> int
def standard_shelf_heights(inner_h_mm, count) -> list[float]
def infer_hardware(spec) -> list[HardwareItem]
def resolve_shared_panels(bays) -> dict[str, str]
```

Essas funções resolvem o que hoje está espalhado em `if/elif` de UI e builders. Elas também são o lugar natural para **regras de fábrica** configuráveis (passo máximo de vão, largura máxima de porta, alturas padrão).

### 4.5 Os quatro níveis de edição

1. **Run (armário inteiro)** — largura/altura/profundidade/rodapé, materiais, frente global, distribuição dos vãos.
2. **Vão** — conteúdo (presets de zona), largura e frente.
3. **Zona** — prateleiras, gavetas, cabideiro, sapateira, alturas.
4. **Peça** — quando necessário, overrides finos (como hoje na sidebar avançada).

Hoje o usuário só tem o nível 1 (parcial) e o 4. Os níveis 2 e 3 são o coração do ganho de produtividade.

### 4.6 UI — painel do construtor

Novo `ui/wardrobe_composer_panel.py` (dock ou aba da sidebar) com três blocos:

```text
┌──────────────────────────────────────────────────────────────┐
│ Armário: Closet Casal          3.200 × 2.450 × 600  [Salvar] │
├──────────────────────────────────────────────────────────────┤
│ Vãos   [ 800 ][ 800 ][ 800 ][ 800 ]   + vão   Distribuir     │
│        ▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔    │
├──────────────────────────────────────────────────────────────┤
│ Vão 2 selecionado                                            │
│ Frente:  ( ) Nenhuma  (•) Correr  ( ) Giro                   │
│ Conteúdo:                                                    │
│   ▲ Maleiro           400 mm   [prateleiras ▾]               │
│   ▲ Cabideiro duplo   900 mm   [cabideiro ▾]                 │
│   ▲ Gavetas (4)       450 mm   [gavetas ▾]                   │
│   ▲ Sapateira         600 mm   [sapateira ▾]                 │
│   + zona      Aplicar a todos os vãos    Copiar estilo       │
├──────────────────────────────────────────────────────────────┤
│ [ Prévia 3D ]  [ Plano de corte ]  [ Manual ]                │
└──────────────────────────────────────────────────────────────┘
```

O "strip de vãos" é um widget customizado (`QWidget` com `paintEvent`): mostra a largura de cada vão, permite arrastar divisórias, e sinaliza vão acima do passo máximo (vermelho) e vão selecionado.

### 4.7 Fluxo alvo (menos de 60 segundos)

1. Selecionar a **face da parede** (ou digitar o vão).
2. Clicar em **Armário** no ribbon → escolher um **template** (Closet casal, Roupeiro correr, Closet solteiro, Quarto infantil, Escritório, Lavanderia).
3. O construtor abre já com o vão preenchido, vãos distribuídos e frente escolhida.
4. Ajustar arrastando divisórias; clicar num vão e escolher conteúdo.
5. **Aplicar a todos** / **Copiar estilo** para repetir.
6. Confirmar → um único passo de undo; cutlist já correta.

### 4.8 Integração com o host e o restante do plugin

- `domain/schema.py`: novo `KIND_WARDROBE = "wardrobe"` e `wardrobe_params(group)`.
- `domain/catalog.py`: categoria `"Armários — Composições"` com *templates* (`composicao`), separada dos módulos avulsos.
- `builders/registry.py`: registro de `wardrobe_run` e roteamento do `CabinetBuilder`.
- `ui/module_ribbon.py`: nova aba **Construtor** com cards de template.
- `ui/sidebar_panel.py`: quando a seleção é um run, abre o composer; quando é um vão, abre a edição do vão.
- `wall/selection.py` + `interaction/`: o run usa o mesmo snap/frame já existente; o auto-preenchimento passa a aceitar `categoria="armario"`.
- `production/parts.py`: percorre `children` do run e **deduplica painéis compartilhados** por `shared_id`.
- `domain/assembly.py`: opcionalmente o run é um assembly para agrupar/explodir.

---

## 5. Recursos que mais aceleram a construção (priorizados)

| # | Recurso | Impacto | Esforço | Por quê |
| :- | --- | --- | --- | --- |
| 1 | **Compositor de run com árvore vãos/zonas** | altíssimo | alto | Elimina o "montar caixa por caixa" |
| 2 | **Templates de composição** (closet casal, solteiro, correr...) | altíssimo | baixo | Primeiro armário em segundos |
| 3 | **Aplicar a todos / Copiar estilo (eyedropper)** | alto | baixo | Repetição é o maior custo em armários |
| 4 | **Atalhos de teclado no canvas** (`A` vão, `G` gavetas, `C` cabideiro, `P` prateleiras, `Tab` próximo vão, `Ctrl+D` duplicar vão) | alto | baixo | Projetistas vivem no teclado |
| 5 | **Divisórias arrastáveis com snap de largura** | alto | médio | Ajuste fino sem digitar números |
| 6 | **Regras automáticas** (passo máx. de vão, máx. de porta, alturas padrão) | alto | médio | Evita erro e retrabalho |
| 7 | **Vãos vinculados/espelhados** | médio-alto | médio | Closets têm vãos repetidos |
| 8 | **Preenchimento do vão exato** (com sobra distribuída / arremate) | alto | baixo-médio | Hoje só existe para cozinha |
| 9 | **Cutlist ao vivo e painéis compartilhados** | alto | médio | Orçamento correto sem surpresa |
| 10 | **Undo transacional do armário** (edição inteira = 1 passo) | médio | baixo | Segurança para experimentar |
| 11 | **Rebuild incremental por vão** | médio | médio | Interação fluida em armários grandes |
| 12 | **Biblioteca "Meus Armários"** | médio | baixo | Reuso entre projetos/clientes |
| 13 | **Modo apresentação** (frente aberta/fechada, vista explodida) | médio | baixo | Já existe `explode.py` |
| 14 | **Compatibilidade com iluminação/render** | baixo-médio | baixo | LED no maleiro vira acessório do spec |

Observação importante: os itens **2, 3, 4, 8 e 12** são *quick wins* de baixo esforço e podem ser entregues **antes** do redesenho completo, já melhorando o fluxo atual.

---

## 6. Roadmap em fases

### Fase 0 — Quick wins (≈1 semana)

- Templates de composição que apenas **pré-configuram** módulos existentes (sem novo builder).
- Atalhos de teclado na sidebar/ribbon.
- "Aplicar a todos os vãos" no `armario_maleiro_tamponado` (já quase lá).
- "Meus Armários" reaproveitando `preferences.user_modules`.
- Ajustar `plan_wall_fill` para aceitar `categoria="armario"` com portas de correr.

**Critério de aceite:** montar um roupeiro de 2,40 m em menos de 15 cliques, sem módulos soltos.

### Fase 1 — MVP do construtor (≈3–4 semanas)

- `domain/wardrobe.py` + `domain/wardrobe_rules.py` + `builders/wardrobe_run.py`.
- `ui/wardrobe_composer_panel.py` com strip de vãos + editor de zonas.
- Persistência em `schema.py` e migração do `armario_maleiro_tamponado`.
- Cutlist deduplicando painéis compartilhados.
- Testes: regras puras, serialização, geometria básica, dedupe de peças.

**Critério de aceite:** criar, editar e reconstruir um closet de 4 vãos; cutlist sem laterais duplicadas; undo de edições do armário em um passo.

### Fase 2 — Produtividade (≈2–3 semanas)

- Divisórias arrastáveis no canvas + snap de larguras.
- Vãos vinculados, copiar estilo, multiseleção de vãos.
- Rebuild incremental por vão e debounce na sidebar.
- Biblioteca de composições com miniaturas.

### Fase 3 — Produção e acabamento (≈2 semanas)

- Acessórios no spec (LED, espelho, sapateira especial, cofre, gaveta com segredo).
- Regras de ferragens e furação por zona.
- Relatório do armário + manual de montagem agrupado por vão.
- DXF CNC com furação das zonas.

---

## 7. Riscos e mitigação

| Risco | Mitigação |
| --- | --- |
| Duplicar lógica de builders existentes | O builder novo **chama** `internal_parts`, `CustomPartsBuilder` e `wardrobes`; não reimplementa geometria |
| Divergência entre prévia e cutlist | Cutlist lê os metadados do run, não heurísticas de nome |
| Quebrar `armario_maleiro_tamponado` | Migração com teste de documento antigo; shim de compatibilidade |
| Rebuild lento em armários grandes | Subgrupo por vão + rebuild incremental + debounce |
| Escopo crescer demais | Fase 0 entrega valor sem tocar no modelo de dados |
| Convenções do repositório | Nomes em inglês, SPDX no topo, `tr()` na UI, pytest + ruff |

---

## 8. Métricas de sucesso

- **Tempo até o primeiro armário completo**: meta < 60 s (hoje: minutos).
- **Cliques por armário de 2,40 m**: meta ≤ 15.
- **Painéis duplicados na cutlist**: 0 em módulos encostados.
- **Tempo de rebuild de um vão**: meta < 150 ms.
- **Desfazer uma edição do armário**: 1 passo.
- **Reuso**: % de armários criados a partir de template/biblioteca.

---

## 9. Superfície de código a tocar

| Arquivo | Mudança |
| --- | --- |
| `domain/wardrobe.py` | **novo** — dataclasses, serialização, validação |
| `domain/wardrobe_rules.py` | **novo** — regras puras e testáveis |
| `domain/schema.py` | `KIND_WARDROBE`, `wardrobe_params`, aliases |
| `builders/wardrobe_run.py` | **novo** — builder do run e rebuild por vão |
| `builders/registry.py` | registro do tipo `wardrobe_run` |
| `builders/internal_parts.py` | expor construção de zona a partir de `ZoneSpec` |
| `ui/wardrobe_composer_panel.py` | **novo** — painel e strip de vãos |
| `ui/module_ribbon.py` | aba "Construtor" com templates |
| `ui/sidebar_panel.py` | rotear seleção run/vão para o composer |
| `domain/catalog.py` | categoria de composições + templates |
| `domain/auto_layout.py` | suporte a `categoria="armario"` |
| `production/parts.py` | dedupe de painéis compartilhados |
| `assets/i18n/*.json` | textos novos via `tr()` |
| `tests/test_wardrobe_*.py` | **novos** — regras, serialização, geometria, cutlist |

---

## 10. Recomendação final

Não começar pelo builder completo. O caminho de maior retorno é:

1. **Fase 0 (1 semana)** — templates + atalhos + "aplicar a todos" + biblioteca. Entrega produtividade imediata, sem risco arquitetural.
2. **Fase 1 (MVP)** — generalizar o `armario_maleiro_tamponado` para um `WardrobeSpec` com vãos e zonas, com painéis compartilhados na cutlist. Aqui nasce o "Promob-style".
3. **Fase 2** — a camada de interação (arrastar, vincular, copiar estilo) que transforma o MVP em fluxo rápido de verdade.

O ativo mais valioso do TrazoMob não é o catálogo de módulos: é o pipeline de **geometria → cutlist → nesting → etiquetas → DXF**. O construtor de armários deve ser a porta de entrada natural para esse pipeline, não um sistema paralelo.
