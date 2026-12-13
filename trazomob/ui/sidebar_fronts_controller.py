# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
"""Montagem da aba Frentes e Estrutura da barra lateral."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..builders.internal_parts import config_interior_padrao, planejar_vaos_maleiro
from ..domain.i18n import tr
from ..domain.ui_contract import (
    DEFAULT_PROF_RASGO_MM,
    DEFAULT_RECUO_FUNDO_MM,
    should_show_lado_porta_armario,
)


class SidebarFrentesMixin:
    """Cria as secoes internas e de fundo da aba Frentes & Estrutura."""

    def _build_frentes_section(self) -> None:
        """Monta as secoes internas e de fundo."""
        # --- Configurações de Forno (balcao_forno) na Estrutura ---
        self.lbl_forno_section = QLabel("<b>🔥 Balcão para Forno Embutido:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_forno_section)

        self.chk_forno_tem_gaveta = QCheckBox(tr("Possui Gaveta Inferior"))
        self.chk_forno_tem_gaveta.setChecked(True)
        self.lbl_forno_tem_gaveta = QLabel(tr("Gaveta Inferior:"))
        self.sec_frentes.form_layout.addRow(self.lbl_forno_tem_gaveta, self.chk_forno_tem_gaveta)

        self.sp_forno_alt_gaveta = QSpinBox()
        self.sp_forno_alt_gaveta.setRange(80, 500)
        self.sp_forno_alt_gaveta.setValue(150)
        self.sp_forno_alt_gaveta.setSuffix(" mm")
        self.lbl_forno_alt_gaveta = QLabel(tr("Altura da Gaveta:"))
        self.sec_frentes.form_layout.addRow(self.lbl_forno_alt_gaveta, self.sp_forno_alt_gaveta)

        self._forno_sidebar_widgets = [
            self.lbl_forno_section,
            self.lbl_forno_tem_gaveta, self.chk_forno_tem_gaveta,
            self.lbl_forno_alt_gaveta, self.sp_forno_alt_gaveta,
        ]
        for w in self._forno_sidebar_widgets:
            w.setVisible(False)

        def _on_sb_forno_tem_gaveta_changed(state):
            tem_g = self.chk_forno_tem_gaveta.isChecked()
            is_f = getattr(self, "_current_selected_tipo", "") == "balcao_forno"
            self.lbl_forno_alt_gaveta.setVisible(is_f and tem_g)
            self.sp_forno_alt_gaveta.setVisible(is_f and tem_g)
            if hasattr(self, "_gaveta_sidebar_widgets") and is_f:
                for gw in self._gaveta_sidebar_widgets:
                    gw.setVisible(tem_g)
        self.chk_forno_tem_gaveta.stateChanged.connect(_on_sb_forno_tem_gaveta_changed)

        # --- Configurações de Porta-Tempero (porta_tempero) na Estrutura ---
        self.lbl_tempero_section = QLabel("<b>🧂 Porta-Tempero / Toalheiro:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_tempero_section)

        self.cb_tipo_estrutura_tempero = QComboBox()
        self.cb_tipo_estrutura_tempero.addItems([
            tr("📦 100% MDF (Marcenaria / Sob Medida)"),
            tr("✨ Kit Aramado Telescópico (Ferragem Comercial)"),
        ])
        self.cb_tipo_estrutura_tempero.setToolTip(tr("Escolha entre bandejas sob medida em MDF ou kit aramado metálico comercial"))
        self.lbl_tipo_estrutura_tempero = QLabel(tr("Estrutura Interna:"))
        self.sec_frentes.form_layout.addRow(self.lbl_tipo_estrutura_tempero, self.cb_tipo_estrutura_tempero)

        self.cb_cor_aramado = QComboBox()
        self.cb_cor_aramado.addItems([
            tr("Inox / Cromado"),
            tr("Preto Fosco (Black)"),
        ])
        self.cb_cor_aramado.setToolTip(tr("Acabamento metálico do cesto aramado"))
        self.lbl_cor_aramado = QLabel(tr("Cor do Aramado:"))
        self.sec_frentes.form_layout.addRow(self.lbl_cor_aramado, self.cb_cor_aramado)

        self._tempero_sidebar_widgets = [
            self.lbl_tempero_section,
            self.lbl_tipo_estrutura_tempero, self.cb_tipo_estrutura_tempero,
            self.lbl_cor_aramado, self.cb_cor_aramado,
        ]
        for w in self._tempero_sidebar_widgets:
            w.setVisible(False)

        def _on_sb_tipo_estrutura_tempero_changed(idx):
            is_aramado = (idx == 1)
            is_pt = getattr(self, "_current_selected_tipo", "") == "porta_tempero"
            self.lbl_cor_aramado.setVisible(is_pt and is_aramado)
            self.cb_cor_aramado.setVisible(is_pt and is_aramado)
        self.cb_tipo_estrutura_tempero.currentIndexChanged.connect(_on_sb_tipo_estrutura_tempero_changed)

        # --- Configurações de Balcão Península (balcao_peninsula) na Estrutura ---
        self.lbl_peninsula_section = QLabel("<b>🍽️ Configuração da Mesa Península:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_peninsula_section)

        self.cb_posicao_peninsula = QComboBox()
        self.cb_posicao_peninsula.addItems([
            tr("⬆️ Em Cima do Balcão (Sobreposta)"),
            tr("🔽 Frontal Rebaixada (Abaixo da Testeira)"),
        ])
        self.cb_posicao_peninsula.setToolTip(tr("Posição da bancada península: por cima do balcão ou engastada na frente abaixo da testeira"))
        self.lbl_posicao_peninsula = QLabel(tr("Posição da Península:"))
        self.sec_frentes.form_layout.addRow(self.lbl_posicao_peninsula, self.cb_posicao_peninsula)

        self.sp_rebaixo_peninsula = QSpinBox()
        self.sp_rebaixo_peninsula.setRange(60, 400)
        self.sp_rebaixo_peninsula.setValue(150)
        self.sp_rebaixo_peninsula.setSuffix(" mm")
        self.sp_rebaixo_peninsula.setToolTip(tr("Altura da testeira/faixa frontal superior acima da mesa península"))
        self.lbl_rebaixo_peninsula = QLabel(tr("Altura da Testeira:"))
        self.sec_frentes.form_layout.addRow(self.lbl_rebaixo_peninsula, self.sp_rebaixo_peninsula)

        self.cb_tipo_apoio_portas_peninsula = QComboBox()
        self.cb_tipo_apoio_portas_peninsula.addItems([
            tr("📏 Travessa de Apoio para as Portas"),
            tr("🧱 Divisória Central Completa"),
        ])
        self.cb_tipo_apoio_portas_peninsula.setToolTip(tr("Escolha entre travessa frontal de apoio ou divisória central completa para as portas que abrem para o centro"))
        self.lbl_tipo_apoio_portas_peninsula = QLabel(tr("Apoio Central Portas:"))
        self.sec_frentes.form_layout.addRow(self.lbl_tipo_apoio_portas_peninsula, self.cb_tipo_apoio_portas_peninsula)

        self.sp_largura_mesa_peninsula = QSpinBox()
        self.sp_largura_mesa_peninsula.setRange(300, 2500)
        self.sp_largura_mesa_peninsula.setValue(800)
        self.sp_largura_mesa_peninsula.setSuffix(" mm")
        self.lbl_largura_mesa_peninsula = QLabel(tr("Largura da Mesa:"))
        self.sec_frentes.form_layout.addRow(self.lbl_largura_mesa_peninsula, self.sp_largura_mesa_peninsula)

        self.sp_comprimento_mesa_peninsula = QSpinBox()
        self.sp_comprimento_mesa_peninsula.setRange(400, 3000)
        self.sp_comprimento_mesa_peninsula.setValue(1200)
        self.sp_comprimento_mesa_peninsula.setSuffix(" mm")
        self.lbl_comprimento_mesa_peninsula = QLabel(tr("Avanço da Mesa:"))
        self.sec_frentes.form_layout.addRow(self.lbl_comprimento_mesa_peninsula, self.sp_comprimento_mesa_peninsula)

        self.sp_esp_tampo_peninsula = QSpinBox()
        self.sp_esp_tampo_peninsula.setRange(15, 80)
        self.sp_esp_tampo_peninsula.setValue(30)
        self.sp_esp_tampo_peninsula.setSuffix(" mm")
        self.lbl_esp_tampo_peninsula = QLabel(tr("Espessura do Tampo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_esp_tampo_peninsula, self.sp_esp_tampo_peninsula)

        self._peninsula_sidebar_widgets = [
            self.lbl_peninsula_section,
            self.lbl_posicao_peninsula, self.cb_posicao_peninsula,
            self.lbl_rebaixo_peninsula, self.sp_rebaixo_peninsula,
            self.lbl_tipo_apoio_portas_peninsula, self.cb_tipo_apoio_portas_peninsula,
            self.lbl_largura_mesa_peninsula, self.sp_largura_mesa_peninsula,
            self.lbl_comprimento_mesa_peninsula, self.sp_comprimento_mesa_peninsula,
            self.lbl_esp_tampo_peninsula, self.sp_esp_tampo_peninsula,
        ]
        for w in self._peninsula_sidebar_widgets:
            w.setVisible(False)

        def _on_sb_posicao_peninsula_changed(idx):
            is_reb = (idx == 1)
            is_pen = getattr(self, "_current_selected_tipo", "") in ("balcao_peninsula", "bancada_peninsula")
            self.lbl_rebaixo_peninsula.setVisible(is_pen and is_reb)
            self.sp_rebaixo_peninsula.setVisible(is_pen and is_reb)
        self.cb_posicao_peninsula.currentIndexChanged.connect(_on_sb_posicao_peninsula_changed)

        # --- Configurações de Balcão Dente Traseiro (balcao_dente_traseiro) na Estrutura ---
        self.lbl_dente_traseiro_section = QLabel("<b>🏛️ Configuração do Recuo Traseiro (Shaft/Pilar):</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_dente_traseiro_section)

        self.cb_posicao_dente_traseiro = QComboBox()
        self.cb_posicao_dente_traseiro.addItems([
            tr("👉 Canto Direito (Visto de Frente)"),
            tr("🎯 Central (Shaft no Meio)"),
            tr("👈 Canto Esquerdo (Visto de Frente)"),
        ])
        self.cb_posicao_dente_traseiro.setToolTip(tr("Posição do recuo posterior para desvio de pilares, colunas ou shafts"))
        self.lbl_posicao_dente_traseiro = QLabel(tr("Posição do Recuo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_posicao_dente_traseiro, self.cb_posicao_dente_traseiro)

        self.sp_largura_dente_traseiro = QSpinBox()
        self.sp_largura_dente_traseiro.setRange(50, 1500)
        self.sp_largura_dente_traseiro.setValue(250)
        self.sp_largura_dente_traseiro.setSuffix(" mm")
        self.lbl_largura_dente_traseiro = QLabel(tr("Largura do Dente:"))
        self.sec_frentes.form_layout.addRow(self.lbl_largura_dente_traseiro, self.sp_largura_dente_traseiro)

        self.sp_profundidade_dente_traseiro = QSpinBox()
        self.sp_profundidade_dente_traseiro.setRange(30, 800)
        self.sp_profundidade_dente_traseiro.setValue(150)
        self.sp_profundidade_dente_traseiro.setSuffix(" mm")
        self.lbl_profundidade_dente_traseiro = QLabel(tr("Profundidade Dente:"))
        self.sec_frentes.form_layout.addRow(self.lbl_profundidade_dente_traseiro, self.sp_profundidade_dente_traseiro)

        self._dente_traseiro_sidebar_widgets = [
            self.lbl_dente_traseiro_section,
            self.lbl_posicao_dente_traseiro, self.cb_posicao_dente_traseiro,
            self.lbl_largura_dente_traseiro, self.sp_largura_dente_traseiro,
            self.lbl_profundidade_dente_traseiro, self.sp_profundidade_dente_traseiro,
        ]
        for w in self._dente_traseiro_sidebar_widgets:
            w.setVisible(False)

        # --- Configurações Específicas de Cama com Rodapé / Travessas na Estrutura ---
        self.lbl_cama_colmeia_section = QLabel("<b>🛏️ Estrutura da Cama:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_cama_colmeia_section)

        self.cb_dimensao_colchao = QComboBox()
        self.cb_dimensao_colchao.addItem(tr("Personalizado / Atual"), None)
        self.cb_dimensao_colchao.addItem("Solteiro (780 x 1880 mm)", (780, 1880))
        self.cb_dimensao_colchao.addItem("Solteiro Padrão (880 x 1880 mm)", (880, 1880))
        self.cb_dimensao_colchao.addItem("Viúva (1280 x 1880 mm)", (1280, 1880))
        self.cb_dimensao_colchao.addItem("Casal Padrão (1380 x 1880 mm)", (1380, 1880))
        self.cb_dimensao_colchao.addItem("Queen Size (1580 x 1980 mm)", (1580, 1980))
        self.cb_dimensao_colchao.addItem("King Size (1860 x 1980 mm)", (1860, 1980))
        self.cb_dimensao_colchao.addItem("Super King (1930 x 2030 mm)", (1930, 2030))
        self.cb_dimensao_colchao.setToolTip(tr("Selecione o tamanho padrão do colchão para preencher largura e profundidade"))
        self.lbl_dimensao_colchao = QLabel(tr("Dimensão Colchão:"))
        self.sec_frentes.form_layout.addRow(self.lbl_dimensao_colchao, self.cb_dimensao_colchao)

        def _on_dimensao_colchao_changed(idx):
            data = self.cb_dimensao_colchao.itemData(idx)
            if data and isinstance(data, (tuple, list)) and len(data) >= 2:
                larg_c, prof_c = data
                if hasattr(self, "sp_largura"):
                    self.sp_largura.setValue(int(larg_c))
                if hasattr(self, "sp_prof"):
                    self.sp_prof.setValue(int(prof_c))
        self.cb_dimensao_colchao.currentIndexChanged.connect(_on_dimensao_colchao_changed)

        self.sp_altura_aba_cama = QSpinBox()
        self.sp_altura_aba_cama.setRange(0, 250)
        self.sp_altura_aba_cama.setValue(50)
        self.sp_altura_aba_cama.setSingleStep(10)
        self.sp_altura_aba_cama.setSuffix(" mm")
        self.sp_altura_aba_cama.setToolTip(tr("Altura da borda/aba perimetral da cama acima do estrado"))
        self.lbl_altura_aba_cama = QLabel(tr("Altura Aba Cama:"))
        self.sec_frentes.form_layout.addRow(self.lbl_altura_aba_cama, self.sp_altura_aba_cama)

        self.cb_apoio_cama = QComboBox()
        self.cb_apoio_cama.addItem(tr("Rodapé Recuado"), "rodape")
        self.cb_apoio_cama.addItem(tr("Pés"), "pe")
        self.cb_apoio_cama.addItem(tr("Chão (Direto no piso)"), "chao")
        self.cb_apoio_cama.setToolTip(tr("Tipo de sustentação da base da cama colmeia"))
        self.lbl_apoio_cama = QLabel(tr("Apoio:"))
        self.sec_frentes.form_layout.addRow(self.lbl_apoio_cama, self.cb_apoio_cama)

        self.sp_altura_apoio_cama = QSpinBox()
        self.sp_altura_apoio_cama.setRange(0, 300)
        self.sp_altura_apoio_cama.setValue(100)
        self.sp_altura_apoio_cama.setSingleStep(10)
        self.sp_altura_apoio_cama.setSuffix(" mm")
        self.sp_altura_apoio_cama.setToolTip(tr("Altura do rodapé ou dos pés de apoio"))
        self.lbl_altura_apoio_cama = QLabel(tr("Altura do Apoio:"))
        self.sec_frentes.form_layout.addRow(self.lbl_altura_apoio_cama, self.sp_altura_apoio_cama)

        def _on_apoio_cama_changed(idx):
            modo = self.cb_apoio_cama.itemData(idx) or "rodape"
            self.lbl_altura_apoio_cama.setVisible(modo != "chao")
            self.sp_altura_apoio_cama.setVisible(modo != "chao")
        self.cb_apoio_cama.currentIndexChanged.connect(_on_apoio_cama_changed)

        self.sp_vao_colmeia = QSpinBox()
        self.sp_vao_colmeia.setRange(150, 600)
        self.sp_vao_colmeia.setValue(300)
        self.sp_vao_colmeia.setSingleStep(25)
        self.sp_vao_colmeia.setSuffix(" mm")
        self.sp_vao_colmeia.setToolTip(tr("Vão máximo livre entre as travessas de apoio do estrado"))
        self.lbl_vao_colmeia = QLabel(tr("Vão Entre Travessas:"))
        self.sec_frentes.form_layout.addRow(self.lbl_vao_colmeia, self.sp_vao_colmeia)

        self.cb_exibir_colchao = QComboBox()
        self.cb_exibir_colchao.addItem(tr("Não (Apenas Marcenaria)"), False)
        self.cb_exibir_colchao.addItem(tr("Sim (Ilustração 3D sem corte)"), True)
        self.cb_exibir_colchao.setToolTip(tr("Exibir apenas visualmente a ilustração do colchão no 3D (não entra no plano de corte)"))
        self.lbl_exibir_colchao = QLabel(tr("Exibir Colchão 3D:?"))
        self.sec_frentes.form_layout.addRow(self.lbl_exibir_colchao, self.cb_exibir_colchao)

        self._cama_colmeia_sidebar_widgets = [
            self.lbl_cama_colmeia_section,
            self.lbl_dimensao_colchao, self.cb_dimensao_colchao,
            self.lbl_altura_aba_cama, self.sp_altura_aba_cama,
            self.lbl_apoio_cama, self.cb_apoio_cama,
            self.lbl_altura_apoio_cama, self.sp_altura_apoio_cama,
            self.lbl_vao_colmeia, self.sp_vao_colmeia,
            self.lbl_exibir_colchao, self.cb_exibir_colchao,
        ]
        for w in self._cama_colmeia_sidebar_widgets:
            w.setVisible(False)

        # --- Armário Maleiro Tamponado (armario_maleiro_tamponado) ---
        self.lbl_maleiro_section = QLabel("<b>🗄️ Armário Maleiro Tamponado:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_maleiro_section)

        self.sp_num_caixas = QSpinBox()
        self.sp_num_caixas.setRange(2, 16)
        self.sp_num_caixas.setValue(2)
        self.sp_num_caixas.setToolTip(
            tr("Quantidade de caixas do armário maleiro (2 a 16).")
        )
        self.lbl_num_caixas = QLabel(tr("Caixas:"))
        self.sec_frentes.form_layout.addRow(self.lbl_num_caixas, self.sp_num_caixas)

        self.chk_ocultar_portas = QCheckBox(tr("Ocultar portas"))
        self.chk_ocultar_portas.setChecked(False)
        self.chk_ocultar_portas.setToolTip(
            tr("Oculta as portas de correr para visualizar o interior do armário.")
        )
        self.sec_frentes.form_layout.addRow("", self.chk_ocultar_portas)

        self.cb_tamp_esq = QComboBox()
        self.cb_tamp_esq.addItem(tr("Fechado"), "fechado")
        self.cb_tamp_esq.addItem(tr("Régua"), "regua")
        self.lbl_tamp_esq = QLabel(tr("Tamponamento Esq.:"))
        self.sec_frentes.form_layout.addRow(self.lbl_tamp_esq, self.cb_tamp_esq)

        self.cb_tamp_dir = QComboBox()
        self.cb_tamp_dir.addItem(tr("Fechado"), "fechado")
        self.cb_tamp_dir.addItem(tr("Régua"), "regua")
        self.lbl_tamp_dir = QLabel(tr("Tamponamento Dir.:"))
        self.sec_frentes.form_layout.addRow(self.lbl_tamp_dir, self.cb_tamp_dir)

        self.cb_modo_caixaria = QComboBox()
        self.cb_modo_caixaria.addItem(tr("Isoladas"), "isoladas")
        self.cb_modo_caixaria.addItem(tr("Caixa Única"), "unica")
        self.cb_modo_caixaria.setToolTip(
            tr("Isoladas: cada caixa tem laterais próprias. Caixa Única: divisórias internas compartilhadas.")
        )
        self.lbl_modo_caixaria = QLabel(tr("Modo da Caixaria:"))
        self.sec_frentes.form_layout.addRow(self.lbl_modo_caixaria, self.cb_modo_caixaria)

        self.sp_passo_vao = QSpinBox()
        self.sp_passo_vao.setRange(300, 1200)
        self.sp_passo_vao.setValue(650)
        self.sp_passo_vao.setToolTip(
            tr("Largura máxima de cada vão interno dentro da caixa (padrão 650 mm).")
        )
        self.lbl_passo_vao = QLabel(tr("Passo do Vão (mm):"))
        self.sec_frentes.form_layout.addRow(self.lbl_passo_vao, self.sp_passo_vao)

        # Uma linha por vão interno: presets + quantidades, com repetição em massa.
        self.grp_maleiro_interiores = QGroupBox(tr("Conteúdo por Vão"))
        self.grp_maleiro_interiores.setToolTip(
            tr("Defina o que entra em cada vão. 'Aplicar a todos' repete a primeira linha.")
        )
        self.vbox_maleiro_interiores = QVBoxLayout(self.grp_maleiro_interiores)
        self.vbox_maleiro_interiores.setContentsMargins(4, 4, 4, 4)
        self.vbox_maleiro_interiores.setSpacing(4)

        botoes_interiores = QWidget()
        lay_botoes = QHBoxLayout(botoes_interiores)
        lay_botoes.setContentsMargins(0, 0, 0, 0)
        self.btn_maleiro_aplicar_todos = QPushButton(tr("Aplicar a todos"))
        self.btn_maleiro_limpar_todos = QPushButton(tr("Limpar todos"))
        self.btn_maleiro_aplicar_todos.setToolTip(
            tr("Replica o conteúdo do primeiro vão em todos os vãos (Ctrl+Alt+A).")
        )
        self.btn_maleiro_limpar_todos.setToolTip(
            tr("Esvazia todos os vãos de uma vez (Ctrl+Alt+L).")
        )
        self.btn_maleiro_aplicar_todos.clicked.connect(self._on_maleiro_aplicar_todos)
        self.btn_maleiro_limpar_todos.clicked.connect(self._on_maleiro_limpar_todos)
        lay_botoes.addWidget(self.btn_maleiro_aplicar_todos)
        lay_botoes.addWidget(self.btn_maleiro_limpar_todos)
        self.vbox_maleiro_interiores.addWidget(botoes_interiores)

        self.sec_frentes.form_layout.addRow(self.grp_maleiro_interiores)

        self.btn_maleiro_converter = QPushButton(tr("Converter para Armário Contínuo"))
        self.btn_maleiro_converter.setToolTip(
            tr("Converte este armário maleiro em um armário contínuo editável no construtor de vãos. A ação pode ser desfeita com Ctrl+Z.")
        )
        self.btn_maleiro_converter.clicked.connect(self._on_convert_legacy_wardrobe)
        self.sec_frentes.form_layout.addRow(self.btn_maleiro_converter)

        self._maleiro_interiores_config: list[dict] = []
        self._maleiro_interiores_rows: list[dict] = []
        self._rebuilding_maleiro_rows = False

        self._armario_maleiro_sidebar_widgets = [
            self.lbl_maleiro_section,
            self.lbl_num_caixas, self.sp_num_caixas,
            self.chk_ocultar_portas,
            self.lbl_tamp_esq, self.cb_tamp_esq,
            self.lbl_tamp_dir, self.cb_tamp_dir,
            self.lbl_modo_caixaria, self.cb_modo_caixaria,
            self.lbl_passo_vao, self.sp_passo_vao,
            self.grp_maleiro_interiores,
            self.btn_maleiro_converter,
        ]
        for w in self._armario_maleiro_sidebar_widgets:
            w.setVisible(False)

        # --- Armário Contínuo (novo construtor por vãos) ---
        self.lbl_run_section = QLabel("<b>✨ Armário Contínuo:</b>")
        self.sec_frentes.form_layout.addRow(self.lbl_run_section)

        self.lbl_run_bays = QLabel("")
        self.lbl_run_bays.setWordWrap(True)
        self.sec_frentes.form_layout.addRow(self.lbl_run_bays)

        self.btn_run_edit = QPushButton(tr("🧩 Editar vãos…"))
        self.btn_run_edit.setToolTip(tr(
            "Abre o construtor para alterar largura, altura, vãos, conteúdo e "
            "frentes deste armário contínuo."))
        self.btn_run_edit.clicked.connect(self._edit_wardrobe_bays)
        self.sec_frentes.form_layout.addRow(self.btn_run_edit)

        self._run_sidebar_widgets = [
            self.lbl_run_section,
            self.lbl_run_bays,
            self.btn_run_edit,
        ]
        for w in self._run_sidebar_widgets:
            w.setVisible(False)

        # A malha de vãos muda com a geometria; atualiza as linhas sem tocar no 3D.
        self.sp_num_caixas.valueChanged.connect(self._on_maleiro_layout_changed)
        self.cb_modo_caixaria.currentIndexChanged.connect(self._on_maleiro_layout_changed)
        self.sp_passo_vao.valueChanged.connect(self._on_maleiro_layout_changed)
        if hasattr(self, "sp_largura"):
            self.sp_largura.valueChanged.connect(self._on_maleiro_layout_changed)

        # --- Elementos Internos & Rodapé ---
        self.sp_qtd_elem = QSpinBox()
        self.sp_qtd_elem.setRange(0, 8)
        self.sp_qtd_elem.setValue(2)
        self.lbl_qtd_elem = QLabel(tr("Portas / Gavetas:"))
        self.sec_frentes.form_layout.addRow(self.lbl_qtd_elem, self.sp_qtd_elem)
        self.sp_qtd_elem.valueChanged.connect(self._on_qtd_elem_changed_update_lado_porta)

        self.cb_lado_porta_armario = QComboBox()
        self.cb_lado_porta_armario.addItems([
            tr("⬅️ Dobradiça à Esquerda (Padrão)"),
            tr("➡️ Dobradiça à Direita (Invertido)"),
        ])
        self.cb_lado_porta_armario.setToolTip(
            "Define o lado da dobradiça na porta única (1 porta) ou na porta isolada (em módulos ímpares, ex: 3 portas), "
            "ou inverte o lado do montante cego em balcões de canto"
        )
        self.lbl_lado_porta_armario = QLabel(tr("Lado Porta Única/Isolada:"))
        self.sec_frentes.form_layout.addRow(self.lbl_lado_porta_armario, self.cb_lado_porta_armario)
        self.lbl_lado_porta_armario.setVisible(False)
        self.cb_lado_porta_armario.setVisible(False)

        self.sp_largura_gaveteiro = QSpinBox()
        self.sp_largura_gaveteiro.setRange(250, 1200)
        self.sp_largura_gaveteiro.setValue(450)
        self.sp_largura_gaveteiro.setSingleStep(50)
        self.sp_largura_gaveteiro.setSuffix(" mm")
        self.sp_largura_gaveteiro.setToolTip(tr("Largura externa da seção de gavetas (balcão misto e rack)"))
        self.lbl_largura_gaveteiro = QLabel(tr("Largura Gaveteiro:"))
        self.sec_frentes.form_layout.addRow(self.lbl_largura_gaveteiro, self.sp_largura_gaveteiro)
        self.lbl_largura_gaveteiro.setVisible(False)
        self.sp_largura_gaveteiro.setVisible(False)

        self.cb_lado_gaveteiro = QComboBox()
        self.cb_lado_gaveteiro.addItems([
            tr("⬅️ À Esquerda"),
            tr("➡️ À Direita"),
            tr("↔️ Ambos os lados"),
            tr("🚫 Sem gavetas"),
        ])
        self.cb_lado_gaveteiro.setToolTip(tr("Define em qual lado do módulo fica o gaveteiro (balcão misto e rack)"))
        self.lbl_lado_gaveteiro = QLabel(tr("Lado Gaveteiro:"))
        self.sec_frentes.form_layout.addRow(self.lbl_lado_gaveteiro, self.cb_lado_gaveteiro)
        self.lbl_lado_gaveteiro.setVisible(False)
        self.cb_lado_gaveteiro.setVisible(False)



        self.sp_prateleiras = QSpinBox()
        self.sp_prateleiras.setRange(0, 6)
        self.sp_prateleiras.setValue(1)
        self.lbl_prateleiras = QLabel(tr("Prateleiras:"))
        self.sec_frentes.form_layout.addRow(self.lbl_prateleiras, self.sp_prateleiras)

        # --- Divisórias Internas e Vãos Livres Dinâmicos ---
        self.sp_divisoes = QSpinBox()
        self.sp_divisoes.setRange(0, 5)
        self.sp_divisoes.setValue(0)
        self.sp_divisoes.setToolTip(tr("Quantidade de divisórias verticais internas. Divide o armário em múltiplos vãos com cálculo automático de luz livre."))
        self.lbl_divisoes = QLabel(tr("Divisórias Vert.:"))
        self.sec_frentes.form_layout.addRow(self.lbl_divisoes, self.sp_divisoes)

        self.lbl_vaos_livres = QLabel("")
        self.lbl_vaos_livres.setStyleSheet(
            "QLabel { background: #F8FAFC; border: 1px dashed #94A3B8; border-radius: 4px; padding: 4px 6px; font-size: 10px; color: #0284C7; font-weight: bold; }"
        )
        self.lbl_vaos_livres.setWordWrap(True)
        self.sec_frentes.form_layout.addRow(self.lbl_vaos_livres)
        self.lbl_vaos_livres.setVisible(False)

        def _update_vaos_livres_preview():
            """Calcula a luz livre / vão útil em tempo real conforme largura e divisórias."""
            try:
                if getattr(self, "_auto_divisoes", False):
                    self.lbl_vaos_livres.setVisible(False)
                    return
                L = float(self.sp_largura.value())
                esp = 15.0
                if hasattr(self, "cb_espessura"):
                    esp = float(self.cb_espessura.currentText().split()[0])
                num_div = self.sp_divisoes.value()
                # Largura útil interna descontando as 2 laterais da caixa
                luz_total = max(0.0, L - (2.0 * esp))
                if num_div <= 0:
                    self.lbl_vaos_livres.setVisible(False)
                    return
                # Luz livre de cada vão descontando a espessura das divisórias
                luz_util = max(0.0, luz_total - (num_div * esp))
                vao_mm = luz_util / (num_div + 1)
                texto_vaos = f"📏 {num_div + 1} Vãos Livres: {int(round(vao_mm))} mm cada (Luz interna)"
                self.lbl_vaos_livres.setText(texto_vaos)
                self.lbl_vaos_livres.setVisible(True)
            except Exception:
                self.lbl_vaos_livres.setVisible(False)

        self.sp_largura.valueChanged.connect(_update_vaos_livres_preview)
        self.sp_divisoes.valueChanged.connect(_update_vaos_livres_preview)
        self.cb_espessura.currentIndexChanged.connect(_update_vaos_livres_preview)

        self.sp_rodape = QSpinBox()
        self.sp_rodape.setRange(0, 300)
        self.sp_rodape.setValue(0)
        self.sp_rodape.setSuffix(" mm")
        self.lbl_rodape = QLabel(tr("Rodapé:"))
        self.sec_frentes.form_layout.addRow(self.lbl_rodape, self.sp_rodape)

        # --- Fundo TrazoMob ---

        self.cb_tipo_fundo = QComboBox()
        self.cb_tipo_fundo.addItems([
            tr("Canal / Rasgo"),
            tr("Sobreposto"),
            tr("Sem Fundo"),
        ])
        self.cb_tipo_fundo.currentIndexChanged.connect(self._on_tipo_fundo_changed)
        self.lbl_tipo_fundo = QLabel(tr("Fundo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_tipo_fundo, self.cb_tipo_fundo)

        self.cb_esp_fundo = QComboBox()
        self.cb_esp_fundo.addItems(["6 mm", "3 mm", "15 mm"])
        self.lbl_esp_fundo = QLabel(tr("Esp. Fundo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_esp_fundo, self.cb_esp_fundo)

        self.sp_recuo_fundo = QSpinBox()
        self.sp_recuo_fundo.setRange(0, 100)
        self.sp_recuo_fundo.setValue(int(DEFAULT_RECUO_FUNDO_MM))
        self.sp_recuo_fundo.setSuffix(" mm")
        self.lbl_recuo_fundo = QLabel(tr("Recuo Fundo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_recuo_fundo, self.sp_recuo_fundo)

        self.sp_prof_rasgo = QSpinBox()
        self.sp_prof_rasgo.setRange(1, 15)
        self.sp_prof_rasgo.setValue(int(DEFAULT_PROF_RASGO_MM))
        self.sp_prof_rasgo.setSuffix(" mm")
        self.lbl_prof_rasgo = QLabel(tr("Rasgo:"))
        self.sec_frentes.form_layout.addRow(self.lbl_prof_rasgo, self.sp_prof_rasgo)

        self._fundo_sidebar_widgets = [
            self.lbl_tipo_fundo, self.cb_tipo_fundo,
            self.lbl_esp_fundo, self.cb_esp_fundo,
            self.lbl_recuo_fundo, self.sp_recuo_fundo,
            self.lbl_prof_rasgo, self.sp_prof_rasgo,
        ]

        # --- Travessas Superiores (Geometria — exclusivas para Cozinha Inferiores) ---
        self.lbl_travessa_section = QLabel(tr("<b>🔩 Travessas Superiores:</b>"))
        self.sec_frentes.form_layout.addRow(self.lbl_travessa_section)

        self.sp_larg_travessa_frontal = QSpinBox()
        self.sp_larg_travessa_frontal.setRange(20, 300)
        self.sp_larg_travessa_frontal.setValue(70)
        self.sp_larg_travessa_frontal.setSuffix(" mm")
        self.sp_larg_travessa_frontal.setToolTip(tr("Largura (profundidade) da travessa frontal superior"))
        self.lbl_larg_trav_frontal = QLabel(tr("Frontal (larg.):"))
        self.sec_frentes.form_layout.addRow(self.lbl_larg_trav_frontal, self.sp_larg_travessa_frontal)

        self.sp_larg_travessa_traseira = QSpinBox()
        self.sp_larg_travessa_traseira.setRange(20, 300)
        self.sp_larg_travessa_traseira.setValue(70)
        self.sp_larg_travessa_traseira.setSuffix(" mm")
        self.sp_larg_travessa_traseira.setToolTip(tr("Largura (profundidade) da travessa traseira superior"))
        self.lbl_larg_trav_traseira = QLabel(tr("Traseira (larg.):"))
        self.sec_frentes.form_layout.addRow(self.lbl_larg_trav_traseira, self.sp_larg_travessa_traseira)

        self.chk_travessa_frontal_em_pe = QCheckBox(tr("Frontal em pé (vertical)"))
        self.chk_travessa_frontal_em_pe.setChecked(False)
        self.chk_travessa_frontal_em_pe.setToolTip(
            tr(
                "Ativado: travessa frontal fica em pé (vertical).\n"
                "Desativado: travessa deitada (horizontal)."
            )
        )
        self.lbl_trav_frontal_pe = QLabel(tr("Orient. Frontal:"))
        self.sec_frentes.form_layout.addRow(self.lbl_trav_frontal_pe, self.chk_travessa_frontal_em_pe)

        self.chk_travessa_traseira_em_pe = QCheckBox(tr("Traseira em pé (vertical)"))
        self.chk_travessa_traseira_em_pe.setChecked(False)
        self.chk_travessa_traseira_em_pe.setToolTip(
            tr(
                "Ativado: travessa traseira fica em pé (vertical).\n"
                "Desativado: travessa deitada (horizontal)."
            )
        )
        self.lbl_trav_traseira_pe = QLabel(tr("Orient. Traseira:"))
        self.sec_frentes.form_layout.addRow(self.lbl_trav_traseira_pe, self.chk_travessa_traseira_em_pe)

        self.sp_recuo_porta_topo = QSpinBox()
        self.sp_recuo_porta_topo.setRange(0, 200)
        self.sp_recuo_porta_topo.setValue(50)
        self.sp_recuo_porta_topo.setSuffix(" mm")
        self.sp_recuo_porta_topo.setToolTip(
            tr(
                "Rebaixo do topo das portas quando a travessa frontal está em pé.\n"
                "Padrão: 50 mm."
            )
        )
        self.lbl_recuo_porta_topo = QLabel(tr("Rebaixo Portas:"))
        self.sec_frentes.form_layout.addRow(self.lbl_recuo_porta_topo, self.sp_recuo_porta_topo)

        self._travessa_estrutura_widgets = [
            self.lbl_travessa_section,
            self.lbl_larg_trav_frontal, self.sp_larg_travessa_frontal,
            self.lbl_larg_trav_traseira, self.sp_larg_travessa_traseira,
            self.lbl_trav_frontal_pe, self.chk_travessa_frontal_em_pe,
            self.lbl_trav_traseira_pe, self.chk_travessa_traseira_em_pe,
            self.lbl_recuo_porta_topo, self.sp_recuo_porta_topo,
        ]
        for w in self._travessa_estrutura_widgets:
            w.setVisible(False)

        self.chk_travessa_frontal_em_pe.stateChanged.connect(self._on_travessa_frontal_em_pe_changed)
        self.chk_travessa_traseira_em_pe.stateChanged.connect(self._on_travessa_traseira_em_pe_changed)

    # ── Armário Maleiro: conteúdo configurável por vão ────────────────────────

    _PRESETS_INTERIORES = (
        ("vazio", "Vazio"),
        ("prateleiras", "Prateleiras"),
        ("gavetas", "Gavetas"),
        ("cabideiro", "Cabideiro"),
        ("misto", "Misto"),
        ("personalizado", "Personalizado"),
    )

    def _maleiro_plan_params(self) -> dict:
        """Parâmetros geométricos atuais para planejar os vãos internos."""
        esp_mm = 15.0
        if hasattr(self, "cb_espessura"):
            try:
                esp_mm = float(self.cb_espessura.currentText().split()[0])
            except (ValueError, IndexError):
                pass
        return {
            "largura_mm": float(self.sp_largura.value()) if hasattr(self, "sp_largura") else 2000.0,
            "esp_mm": esp_mm,
            "esp_tamponamento_mm": 18.0,
            "num_caixas": self.sp_num_caixas.value(),
            "modo_caixaria": str(self.cb_modo_caixaria.currentData() or "isoladas"),
            "passo_vao_mm": self.sp_passo_vao.value(),
        }

    def _on_maleiro_layout_changed(self, *_args) -> None:
        """Recria as linhas quando caixas, modo, passo ou largura mudam."""
        if getattr(self, "_current_selected_tipo", "") != "armario_maleiro_tamponado":
            return
        if getattr(self, "_updating_ui", False) or self._rebuilding_maleiro_rows:
            return
        self._refresh_maleiro_interiores_rows(sync_from_widgets=True)

    def _config_from_maleiro_row(self, row: dict) -> dict:
        cfg = {
            "num_prateleiras": int(row["sp_prat"].value()),
            "num_gavetas": int(row["sp_gav"].value()),
            "cabideiro": bool(row["chk_cab"].isChecked()),
        }
        cfg["conteudo"] = config_interior_padrao(
            cfg["num_prateleiras"], cfg["num_gavetas"], cfg["cabideiro"]
        )["conteudo"]
        return cfg

    def _sincronizar_config_maleiro(self) -> None:
        for row in self._maleiro_interiores_rows:
            idx = row["indice"]
            if idx < len(self._maleiro_interiores_config):
                self._maleiro_interiores_config[idx] = self._config_from_maleiro_row(row)

    def _set_maleiro_row_config(self, row: dict, cfg: dict) -> None:
        self._rebuilding_maleiro_rows = True
        try:
            row["sp_prat"].setValue(max(0, min(6, int(cfg.get("num_prateleiras", 0)))))
            row["sp_gav"].setValue(max(0, min(6, int(cfg.get("num_gavetas", 0)))))
            row["chk_cab"].setChecked(bool(cfg.get("cabideiro", False)))
            conteudo = str(cfg.get("conteudo", "personalizado"))
            idx = row["combo"].findData(conteudo)
            row["combo"].setCurrentIndex(idx if idx >= 0 else row["combo"].findData("personalizado"))
        finally:
            self._rebuilding_maleiro_rows = False

    def _criar_linha_maleiro(self, descritor: dict, cfg: dict) -> dict:
        frame = QWidget()
        lay = QHBoxLayout(frame)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        lbl = QLabel(descritor["rotulo"])
        lbl.setMinimumWidth(165)
        combo = QComboBox()
        for dado, rotulo in self._PRESETS_INTERIORES:
            combo.addItem(tr(rotulo), dado)
        sp_prat = QSpinBox()
        sp_prat.setRange(0, 6)
        sp_prat.setToolTip(tr("Prateleiras neste vão"))
        sp_gav = QSpinBox()
        sp_gav.setRange(0, 6)
        sp_gav.setToolTip(tr("Gavetas neste vão"))
        chk_cab = QCheckBox(tr("Cabideiro"))

        row = {
            "indice": descritor["indice"],
            "frame": frame,
            "combo": combo,
            "sp_prat": sp_prat,
            "sp_gav": sp_gav,
            "chk_cab": chk_cab,
        }
        self._set_maleiro_row_config(row, cfg)

        combo.currentIndexChanged.connect(lambda *_a, r=row: self._on_maleiro_preset_changed(r))
        sp_prat.valueChanged.connect(lambda *_a, r=row: self._on_maleiro_row_changed(r))
        sp_gav.valueChanged.connect(lambda *_a, r=row: self._on_maleiro_row_changed(r))
        chk_cab.toggled.connect(lambda *_a, r=row: self._on_maleiro_row_changed(r))

        lay.addWidget(lbl)
        lay.addWidget(combo)
        lay.addWidget(QLabel(tr("P:")))
        lay.addWidget(sp_prat)
        lay.addWidget(QLabel(tr("G:")))
        lay.addWidget(sp_gav)
        lay.addWidget(chk_cab)
        self.vbox_maleiro_interiores.addWidget(frame)
        return row

    def _on_maleiro_preset_changed(self, row: dict) -> None:
        if self._rebuilding_maleiro_rows:
            return
        conteudo = str(row["combo"].currentData() or "personalizado")
        if conteudo == "personalizado":
            return
        valores = {
            "vazio": (0, 0, False),
            "prateleiras": (2, 0, False),
            "gavetas": (0, 2, False),
            "cabideiro": (0, 0, True),
            "misto": (2, 0, True),
        }
        n_prat, n_gav, tem_cab = valores.get(conteudo, (0, 0, False))
        self._rebuilding_maleiro_rows = True
        try:
            row["sp_prat"].setValue(n_prat)
            row["sp_gav"].setValue(n_gav)
            row["chk_cab"].setChecked(tem_cab)
        finally:
            self._rebuilding_maleiro_rows = False
        self._sincronizar_config_maleiro()

    def _on_maleiro_row_changed(self, row: dict, *_args) -> None:
        if self._rebuilding_maleiro_rows:
            return
        idx = row["combo"].findData("personalizado")
        if idx >= 0 and row["combo"].currentIndex() != idx:
            row["combo"].setCurrentIndex(idx)
        self._sincronizar_config_maleiro()

    def _on_maleiro_aplicar_todos(self) -> None:
        if not self._maleiro_interiores_rows:
            return
        base = self._config_from_maleiro_row(self._maleiro_interiores_rows[0])
        for row in self._maleiro_interiores_rows:
            self._set_maleiro_row_config(row, base)
        self._sincronizar_config_maleiro()

    def _on_maleiro_limpar_todos(self) -> None:
        base = config_interior_padrao(0, 0, False)
        for row in self._maleiro_interiores_rows:
            self._set_maleiro_row_config(row, base)
        self._sincronizar_config_maleiro()

    def _refresh_maleiro_interiores_rows(self, sync_from_widgets: bool = True) -> None:
        """Recria as linhas conforme os vãos atuais, sem reconstruir a geometria 3D."""
        if not hasattr(self, "vbox_maleiro_interiores"):
            return

        if sync_from_widgets:
            self._sincronizar_config_maleiro()

        while self.vbox_maleiro_interiores.count() > 1:
            item = self.vbox_maleiro_interiores.takeAt(1)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._maleiro_interiores_rows = []

        descritores = planejar_vaos_maleiro(**self._maleiro_plan_params())
        if not descritores:
            self._maleiro_interiores_config = []
            return

        if not self._maleiro_interiores_config:
            self._maleiro_interiores_config = [config_interior_padrao(2, 0, False)]
        base = dict(self._maleiro_interiores_config[0])
        while len(self._maleiro_interiores_config) < len(descritores):
            self._maleiro_interiores_config.append(dict(base))
        self._maleiro_interiores_config = self._maleiro_interiores_config[:len(descritores)]

        for descritor, cfg in zip(descritores, self._maleiro_interiores_config):
            self._maleiro_interiores_rows.append(self._criar_linha_maleiro(descritor, cfg))

    def _on_qtd_elem_changed_update_lado_porta(self, num_portas: int) -> None:
        """Atualiza a visibilidade de Lado da Porta Única/Isolada conforme quantidade de portas."""
        if not hasattr(self, "cb_lado_porta_armario"):
            return
        tipo = getattr(self, "_current_selected_tipo", "")
        has_porta_arm = getattr(self, "_current_has_porta_arm", False)
        vis = should_show_lado_porta_armario(tipo, has_porta_arm, int(num_portas))
        self.lbl_lado_porta_armario.setVisible(vis)
        self.cb_lado_porta_armario.setVisible(vis)

    def _on_travessa_frontal_em_pe_changed(self, *_args) -> None:
        """Exibe Rebaixo Portas apenas quando módulo tem travessas e a frontal está em pé."""
        has_trav = getattr(self, "_current_has_travessa", False)
        em_pe = self.chk_travessa_frontal_em_pe.isChecked()
        vis = bool(has_trav and em_pe)
        self.lbl_recuo_porta_topo.setVisible(vis)
        self.sp_recuo_porta_topo.setVisible(vis)

    def _get_espessura_travessa_traseira_mm(self) -> int:
        """Retorna a espessura efetiva da travessa traseira em milímetros."""
        try:
            if hasattr(self, "cb_espessura_travessas"):
                txt_tr = self.cb_espessura_travessas.currentText()
                if "mm" in txt_tr.lower():
                    return int(round(float(txt_tr.split()[0])))
            if hasattr(self, "cb_espessura"):
                txt_cx = self.cb_espessura.currentText()
                if "mm" in txt_cx.lower():
                    return int(round(float(txt_cx.split()[0])))
        except (ValueError, IndexError):
            pass
        return 15

    def _sync_recuo_fundo_state(self) -> None:
        """Sincroniza habilitação e valor de sp_recuo_fundo com tipo de fundo e travessa traseira em pé."""
        idx = self.cb_tipo_fundo.currentIndex()
        has_trav = getattr(self, "_current_has_travessa", False)
        trav_traseira_pe = (
            has_trav
            and hasattr(self, "chk_travessa_traseira_em_pe")
            and self.chk_travessa_traseira_em_pe.isChecked()
        )
        if idx == 0:  # Canal / Rasgo
            self.cb_esp_fundo.setEnabled(True)
            self.sp_prof_rasgo.setEnabled(True)
            if trav_traseira_pe:
                if not getattr(self, "_recuo_fundo_locked_by_travessa", False):
                    self._recuo_fundo_before_travessa_lock = self.sp_recuo_fundo.value()
                esp_trav = self._get_espessura_travessa_traseira_mm()
                self.sp_recuo_fundo.blockSignals(True)
                self.sp_recuo_fundo.setValue(esp_trav)
                self.sp_recuo_fundo.blockSignals(False)
                self.sp_recuo_fundo.setEnabled(False)
                self._recuo_fundo_locked_by_travessa = True
            else:
                if getattr(self, "_recuo_fundo_locked_by_travessa", False):
                    prev = getattr(self, "_recuo_fundo_before_travessa_lock", int(DEFAULT_RECUO_FUNDO_MM))
                    self.sp_recuo_fundo.blockSignals(True)
                    self.sp_recuo_fundo.setValue(int(prev))
                    self.sp_recuo_fundo.blockSignals(False)
                    self._recuo_fundo_locked_by_travessa = False
                self.sp_recuo_fundo.setEnabled(True)
        elif idx == 1:  # Sobreposto
            self.cb_esp_fundo.setEnabled(True)
            self.sp_recuo_fundo.setEnabled(False)
            self.sp_prof_rasgo.setEnabled(False)
            self._recuo_fundo_locked_by_travessa = False
        else:  # Sem Fundo
            self.cb_esp_fundo.setEnabled(False)
            self.sp_recuo_fundo.setEnabled(False)
            self.sp_prof_rasgo.setEnabled(False)
            self._recuo_fundo_locked_by_travessa = False

    def _on_travessa_traseira_em_pe_changed(self, *_args) -> None:
        self._sync_recuo_fundo_state()

    def _on_tipo_fundo_changed(self) -> None:
        self._sync_recuo_fundo_state()


# Aliases
SidebarFrontsMixin = SidebarFrentesMixin

