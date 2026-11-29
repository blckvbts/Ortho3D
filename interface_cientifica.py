
import os
import sys
import time

os.environ["QT_API"] = "pyside6"

import numpy as np
import pandas as pd
import pyvista as pv

from pathlib import Path
from datetime import datetime

from PySide6.QtCore import (
    Qt,
    QProcess,
    Signal
)

from PySide6.QtGui import QPixmap

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QTabWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QGroupBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QProgressBar,
    QPlainTextEdit,
    QFileDialog,
    QMessageBox,
    QSplitter,
    QScrollArea
)

from gerenciador_opengl import VisualizadorSeguro as QtInteractor

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg
)

from modelagem import Ortho3D

from validation import (
    analisar_malha,
    qualidade_triangulos
)

from report import salvar_relatorio


if getattr(sys, "frozen", False):
    PASTA_PROJETO = Path(sys.executable).resolve().parent
else:
    PASTA_PROJETO = Path(__file__).resolve().parent

PASTA_RESULTADOS = PASTA_PROJETO / "resultados"


# ======================================
# REUTILIZACAO DA INTERFACE ANTERIOR
# ======================================

class ModelagemIntegrada(Ortho3D):

    modelo_atualizado = Signal()

    def gerar_modelo(self):

        inicio = time.perf_counter()

        super().gerar_modelo()

        self.tempo_modelagem = (
            time.perf_counter() - inicio
        )

        self.modelo_atualizado.emit()


# ======================================
# JANELA CIENTIFICA
# ======================================

