
import json
import numpy as np
import pyvista as pv

from pathlib import Path
from datetime import datetime

from PySide6.QtCore import (
    Qt,
    QThread,
    Signal
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QDoubleSpinBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QProgressBar,
    QScrollArea,
    QFileDialog,
    QMessageBox
)

from gerenciador_opengl import VisualizadorSeguro as QtInteractor

from interface_cientifica import (
    Ortho3DCientifico
)

from fabricacao import (
    preparar_impressao,
    analisar_suportes,
    exportar_para_impressao
)


# ======================================
# PROCESSAMENTO EM SEGUNDO PLANO
# ======================================

class WorkerFabricacao(QThread):

    progresso = Signal(int)

    mensagem = Signal(str)

    resultado = Signal(object)

    erro = Signal(str)

    def __init__(
        self,
        malhas,
        configuracao,
        parent=None
    ):

        super().__init__(parent)

        self.malhas = malhas

        self.configuracao = configuracao

    def run(self):

        try:

            modelos = []

            relatorios = []

            for i, malha in enumerate(
                self.malhas,
                start=1
            ):

                self.mensagem.emit(
                    f"Analisando metade {i}..."
                )

                modelo, dados = preparar_impressao(

                    malha,

                    **self.configuracao
                )

                modelos.append(modelo)

                relatorios.append(dados)

                self.progresso.emit(
                    i * 50
                )

            self.resultado.emit({

                "modelos": modelos,

                "relatorios": relatorios,

                "configuracao":
                    self.configuracao
            })

        except Exception as erro:

            self.erro.emit(str(erro))


# ======================================
# INTERFACE FINAL
# ======================================

class Ortho3DFinal(Ortho3DCientifico):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Ortho3D - Scientific & Manufacturing Designer"
        )

        self.worker_fabricacao = None

        self.resultado_fabricacao = None

        self.parametros_fabricacao = None

        self.criar_aba_fabricacao()

        self.modelagem.modelo_atualizado.connect(
            self.invalidar_fabricacao
        )

    # ==================================
    # CRIACAO DA ABA
    # ==================================

    def criar_aba_fabricacao(self):

        aba = QWidget()

        layout = QVBoxLayout(aba)

        titulo = QLabel(
            "Preparação para impressão 3D"
        )

        titulo.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #50d1d1;
        """)

        layout.addWidget(titulo)

        conteudo = QHBoxLayout()

        layout.addLayout(
            conteudo,
            stretch=1
        )

        painel = QWidget()

        lateral = QVBoxLayout(painel)

        # ==============================
        # CONFIGURACAO DA IMPRESSORA
        # ==============================

        grupo_impressora = QGroupBox(
            "Configuração da impressora"
        )

        formulario = QFormLayout(
            grupo_impressora
        )

        self.mesa_x = self.campo_fabricacao(
            50, 1000, 220, " mm"
        )

        self.mesa_y = self.campo_fabricacao(
            50, 1000, 220, " mm"
        )

        self.mesa_z = self.campo_fabricacao(
            50, 1000, 250, " mm"
        )

        self.angulo_suporte = (
            self.campo_fabricacao(
                1, 89, 45, "°"
            )
        )

        formulario.addRow(
            "Largura da mesa:",
            self.mesa_x
        )

        formulario.addRow(
            "Profundidade:",
            self.mesa_y
        )

        formulario.addRow(
            "Altura máxima:",
            self.mesa_z
        )

        formulario.addRow(
            "Ângulo limite:",
            self.angulo_suporte
        )

        lateral.addWidget(
            grupo_impressora
        )

        # ==============================
        # FILAMENTO
        # ==============================

        grupo_filamento = QGroupBox(
            "Material e filamento"
        )

        formulario_filamento = QFormLayout(
            grupo_filamento
        )

        self.material_fabricacao = QLabel(
            self.modelagem.material.currentText()
        )

        self.modelagem.material.currentTextChanged.connect(
            self.material_fabricacao.setText
        )

        self.diametro_filamento = QComboBox()

        self.diametro_filamento.addItems([
            "1.75",
            "2.85"
        ])

        self.preco_filamento = (
            self.campo_fabricacao(
                0, 2000, 100, " R$/kg"
            )
        )

        formulario_filamento.addRow(
            "Material:",
            self.material_fabricacao
        )

        formulario_filamento.addRow(
            "Diâmetro (mm):",
            self.diametro_filamento
        )

        formulario_filamento.addRow(
            "Preço:",
            self.preco_filamento
        )

        lateral.addWidget(
            grupo_filamento
        )

        # ==============================
        # VISUALIZACAO
        # ==============================

        grupo_visual = QGroupBox(
            "Visualização"
        )

        visual = QVBoxLayout(
            grupo_visual
        )

        self.metade_fabricacao = QComboBox()

        self.metade_fabricacao.addItems([
            "Metade 1",
            "Metade 2"
        ])

        self.metade_fabricacao.currentIndexChanged.connect(
            self.atualizar_visualizacao_fabricacao
        )

        visual.addWidget(
            self.metade_fabricacao
        )

        self.modo_fabricacao = QComboBox()

        self.modo_fabricacao.addItems([
            "Possíveis suportes",
            "Modelo sólido",
            "Malha triangular"
        ])

        self.modo_fabricacao.currentIndexChanged.connect(
            self.atualizar_visualizacao_fabricacao
        )

        visual.addWidget(
            self.modo_fabricacao
        )

        lateral.addWidget(
            grupo_visual
        )

        # ==============================
        # BOTOES
        # ==============================

        self.botao_preparar = QPushButton(
            "Preparar impressão"
        )

        self.botao_preparar.clicked.connect(
            self.iniciar_fabricacao
        )

        lateral.addWidget(
            self.botao_preparar
        )

        self.botao_exportar_fabricacao = (
            QPushButton(
                "Exportar STL para impressão"
            )
        )

        self.botao_exportar_fabricacao.setEnabled(
            False
        )

        self.botao_exportar_fabricacao.clicked.connect(
            self.exportar_fabricacao
        )

        lateral.addWidget(
            self.botao_exportar_fabricacao
        )

        self.botao_relatorio_fabricacao = (
            QPushButton(
                "Exportar relatório de fabricação"
            )
        )

        self.botao_relatorio_fabricacao.setEnabled(
            False
        )

        self.botao_relatorio_fabricacao.clicked.connect(
            self.exportar_relatorio_fabricacao
        )

        lateral.addWidget(
            self.botao_relatorio_fabricacao
        )

        # ==============================
        # PROGRESSO
        # ==============================

        self.progresso_fabricacao = QProgressBar()

        self.progresso_fabricacao.setRange(
            0, 100
        )

        lateral.addWidget(
            self.progresso_fabricacao
        )

        self.status_fabricacao = QLabel(
            "Aguardando preparação."
        )

        self.status_fabricacao.setWordWrap(True)

        lateral.addWidget(
            self.status_fabricacao
        )

        # ==============================
        # RESULTADOS
        # ==============================

        grupo_resultados = QGroupBox(
            "Resultados de fabricação"
        )

        resultados = QVBoxLayout(
            grupo_resultados
        )

        self.info_fabricacao = QLabel(
            "Nenhuma análise realizada."
        )

        self.info_fabricacao.setWordWrap(True)

        resultados.addWidget(
            self.info_fabricacao
        )

        lateral.addWidget(
            grupo_resultados
        )

        aviso = QLabel(
            "Protótipo acadêmico experimental. "
            "Sem validação mecânica ou clínica."
        )

        aviso.setWordWrap(True)

        aviso.setStyleSheet(
            "color: #9eb4c2;"
        )

        lateral.addWidget(aviso)

        lateral.addStretch()

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setWidget(painel)

        scroll.setFixedWidth(390)

        conteudo.addWidget(scroll)

        # ==============================
        # AREA TRIDIMENSIONAL
        # ==============================

        area_visual = QWidget()

        visual_layout = QVBoxLayout(
            area_visual
        )

        self.plotter_fabricacao = QtInteractor(
            area_visual
        )

        self.plotter_fabricacao.set_background(
            "#111820"
        )

        visual_layout.addWidget(

            self.plotter_fabricacao.interactor,

            stretch=3
        )

        # ==============================
        # TABELA DAS ORIENTACOES
        # ==============================

        self.tabela_orientacoes = QTableWidget()

        self.tabela_orientacoes.setColumnCount(7)

        self.tabela_orientacoes.setHorizontalHeaderLabels([

            "Orientação",

            "Largura",

            "Profundidade",

            "Altura",

            "Área crítica (%)",

            "Cabe na mesa",

            "Custo"
        ])

        self.tabela_orientacoes.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabela_orientacoes.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        visual_layout.addWidget(
            self.tabela_orientacoes,
            stretch=1
        )

        conteudo.addWidget(
            area_visual,
            stretch=1
        )

        self.abas.addTab(
            aba,
            "Fabricação 3D"
        )

        # Alteracoes invalidam os resultados

        for campo in [

            self.mesa_x,

            self.mesa_y,

            self.mesa_z,

            self.angulo_suporte,

            self.preco_filamento

        ]:

            campo.valueChanged.connect(
                self.invalidar_fabricacao
            )

        self.diametro_filamento.currentIndexChanged.connect(
            self.invalidar_fabricacao
        )

        self.modelagem.material.currentTextChanged.connect(
            self.invalidar_fabricacao
        )

    # ==================================
    # CAMPO NUMERICO
    # ==================================

    def campo_fabricacao(
        self,
        minimo,
        maximo,
        valor,
        sufixo
    ):

        campo = QDoubleSpinBox()

        campo.setRange(
            minimo,
            maximo
        )

        campo.setDecimals(2)

        campo.setValue(valor)

        campo.setSuffix(sufixo)

        return campo

    # ==================================
    # CONFIGURACOES ATUAIS
    # ==================================

    def obter_configuracao_fabricacao(self):

        return {

            "mesa": (

                self.mesa_x.value(),

                self.mesa_y.value(),

                self.mesa_z.value()
            ),

            "angulo_limite":
                self.angulo_suporte.value(),

            "densidade":
                self.modelagem.dados["densidade"],

            "diametro_filamento":
                float(
                    self.diametro_filamento.currentText()
                ),

            "preco_kg":
                self.preco_filamento.value()
        }

    # ==================================
    # INVALIDAR RESULTADOS
    # ==================================

    def invalidar_fabricacao(self, *_):

        self.resultado_fabricacao = None

        self.botao_exportar_fabricacao.setEnabled(
            False
        )

        self.botao_relatorio_fabricacao.setEnabled(
            False
        )

        self.info_fabricacao.setText(
            "Gere uma nova análise."
        )

        self.status_fabricacao.setText(
            "Configuração alterada."
        )

        self.progresso_fabricacao.setValue(0)

        self.tabela_orientacoes.setRowCount(0)

        self.plotter_fabricacao.clear()

    # ==================================
    # INICIAR PROCESSAMENTO
    # ==================================

    def iniciar_fabricacao(self):

        if self.worker_fabricacao is not None:
            return

        if not self.modelo_disponivel():

            QMessageBox.warning(

                self,

                "Modelo desatualizado",

                "Gere a órtese com os "
                "parâmetros atuais."
            )

            return

        if not self.modelagem.dados["valida"]:

            QMessageBox.warning(

                self,

                "Malha inválida",

                "Corrija os problemas geométricos."
            )

            return

        self.invalidar_fabricacao()

        configuracao = (
            self.obter_configuracao_fabricacao()
        )

        self.parametros_fabricacao = (
            self.modelagem.parametros.copy()
        )

        self.botao_preparar.setEnabled(False)

        # Bloqueia alteracoes durante a analise

        self.modelagem.setEnabled(False)

        for campo in [

            self.mesa_x,

            self.mesa_y,

            self.mesa_z,

            self.angulo_suporte,

            self.preco_filamento,

            self.diametro_filamento

        ]:

            campo.setEnabled(False)

        self.worker_fabricacao = WorkerFabricacao(

            [

                self.modelagem.metade_1.copy(),

                self.modelagem.metade_2.copy()
            ],

            configuracao,

            self
        )

        self.worker_fabricacao.progresso.connect(
            self.progresso_fabricacao.setValue
        )

        self.worker_fabricacao.mensagem.connect(
            self.status_fabricacao.setText
        )

        self.worker_fabricacao.resultado.connect(
            self.fabricacao_concluida
        )

        self.worker_fabricacao.erro.connect(
            self.erro_fabricacao
        )

        self.worker_fabricacao.finished.connect(
            self.liberar_interface_fabricacao
        )

        self.worker_fabricacao.start()

    # ==================================
    # PROCESSAMENTO CONCLUIDO
    # ==================================

    def fabricacao_concluida(self, resultado):

        self.resultado_fabricacao = resultado

        relatorios = resultado["relatorios"]

        aprovada = all(

            r["validacao"]["aprovada"]

            for r in relatorios
        )

        self.progresso_fabricacao.setValue(100)

        self.botao_exportar_fabricacao.setEnabled(
            aprovada
        )

        self.botao_relatorio_fabricacao.setEnabled(
            True
        )

        if aprovada:

            self.status_fabricacao.setText(
                "Verificações de fabricação aprovadas."
            )

        else:

            self.status_fabricacao.setText(
                "Verificações incompletas ou reprovadas. "
                "Exportação STL bloqueada."
            )

        self.atualizar_visualizacao_fabricacao()

    # ==================================
    # TRATAMENTO DE ERROS
    # ==================================

    def erro_fabricacao(self, mensagem):

        self.status_fabricacao.setText(
            "Erro na preparação."
        )

        QMessageBox.critical(

            self,

            "Erro de fabricação",

            mensagem
        )

    def liberar_interface_fabricacao(self):

        self.botao_preparar.setEnabled(True)

        self.modelagem.setEnabled(True)

        for campo in [

            self.mesa_x,

            self.mesa_y,

            self.mesa_z,

            self.angulo_suporte,

            self.preco_filamento,

            self.diametro_filamento

        ]:

            campo.setEnabled(True)

        if self.worker_fabricacao is not None:

            self.worker_fabricacao.deleteLater()

            self.worker_fabricacao = None

    # ==================================
    # CONVERSAO DA MALHA
    # ==================================

    def converter_fabricacao(self, malha):

        faces = np.column_stack([

            np.full(
                len(malha.faces),
                3,
                dtype=np.int64
            ),

            malha.faces

        ]).ravel()

        return pv.PolyData(

            malha.vertices,

            faces
        )

    # ==================================
    # ATUALIZAR VISUALIZACAO
    # ==================================

    def atualizar_visualizacao_fabricacao(
        self,
        *_
    ):

        if self.resultado_fabricacao is None:
            return

        resultado = self.resultado_fabricacao

        indice = (
            self.metade_fabricacao.currentIndex()
        )

        malha = resultado["modelos"][
            indice
        ].copy()

        dados = resultado["relatorios"][
            indice
        ]

        configuracao = resultado[
            "configuracao"
        ]

        mesa_x, mesa_y, mesa_z = (
            configuracao["mesa"]
        )

        self.plotter_fabricacao.clear()

        self.plotter_fabricacao.add_axes()

        # ==============================
        # MESA DA IMPRESSORA
        # ==============================

        mesa = pv.Plane(

            center=(
                mesa_x / 2,
                mesa_y / 2,
                -0.1
            ),

            direction=(0, 0, 1),

            i_size=mesa_x,

            j_size=mesa_y,

            i_resolution=22,

            j_resolution=22
        )

        self.plotter_fabricacao.add_mesh(

            mesa,

            color="#50616d",

            show_edges=True,

            edge_color="#89949e",

            opacity=0.5
        )

        # ==============================
        # VOLUME DISPONIVEL
        # ==============================

        volume = pv.Box(

            bounds=(

                0, mesa_x,

                0, mesa_y,

                0, mesa_z
            )
        )

        self.plotter_fabricacao.add_mesh(

            volume,

            style="wireframe",

            color="#89949e",

            opacity=0.3
        )

        # ==============================
        # CENTRALIZACAO VISUAL
        # ==============================

        dx = (
            mesa_x - malha.extents[0]
        ) / 2

        dy = (
            mesa_y - malha.extents[1]
        ) / 2

        malha.apply_translation([
            dx, dy, 0
        ])

        modelo = self.converter_fabricacao(
            malha
        )

        modo = (
            self.modo_fabricacao.currentIndex()
        )

        # ==============================
        # MAPA DE SUPORTES
        # ==============================

        if modo == 0:

            suportes = analisar_suportes(

                malha,

                configuracao["angulo_limite"]
            )

            modelo.cell_data["Suportes"] = (

                suportes["mascara"].astype(int)
            )

            self.plotter_fabricacao.add_mesh(

                modelo,

                scalars="Suportes",

                preference="cell",

                cmap=[
                    "#38bfc4",
                    "#e65c42"
                ],

                clim=[0, 1],

                show_scalar_bar=False
            )

            self.plotter_fabricacao.add_legend([

                [
                    "Superficie regular",
                    "#38bfc4"
                ],

                [
                    "Possivel suporte",
                    "#e65c42"
                ]
            ])

        else:

            self.plotter_fabricacao.add_mesh(

                modelo,

                color="#38bfc4",

                show_edges=(modo == 2),

                edge_color="#20343d"
            )

        self.plotter_fabricacao.add_text(

            f"Metade {indice + 1}",

            position="upper_left",

            font_size=13
        )

        self.plotter_fabricacao.view_isometric()

        self.plotter_fabricacao.reset_camera()

        self.plotter_fabricacao.render()

        self.preencher_orientacoes(dados)

        self.atualizar_info_fabricacao(dados)

    # ==================================
    # TABELA DE ORIENTACOES
    # ==================================

    def preencher_orientacoes(self, dados):

        orientacoes = dados[
            "orientacoes_testadas"
        ]

        melhor = dados[
            "melhor_orientacao"
        ]["orientacao"]

        self.tabela_orientacoes.setRowCount(
            len(orientacoes)
        )

        for linha, item in enumerate(
            orientacoes
        ):

            nome = item["orientacao"]

            if nome == melhor:

                nome += " *"

            valores = [

                nome,

                f"{item['largura_mm']:.2f}",

                f"{item['profundidade_mm']:.2f}",

                f"{item['altura_mm']:.2f}",

                f"{item['percentual_critico']:.2f}",

                "Sim"
                if item["cabe_na_impressora"]
                else "Não",

                f"{item['custo']:.4f}"
            ]

            for coluna, valor in enumerate(
                valores
            ):

                self.tabela_orientacoes.setItem(

                    linha,

                    coluna,

                    QTableWidgetItem(valor)
                )

    # ==================================
    # INFORMACOES DE FABRICACAO
    # ==================================

    def atualizar_info_fabricacao(self, dados):

        validacao = dados["validacao"]

        orientacao = dados[
            "melhor_orientacao"
        ]

        filamento = dados["filamento"]

        relatorios = self.resultado_fabricacao[
            "relatorios"
        ]

        massa_total = sum(

            r["filamento"]["massa_g"]

            for r in relatorios
        )

        comprimento_total = sum(

            r["filamento"][
                "comprimento_filamento_m"
            ]

            for r in relatorios
        )

        custo_total = sum(

            r["filamento"][
                "custo_estimado"
            ]

            for r in relatorios
        )

        def estado(valor):

            if valor is None:

                return "Não verificado"

            return "Sim" if valor else "Não"

        texto = (

            "VALIDAÇÃO GEOMÉTRICA\n\n"

            f"Malha fechada: "
            f"{estado(validacao['malha_fechada'])}\n"

            f"Autointerseções: "
            f"{estado(validacao['autointersecoes'])}\n"

            f"Arestas manifold: "
            f"{estado(validacao['arestas_manifold'])}\n"

            f"Vértices manifold: "
            f"{estado(validacao['vertices_manifold'])}\n"

            f"Orientável: "
            f"{estado(validacao['orientavel'])}\n"

            f"Aprovada: "
            f"{estado(validacao['aprovada'])}\n\n"

            "ORIENTAÇÃO SELECIONADA\n\n"

            f"Orientação: "
            f"{orientacao['orientacao']}\n"

            f"Largura: "
            f"{orientacao['largura_mm']:.2f} mm\n"

            f"Profundidade: "
            f"{orientacao['profundidade_mm']:.2f} mm\n"

            f"Altura: "
            f"{orientacao['altura_mm']:.2f} mm\n"

            f"Área crítica: "
            f"{orientacao['percentual_critico']:.2f}%\n\n"

            "MATERIAL DA METADE\n\n"

            f"Massa: "
            f"{filamento['massa_g']:.2f} g\n"

            f"Filamento: "
            f"{filamento['comprimento_filamento_m']:.2f} m\n"

            f"Custo: R$ "
            f"{filamento['custo_estimado']:.2f}\n\n"

            "TOTAL DAS DUAS METADES\n\n"

            f"Massa: {massa_total:.2f} g\n"

            f"Filamento: {comprimento_total:.2f} m\n"

            f"Custo: R$ {custo_total:.2f}\n\n"

            "Estimativas sem suportes ou perdas."
        )

        self.info_fabricacao.setText(texto)

    # ==================================
    # VERIFICAR RESULTADOS ATUAIS
    # ==================================

    def fabricacao_atual(self):

        if self.resultado_fabricacao is None:
            return False

        if not self.modelo_disponivel():
            return False

        if (
            self.modelagem.parametros
            != self.parametros_fabricacao
        ):

            return False

        return (

            self.obter_configuracao_fabricacao()

            == self.resultado_fabricacao[
                "configuracao"
            ]
        )

    # ==================================
    # EXPORTAR STL
    # ==================================

    def exportar_fabricacao(self):

        if not self.fabricacao_atual():

            QMessageBox.warning(

                self,

                "Análise desatualizada",

                "Prepare novamente a impressão."
            )

            return

        resultado = self.resultado_fabricacao

        if not all(

            r["validacao"]["aprovada"]

            for r in resultado["relatorios"]

        ):

            QMessageBox.warning(

                self,

                "Exportação bloqueada",

                "As verificações não foram aprovadas."
            )

            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de impressão"
        )

        if not pasta:
            return

        destino = Path(pasta) / datetime.now().strftime(
            "Ortho3D_impressao_%Y%m%d_%H%M%S"
        )

        try:

            destino.mkdir(
                parents=True,
                exist_ok=False
            )

            for i, modelo in enumerate(

                resultado["modelos"],

                start=1

            ):

                exportar_para_impressao(

                    modelo,

                    resultado["relatorios"][i - 1],

                    f"metade_{i}_impressao.stl",

                    destino
                )

            self.salvar_json_fabricacao(
                destino / "relatorio_fabricacao.json"
            )

            QMessageBox.information(

                self,

                "Exportação concluída",

                f"Arquivos salvos em:\n{destino}"
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro na exportação",

                str(erro)
            )

    # ==================================
    # SALVAR RELATORIO JSON
    # ==================================

    def salvar_json_fabricacao(self, arquivo):

        resultado = self.resultado_fabricacao

        relatorios = resultado["relatorios"]

        relatorio = {

            "projeto": "Ortho3D",

            "data": datetime.now().isoformat(),

            "parametros_modelagem":
                self.parametros_fabricacao,

            "configuracao_impressora":
                resultado["configuracao"],

            "metade_1":
                relatorios[0],

            "metade_2":
                relatorios[1],

            "massa_total_g": sum(

                r["filamento"]["massa_g"]

                for r in relatorios
            ),

            "filamento_total_m": sum(

                r["filamento"][
                    "comprimento_filamento_m"
                ]

                for r in relatorios
            ),

            "custo_total_estimado": sum(

                r["filamento"]["custo_estimado"]

                for r in relatorios
            ),

            "limitacoes": [

                "Prototipo academico experimental.",

                "Sem validacao mecanica ou clinica.",

                "Estimativas sem suportes e perdas.",

                "Orientacao selecionada por heuristica.",

                "Pecas preparadas individualmente."
            ]
        }

        with open(

            arquivo,

            "w",

            encoding="utf-8"

        ) as f:

            json.dump(

                relatorio,

                f,

                indent=4,

                ensure_ascii=False
            )

    # ==================================
    # EXPORTAR SOMENTE RELATORIO
    # ==================================

    def exportar_relatorio_fabricacao(self):

        if not self.fabricacao_atual():

            QMessageBox.warning(

                self,

                "Análise desatualizada",

                "Prepare novamente a impressão."
            )

            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatório",

            "relatorio_fabricacao.json",

            "JSON (*.json)"
        )

        if not arquivo:
            return

        if not arquivo.lower().endswith(".json"):

            arquivo += ".json"

        try:

            self.salvar_json_fabricacao(
                arquivo
            )

            QMessageBox.information(

                self,

                "Relatório",

                "Relatório exportado com sucesso."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro",

                str(erro)
            )

    # ==================================
    # ENCERRAMENTO
    # ==================================

    def closeEvent(self, event):

        if self.worker_fabricacao is not None:

            QMessageBox.warning(

                self,

                "Processamento em andamento",

                "Aguarde a conclusão da análise "
                "antes de fechar o programa."
            )

            event.ignore()

            return

        super().closeEvent(event)

        if event.isAccepted():

            self.plotter_fabricacao.close()