class Ortho3DCientifico(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Ortho3D - Scientific Designer"
        )

        self.resize(1500, 900)

        self.validacao_1 = None
        self.validacao_2 = None
        self.tabela_experimentos = None

        self.processo = None
        self.buffer_terminal = ""

        # ==============================
        # ESTRUTURA PRINCIPAL
        # ==============================

        central = QWidget()

        self.setCentralWidget(central)

        layout = QVBoxLayout(central)

        titulo = QLabel("Ortho3D")

        titulo.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #50d1d1;
        """)

        layout.addWidget(titulo)

        subtitulo = QLabel(
            "Modelagem paramétrica e análise "
            "científica de órteses"
        )

        layout.addWidget(subtitulo)

        # ==============================
        # ABAS
        # ==============================

        self.abas = QTabWidget()

        layout.addWidget(self.abas)

        self.modelagem = ModelagemIntegrada()

        self.abas.addTab(
            self.modelagem,
            "Modelagem 3D"
        )

        self.criar_aba_analise()

        self.criar_aba_experimentos()

        self.criar_aba_relatorios()

        self.aplicar_estilo()

        self.modelagem.modelo_atualizado.connect(
            self.invalidar_analise
        )

        self.abas.currentChanged.connect(
            self.aba_alterada
        )

        self.carregar_experimentos()

        self.statusBar().showMessage(
            "Ortho3D Scientific Designer iniciado."
        )

    # ==================================
    # ABA DE ANALISE GEOMETRICA
    # ==================================

    def criar_aba_analise(self):

        aba = QWidget()

        layout = QVBoxLayout(aba)

        titulo = QLabel(
            "Análise geométrica avançada"
        )

        titulo.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        layout.addWidget(titulo)

        controles = QHBoxLayout()

        self.botao_analisar = QPushButton(
            "Analisar modelo atual"
        )

        self.botao_analisar.clicked.connect(
            self.analisar_modelo
        )

        controles.addWidget(
            self.botao_analisar
        )

        self.modo_analise = QComboBox()

        self.modo_analise.addItems([
            "Órtese completa",
            "Metade 1",
            "Metade 2",
            "Vista explodida"
        ])

        self.modo_analise.currentIndexChanged.connect(
            self.visualizar_qualidade
        )

        controles.addWidget(
            self.modo_analise
        )

        layout.addLayout(controles)

        # ==============================
        # INDICADORES
        # ==============================

        indicadores = QGridLayout()

        self.indicador_qualidade = (
            self.criar_indicador(
                "Qualidade média"
            )
        )

        self.indicador_degeneradas = (
            self.criar_indicador(
                "Faces degeneradas"
            )
        )

        self.indicador_arestas = (
            self.criar_indicador(
                "Arestas problemáticas"
            )
        )

        self.indicador_estado = (
            self.criar_indicador(
                "Estado geométrico"
            )
        )

        indicadores.addWidget(
            self.indicador_qualidade[0],
            0, 0
        )

        indicadores.addWidget(
            self.indicador_degeneradas[0],
            0, 1
        )

        indicadores.addWidget(
            self.indicador_arestas[0],
            0, 2
        )

        indicadores.addWidget(
            self.indicador_estado[0],
            0, 3
        )

        layout.addLayout(indicadores)

        # ==============================
        # TABELA E VISUALIZADOR
        # ==============================

        divisor = QSplitter(
            Qt.Orientation.Horizontal
        )

        self.tabela_analise = QTableWidget()

        self.tabela_analise.setColumnCount(3)

        self.tabela_analise.setHorizontalHeaderLabels([
            "Propriedade",
            "Metade 1",
            "Metade 2"
        ])

        self.tabela_analise.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabela_analise.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        divisor.addWidget(
            self.tabela_analise
        )

        self.plotter_analise = QtInteractor(
            aba
        )

        self.plotter_analise.set_background(
            "#111820"
        )

        divisor.addWidget(
            self.plotter_analise.interactor
        )

        divisor.setSizes([500, 800])

        layout.addWidget(divisor, stretch=1)

        self.abas.addTab(
            aba,
            "Análise geométrica"
        )

    # ==================================
    # CRIACAO DOS INDICADORES
    # ==================================

    def criar_indicador(self, titulo):

        grupo = QGroupBox(titulo)

        layout = QVBoxLayout(grupo)

        valor = QLabel("--")

        valor.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        valor.setStyleSheet("""
            font-size: 25px;
            font-weight: bold;
            color: #50d1d1;
        """)

        layout.addWidget(valor)

        return grupo, valor

    # ==================================
    # INVALIDAR ANALISE ANTERIOR
    # ==================================

    def invalidar_analise(self):

        self.validacao_1 = None
        self.validacao_2 = None

        self.tabela_analise.setRowCount(0)

        for indicador in [

            self.indicador_qualidade,

            self.indicador_degeneradas,

            self.indicador_arestas,

            self.indicador_estado

        ]:

            indicador[1].setText("--")

        self.plotter_analise.clear()

        self.texto_relatorio.clear()

    # ==================================
    # VERIFICAR MODELO ATUAL
    # ==================================

    def modelo_disponivel(self):

        m = self.modelagem

        if m.metade_1 is None:
            return False

        if m.metade_2 is None:
            return False

        if m.parametros is None:
            return False

        # Impede analisar um modelo antigo
        # apos alterar os campos geometricos

        return (
            m.obter_parametros()
            == m.parametros
        )

    # ==================================
    # ANALISAR MODELO
    # ==================================

    def analisar_modelo(self):

        if not self.modelo_disponivel():

            QMessageBox.warning(
                self,
                "Modelo desatualizado",
                "Gere um modelo com os parâmetros atuais."
            )

            return

        try:

            inicio = time.perf_counter()

            self.validacao_1 = analisar_malha(
                self.modelagem.metade_1
            )

            self.validacao_2 = analisar_malha(
                self.modelagem.metade_2
            )

            self.tempo_analise = (
                time.perf_counter() - inicio
            )

            self.preencher_tabela_analise()

            self.atualizar_indicadores()

            self.visualizar_qualidade()

            self.atualizar_relatorio()

            self.statusBar().showMessage(
                "Análise geométrica concluída."
            )

        except Exception as erro:

            QMessageBox.critical(
                self,
                "Erro na análise",
                str(erro)
            )

    # ==================================
    # TABELA DE VALIDACAO
    # ==================================

    def preencher_tabela_analise(self):

        v1 = self.validacao_1

        v2 = self.validacao_2

        propriedades = list(v1.keys())

        self.tabela_analise.setRowCount(
            len(propriedades)
        )

        for linha, chave in enumerate(
            propriedades
        ):

            valores = [

                chave.replace("_", " ").capitalize(),

                self.formatar_valor(v1[chave]),

                self.formatar_valor(v2[chave])
            ]

            for coluna, valor in enumerate(
                valores
            ):

                item = QTableWidgetItem(
                    str(valor)
                )

                self.tabela_analise.setItem(
                    linha,
                    coluna,
                    item
                )

    def formatar_valor(self, valor):

        if isinstance(valor, (bool, np.bool_)):

            return "Sim" if valor else "Não"

        if isinstance(valor, (float, np.floating)):

            return f"{valor:.4f}"

        return str(valor)

    # ==================================
    # INDICADORES GEOMETRICOS
    # ==================================

    def atualizar_indicadores(self):

        v1 = self.validacao_1

        v2 = self.validacao_2

        total_faces = (
            v1["faces"] + v2["faces"]
        )

        qualidade = (

            v1["qualidade_media"] * v1["faces"]

            + v2["qualidade_media"] * v2["faces"]

        ) / total_faces

        degeneradas = (

            v1["faces_degeneradas"]

            + v2["faces_degeneradas"]
        )

        arestas = (

            v1["arestas_abertas"]

            + v2["arestas_abertas"]

            + v1["arestas_nao_manifold"]

            + v2["arestas_nao_manifold"]
        )

        aprovada = (

            self.modelagem.dados["valida"]

            and v1["aprovada"]

            and v2["aprovada"]
        )

        self.indicador_qualidade[1].setText(
            f"{qualidade:.4f}"
        )

        self.indicador_degeneradas[1].setText(
            str(degeneradas)
        )

        self.indicador_arestas[1].setText(
            str(arestas)
        )

        self.indicador_estado[1].setText(

            "Aprovado"

            if aprovada

            else "Reprovado"
        )

    # ==================================
    # MAPA DE QUALIDADE TRIANGULAR
    # ==================================

    def converter_qualidade(self, malha):

        faces = np.column_stack([

            np.full(
                len(malha.faces),
                3,
                dtype=np.int64
            ),

            malha.faces

        ]).ravel()

        modelo = pv.PolyData(
            malha.vertices,
            faces
        )

        modelo.cell_data["Qualidade"] = (
            qualidade_triangulos(malha)
        )

        return modelo

    def visualizar_qualidade(self, *_):

        if self.validacao_1 is None:
            return

        if not self.modelo_disponivel():
            return

        self.plotter_analise.clear()

        self.plotter_analise.add_axes()

        m1 = self.modelagem.metade_1.copy()

        m2 = self.modelagem.metade_2.copy()

        modo = self.modo_analise.currentIndex()

        if modo == 3:

            deslocamento = max(

                self.modelagem.parametros[
                    "profundidade_pulso"
                ],

                self.modelagem.parametros[
                    "profundidade_superior"
                ]

            ) * 0.6

            m1.apply_translation([
                0, deslocamento, 0
            ])

            m2.apply_translation([
                0, -deslocamento, 0
            ])

        if modo == 1:

            malhas = [m1]

        elif modo == 2:

            malhas = [m2]

        else:

            malhas = [m1, m2]

        for i, malha in enumerate(malhas):

            modelo = self.converter_qualidade(
                malha
            )

            self.plotter_analise.add_mesh(

                modelo,

                scalars="Qualidade",

                preference="cell",

                cmap="RdYlGn",

                clim=[0, 1],

                show_edges=True,

                edge_color="#303030",

                show_scalar_bar=(i == 0),

                scalar_bar_args={
                    "title": "Qualidade triangular"
                }
            )

        self.plotter_analise.view_isometric()

        self.plotter_analise.reset_camera()

        self.plotter_analise.render()

    # ==================================
    # ABA DE EXPERIMENTOS
    # ==================================

    def criar_aba_experimentos(self):

        aba = QWidget()

        layout = QVBoxLayout(aba)

        titulo = QLabel(
            "Experimentos computacionais"
        )

        titulo.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        layout.addWidget(titulo)

        controles = QHBoxLayout()

        self.botao_experimentos = QPushButton(
            "Executar 10 experimentos"
        )

        self.botao_experimentos.clicked.connect(
            self.executar_experimentos
        )

        controles.addWidget(
            self.botao_experimentos
        )

        self.botao_carregar = QPushButton(
            "Carregar resultados"
        )

        self.botao_carregar.clicked.connect(
            self.carregar_experimentos
        )

        controles.addWidget(
            self.botao_carregar
        )

        layout.addLayout(controles)

        self.progresso = QProgressBar()

        self.progresso.setRange(0, 10)

        self.progresso.setValue(0)

        layout.addWidget(self.progresso)

        self.terminal = QPlainTextEdit()

        self.terminal.setReadOnly(True)

        self.terminal.setMaximumHeight(150)

        layout.addWidget(self.terminal)

        self.tabela_resultados = QTableWidget()

        self.tabela_resultados.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        layout.addWidget(
            self.tabela_resultados
        )

        # ==============================
        # SELECAO DO GRAFICO
        # ==============================

        self.tipo_grafico = QComboBox()

        self.metricas = {

            "Economia de material (%)":
                "economia",

            "Volume vazado (cm³)":
                "volume_vazado",

            "Massa estimada (g)":
                "massa",

            "Qualidade triangular":
                "qualidade_media",

            "Tempo de processamento (s)":
                "tempo",

            "Quantidade de faces":
                "faces",

            "Área vazada (%)":
                "area_vazada"
        }

        self.tipo_grafico.addItems(
            list(self.metricas.keys())
        )

        self.tipo_grafico.currentIndexChanged.connect(
            self.atualizar_grafico
        )

        layout.addWidget(
            self.tipo_grafico
        )

        self.figura = Figure(
            figsize=(10, 4)
        )

        self.canvas = FigureCanvasQTAgg(
            self.figura
        )

        layout.addWidget(
            self.canvas,
            stretch=1
        )

        self.abas.addTab(
            aba,
            "Experimentos"
        )

    # ==================================
    # EXECUCAO EM PROCESSO SEPARADO
    # ==================================

    def executar_experimentos(self):

        if self.processo is not None:
            return

        resposta = QMessageBox.question(

            self,

            "Executar experimentos",

            "Os resultados anteriores poderão "
            "ser substituídos. Continuar?",

            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if resposta != QMessageBox.StandardButton.Yes:
            return

        self.terminal.clear()

        self.buffer_terminal = ""

        self.progresso.setValue(0)

        self.botao_experimentos.setEnabled(False)

        self.botao_carregar.setEnabled(False)

        self.processo = QProcess(self)

        self.processo.setWorkingDirectory(
            str(PASTA_PROJETO)
        )

        self.processo.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )

        self.processo.readyReadStandardOutput.connect(
            self.ler_saida
        )

        self.processo.finished.connect(
            self.experimentos_finalizados
        )

        self.processo.errorOccurred.connect(
            self.erro_processo
        )

        # Usa o mesmo Python do ambiente virtual
        # -u desativa o buffer de saida

        if getattr(sys, "frozen", False):
            
            self.processo.start(
                sys.executable,
                    ["--experimentos"]
            )
            
        else:
            self.processo.start(
                sys.executable,
                [
                    "-u",
                    str(PASTA_PROJETO / "main.py"),
                    "--experimentos"
                ]
            )

    # ==================================
    # SAIDA DO TERMINAL
    # ==================================

    def ler_saida(self):

        if self.processo is None:
            return

        dados = bytes(
            self.processo.readAllStandardOutput()
        )

        texto = dados.decode(
            "utf-8",
            errors="replace"
        )

        self.buffer_terminal += texto

        self.terminal.moveCursor(
            self.terminal.textCursor().MoveOperation.End
        )

        self.terminal.insertPlainText(texto)

        linhas = self.buffer_terminal.splitlines()

        concluidos = sum(

            linha.startswith("Aprovada:")

            or linha.startswith("Erro em T")

            for linha in linhas
        )

        self.progresso.setValue(
            min(concluidos, 10)
        )

    # ==================================
    # FINALIZACAO DOS EXPERIMENTOS
    # ==================================

    def experimentos_finalizados(
        self,
        codigo,
        estado
    ):

        self.ler_saida()

        self.botao_experimentos.setEnabled(True)

        self.botao_carregar.setEnabled(True)

        if codigo == 0 and estado == QProcess.ExitStatus.NormalExit:

            self.progresso.setValue(10)

            self.carregar_experimentos()

            self.statusBar().showMessage(
                "Execução dos experimentos concluída."
            )

        else:

            QMessageBox.warning(
                self,
                "Experimentos",
                "O processo terminou com erro. "
                "Consulte o terminal."
            )

        processo = self.processo

        self.processo = None

        if processo is not None:
            processo.deleteLater()

    def erro_processo(self, erro):

        if self.processo is None:
            return

        self.terminal.appendPlainText(
            self.processo.errorString()
        )

        if erro == QProcess.ProcessError.FailedToStart:

            processo = self.processo

            self.processo = None

            processo.deleteLater()

            self.botao_experimentos.setEnabled(True)

            self.botao_carregar.setEnabled(True)

    # ==================================
    # CARREGAMENTO DO CSV
    # ==================================

    def carregar_experimentos(self, *_):

        arquivo = (

            PASTA_RESULTADOS

            / "experimentos.csv"
        )

        if not arquivo.exists():

            self.terminal.appendPlainText(
                "Nenhum resultado encontrado."
            )

            return

        try:

            tabela = pd.read_csv(

                arquivo,

                sep=";",

                decimal=",",

                encoding="utf-8-sig"
            )

            self.tabela_experimentos = tabela

            self.tabela_resultados.setRowCount(
                len(tabela)
            )

            self.tabela_resultados.setColumnCount(
                len(tabela.columns)
            )

            self.tabela_resultados.setHorizontalHeaderLabels(
                list(tabela.columns)
            )

            for linha in range(len(tabela)):

                for coluna in range(
                    len(tabela.columns)
                ):

                    valor = tabela.iloc[
                        linha, coluna
                    ]

                    item = QTableWidgetItem(
                        self.formatar_valor(valor)
                    )

                    self.tabela_resultados.setItem(
                        linha,
                        coluna,
                        item
                    )

            self.tabela_resultados.resizeColumnsToContents()

            self.atualizar_grafico()

        except Exception as erro:

            QMessageBox.critical(
                self,
                "Erro ao carregar resultados",
                str(erro)
            )

    # ==================================
    # GRAFICOS INTERATIVOS
    # ==================================

    def atualizar_grafico(self, *_):

        if self.tabela_experimentos is None:
            return

        tabela = self.tabela_experimentos

        titulo = self.tipo_grafico.currentText()

        coluna = self.metricas[titulo]

        self.figura.clear()

        ax = self.figura.add_subplot(111)

        if coluna not in tabela.columns:

            ax.set_title(
                "Dados indisponíveis"
            )

            self.canvas.draw()

            return

        # Seleciona somente testes aprovados

        aprovados = (

            tabela["aprovada"]

            .astype(str)

            .str.lower()

            .eq("true")
        )

        dados = tabela.loc[
            aprovados,
            ["teste", coluna]
        ].copy()

        dados[coluna] = pd.to_numeric(
            dados[coluna],
            errors="coerce"
        )

        dados = dados.dropna()

        self.figura.patch.set_facecolor(
            "#19232d"
        )

        ax.set_facecolor(
            "#111820"
        )

        ax.bar(

            dados["teste"],

            dados[coluna],

            color="#38bfc4"
        )

        ax.set_title(
            titulo,
            color="white"
        )

        ax.set_xlabel(
            "Experimento",
            color="white"
        )

        ax.tick_params(
            colors="white"
        )

        ax.grid(
            axis="y",
            alpha=0.2
        )

        for borda in ax.spines.values():

            borda.set_color(
                "#40525f"
            )

        if coluna == "qualidade_media":

            ax.set_ylim(0, 1)

        elif coluna in [
            "economia",
            "area_vazada"
        ]:

            ax.set_ylim(0, 100)

        self.figura.tight_layout()

        self.canvas.draw()

    # ==================================
    # ABA DE RELATORIOS
    # ==================================

    def criar_aba_relatorios(self):

        aba = QWidget()

        layout = QVBoxLayout(aba)

        titulo = QLabel(
            "Relatório técnico do modelo"
        )

        titulo.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        layout.addWidget(titulo)

        controles = QHBoxLayout()

        botao_atualizar = QPushButton(
            "Gerar relatório atual"
        )

        botao_atualizar.clicked.connect(
            self.analisar_modelo
        )

        controles.addWidget(
            botao_atualizar
        )

        botao_salvar = QPushButton(
            "Exportar TXT e JSON"
        )

        botao_salvar.clicked.connect(
            self.exportar_relatorio
        )

        controles.addWidget(
            botao_salvar
        )

        botao_grafico = QPushButton(
            "Exportar gráfico PNG"
        )

        botao_grafico.clicked.connect(
            self.exportar_grafico
        )

        controles.addWidget(
            botao_grafico
        )

        layout.addLayout(controles)

        self.texto_relatorio = QPlainTextEdit()

        self.texto_relatorio.setReadOnly(True)

        layout.addWidget(
            self.texto_relatorio
        )

        self.abas.addTab(
            aba,
            "Relatórios"
        )

    # ==================================
    # GERAR TEXTO DO RELATORIO
    # ==================================

    def atualizar_relatorio(self):

        if self.validacao_1 is None:
            return

        dados = self.modelagem.dados

        parametros = self.modelagem.parametros

        linhas = [

            "ORTHO3D - RELATÓRIO TÉCNICO",

            "=" * 50,

            datetime.now().strftime(
                "%d/%m/%Y - %H:%M:%S"
            ),

            "",

            "1. PARÂMETROS DO MODELO",

            "-" * 40
        ]

        for chave, valor in parametros.items():

            linhas.append(
                f"{chave}: {valor}"
            )

        linhas.extend([

            "",

            "2. RESULTADOS GEOMÉTRICOS",

            "-" * 40,

            f"Vértices: {dados['vertices']}",

            f"Faces: {dados['faces']}",

            f"Volume sólido: "
            f"{dados['volume_solido']:.4f} cm³",

            f"Volume vazado: "
            f"{dados['volume']:.4f} cm³",

            f"Economia: "
            f"{dados['economia']:.2f}%",

            f"Massa estimada: "
            f"{dados['massa_vazada']:.2f} g",

            f"Tempo da operação de modelagem: "
            f"{self.modelagem.tempo_modelagem:.4f} s",

            f"Tempo da análise avançada: "
            f"{self.tempo_analise:.4f} s",

            "",

            "3. VALIDAÇÃO GEOMÉTRICA"
        ])

        for nome, validacao in [

            ("METADE 1", self.validacao_1),

            ("METADE 2", self.validacao_2)

        ]:

            linhas.extend([
                "",
                nome,
                "-" * 40
            ])

            for chave, valor in validacao.items():

                linhas.append(

                    f"{chave}: "

                    f"{self.formatar_valor(valor)}"
                )

        linhas.extend([

            "",

            "4. LIMITAÇÕES",

            "-" * 40,

            "Protótipo acadêmico experimental.",

            "Sem validação mecânica ou clínica.",

            "Autointerseções não verificadas."
        ])

        self.texto_relatorio.setPlainText(
            "\n".join(linhas)
        )

    # ==================================
    # EXPORTAR RELATORIO
    # ==================================

    def exportar_relatorio(self):

        if not self.modelo_disponivel():

            QMessageBox.warning(
                self,
                "Modelo desatualizado",
                "Gere novamente o modelo."
            )

            return

        # Recalcula para garantir dados atuais

        self.analisar_modelo()

        if self.validacao_1 is None:
            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta do relatório"
        )

        if not pasta:
            return

        destino = Path(pasta) / datetime.now().strftime(
            "Ortho3D_%Y%m%d_%H%M%S"
        )

        try:

            salvar_relatorio(

                self.modelagem.parametros,

                self.modelagem.dados,

                self.validacao_1,

                self.validacao_2,

                self.modelagem.tempo_modelagem,

                destino
            )

            arquivo = destino / "relatorio.txt"

            arquivo.write_text(

                self.texto_relatorio.toPlainText(),

                encoding="utf-8"
            )

            QMessageBox.information(

                self,

                "Relatório exportado",

                f"Arquivos salvos em:\n{destino}"
            )

        except Exception as erro:

            QMessageBox.critical(
                self,
                "Erro na exportação",
                str(erro)
            )

    # ==================================
    # EXPORTAR GRAFICO
    # ==================================

    def exportar_grafico(self):

        if self.tabela_experimentos is None:

            QMessageBox.warning(
                self,
                "Sem resultados",
                "Execute ou carregue os experimentos."
            )

            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar gráfico",

            "grafico_ortho3d.png",

            "Imagem PNG (*.png)"
        )

        if not arquivo:
            return

        if not arquivo.lower().endswith(".png"):
            arquivo += ".png"

        try:

            self.figura.savefig(

                arquivo,

                dpi=300,

                bbox_inches="tight"
            )

            QMessageBox.information(
                self,
                "Exportação",
                "Gráfico salvo com sucesso."
            )

        except Exception as erro:

            QMessageBox.critical(
                self,
                "Erro na exportação",
                str(erro)
            )

    # ==================================
    # ALTERACAO DE ABA
    # ==================================

    def aba_alterada(self, indice):

        if indice == 1:

            if self.modelo_disponivel():

                self.analisar_modelo()

        elif indice == 3:

            if self.modelo_disponivel():

                self.analisar_modelo()

    # ==================================
    # ESTILO VISUAL
    # ==================================

    def aplicar_estilo(self):

        self.setStyleSheet("""

            QMainWindow, QWidget {

                background-color: #19232d;

                color: #e4ebf0;

                font-size: 13px;
            }

            QTabWidget::pane {

                border: 1px solid #40525f;
            }

            QTabBar::tab {

                background-color: #23323d;

                padding: 12px 20px;

                margin-right: 3px;
            }

            QTabBar::tab:selected {

                background-color: #19868c;

                color: white;
            }

            QPushButton {

                background-color: #19868c;

                border-radius: 6px;

                padding: 10px;

                font-weight: bold;
            }

            QPushButton:hover {

                background-color: #25a3aa;
            }

            QPushButton:disabled {

                background-color: #40525f;

                color: #81909a;
            }

            QGroupBox {

                border: 1px solid #40525f;

                border-radius: 8px;

                margin-top: 12px;

                padding-top: 15px;
            }

            QGroupBox::title {

                subcontrol-origin: margin;

                left: 10px;

                color: #50d1d1;
            }

            QTableWidget {

                background-color: #111820;

                gridline-color: #40525f;

                selection-background-color: #19868c;
            }

            QHeaderView::section {

                background-color: #23323d;

                color: white;

                padding: 7px;

                border: 1px solid #40525f;
            }

            QPlainTextEdit {

                background-color: #111820;

                border: 1px solid #40525f;

                font-family: Consolas;
            }

            QComboBox {

                background-color: #111820;

                padding: 7px;

                border: 1px solid #40525f;
            }

            QProgressBar {

                border: 1px solid #40525f;

                border-radius: 5px;

                text-align: center;
            }

            QProgressBar::chunk {

                background-color: #249c8d;
            }

        """)

    # ==================================
    # ENCERRAMENTO
    # ==================================

    def closeEvent(self, event):

        if self.processo is not None:

            resposta = QMessageBox.question(

                self,

                "Experimentos em execução",

                "Interromper os experimentos e sair?"
            )

            if resposta != QMessageBox.StandardButton.Yes:

                event.ignore()

                return

            self.processo.kill()

            self.processo.waitForFinished(3000)

        self.plotter_analise.close()

        self.modelagem.close()

        super().closeEvent(event)

