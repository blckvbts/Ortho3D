
from pathlib import Path

import pandas as pd

from PySide6.QtCore import (
    QThread,
    Signal,
    QUrl,
    Qt
)

from PySide6.QtGui import (
    QDesktopServices,
    QPixmap
)

from PySide6.QtWidgets import (

    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QFormLayout,

    QComboBox,
    QCheckBox,
    QPushButton,

    QLabel,
    QProgressBar,
    QPlainTextEdit,

    QTableWidget,
    QTableWidgetItem,
    QHeaderView,

    QMessageBox,
    QSplitter,
    QScrollArea, QTabWidget, QFileDialog, QAbstractItemView
)

from cientifico.experimentos_anatomicos import (
    executar_experimentos_anatomicos
)


# ==========================================
# THREAD DE PROCESSAMENTO
# ==========================================

class WorkerExperimentosAnatomicos(QThread):

    progresso = Signal(int, int)

    mensagem = Signal(str)

    resultado = Signal(object)

    erro = Signal(str)

    def __init__(

        self,

        tipos,

        sementes,

        exportar_stl=False
    ):

        super().__init__()

        self.tipos = tipos

        self.sementes = sementes

        self.exportar_stl = exportar_stl

    def atualizar_progresso(

        self,

        atual,

        total,

        mensagem
    ):

        self.progresso.emit(
            atual,
            total
        )

        self.mensagem.emit(
            mensagem
        )

    def run(self):

        try:

            tabela, resumo, pasta = (

                executar_experimentos_anatomicos(

                    tipos=self.tipos,

                    sementes=self.sementes,

                    exportar_stl=self.exportar_stl,

                    callback=self.atualizar_progresso
                )
            )

            self.resultado.emit({

                "tabela": tabela,

                "resumo": resumo,

                "pasta": str(pasta)
            })

        except Exception as erro:

            self.erro.emit(
                str(erro)
            )


# ==========================================
# INTERFACE DOS EXPERIMENTOS
# ==========================================

class InterfaceExperimentosAnatomicos(QWidget):

    def __init__(self):

        super().__init__()

        self.worker = None
        self.worker_cientifico = None
        self.gerenciador = None
        self.obter_impressora = None

        self.tabela_resultados = None

        self.pasta_resultados = None

        self.criar_interface()

    # ======================================
    # CONSTRUCAO DA INTERFACE
    # ======================================

    def criar_interface(self):

        layout = QVBoxLayout(self)

        titulo = QLabel(

            "Experimentos Computacionais Anatomicos"
        )

        titulo.setStyleSheet(

            "font-size: 22px;"
            "font-weight: bold;"
            "padding: 8px;"
        )

        layout.addWidget(titulo)

        descricao = QLabel(

            "Analise parametrica dos modelos "
            "de radio distal e cotovelo."
        )

        layout.addWidget(descricao)

        # ==================================
        # CONFIGURACOES
        # ==================================

        grupo = QGroupBox(
            "Configuracoes dos experimentos"
        )

        formulario = QFormLayout(grupo)

        self.tipo = QComboBox()

        self.tipo.addItem(
            "Todos os modelos",
            "todos"
        )

        self.tipo.addItem(
            "Radio distal",
            "radio"
        )

        self.tipo.addItem(
            "Cotovelo",
            "cotovelo"
        )

        formulario.addRow(

            "Modelo:",

            self.tipo
        )

        self.repeticoes = QComboBox()

        self.repeticoes.addItem(

            "1 repeticao - Teste rapido",

            1
        )

        self.repeticoes.addItem(

            "3 repeticoes - Experimento completo",

            3
        )

        formulario.addRow(

            "Repeticoes:",

            self.repeticoes
        )

        self.exportar_stl = QCheckBox(

            "Salvar STL das malhas aprovadas"
        )

        formulario.addRow(
            self.exportar_stl
        )

        layout.addWidget(grupo)

        # ==================================
        # BOTOES
        # ==================================

        botoes = QHBoxLayout()

        self.botao_executar = QPushButton(

            "Executar experimentos"
        )

        self.botao_executar.clicked.connect(
            self.executar
        )

        self.botao_pasta = QPushButton(

            "Abrir pasta de resultados"
        )

        self.botao_pasta.setEnabled(False)

        self.botao_pasta.clicked.connect(
            self.abrir_pasta
        )

        botoes.addWidget(
            self.botao_executar
        )

        botoes.addWidget(
            self.botao_pasta
        )

        layout.addLayout(botoes)

        # ==================================
        # PROGRESSO
        # ==================================

        self.progresso = QProgressBar()

        self.progresso.setRange(
            0,
            100
        )

        self.progresso.setValue(0)

        layout.addWidget(
            self.progresso
        )

        self.status = QLabel(

            "Aguardando execucao."
        )

        layout.addWidget(
            self.status
        )

        # ==================================
        # RESULTADOS
        # ==================================

        painel = QSplitter(
            Qt.Horizontal
        )

        painel_esquerdo = QWidget()

        esquerda = QVBoxLayout(
            painel_esquerdo
        )

        esquerda.addWidget(

            QLabel("Registro de execucao")
        )

        self.log = QPlainTextEdit()

        self.log.setReadOnly(True)

        self.log.setMaximumHeight(180)

        esquerda.addWidget(self.log)

        esquerda.addWidget(

            QLabel("Tabela de resultados")
        )

        self.tabela = QTableWidget()

        self.colunas = [

            ("teste", "Experimento"),

            ("pontos", "Pontos"),

            ("espessura", "Espessura"),

            ("parede", "Parede"),

            ("faces", "Faces"),

            ("economia", "Economia (%)"),

            ("massa", "Massa (g)"),

            ("qualidade_media", "Qualidade"),

            ("tempo_total", "Tempo (s)"),

            ("status", "Validacao")
        ]

        self.tabela.setColumnCount(

            len(self.colunas)
        )

        self.tabela.setHorizontalHeaderLabels(

            [
                rotulo

                for chave, rotulo
                in self.colunas
            ]
        )

        self.tabela.horizontalHeader().setSectionResizeMode(

            QHeaderView.ResizeToContents
        )

        self.tabela.setAlternatingRowColors(
            True
        )

        esquerda.addWidget(self.tabela)

        # ==================================
        # PAINEL DE GRAFICOS
        # ==================================

        painel_direito = QWidget()

        direita = QVBoxLayout(
            painel_direito
        )

        direita.addWidget(

            QLabel("Graficos experimentais")
        )

        self.graficos = QComboBox()

        self.graficos.currentIndexChanged.connect(

            self.mostrar_grafico
        )

        direita.addWidget(
            self.graficos
        )

        self.imagem = QLabel(

            "Execute os experimentos "
            "para visualizar os graficos."
        )

        self.imagem.setAlignment(
            Qt.AlignCenter
        )

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setWidget(
            self.imagem
        )

        direita.addWidget(scroll)

        painel.addWidget(
            painel_esquerdo
        )

        painel.addWidget(
            painel_direito
        )

        painel.setSizes(
            [800, 600]
        )

        layout.addWidget(painel)
        self.criar_painel_cientifico(layout)

    # ======================================
    # VERIFICACAO DE PROCESSAMENTO
    # ======================================

    def ocupado(self):

        return (

            self.worker is not None or self.worker_cientifico is not None
        )

    # ======================================
    # EXECUCAO
    # ======================================

    def executar(self):

        if self.ocupado():

            return

        tipo = self.tipo.currentData()

        if tipo == "todos":

            tipos = [
                "radio",
                "cotovelo"
            ]

        else:

            tipos = [tipo]

        quantidade = (
            self.repeticoes.currentData()
        )

        sementes = [

            42,
            142,
            242

        ][:quantidade]

        self.tabela_resultados = None
        self.pasta_resultados = None
        self.log.clear()

        self.tabela.setRowCount(0)

        self.graficos.clear()

        self.imagem.clear()

        self.progresso.setValue(0)

        self.botao_executar.setEnabled(False)
        self.habilitar_ciencia(False)

        self.botao_pasta.setEnabled(False)

        self.tipo.setEnabled(False)

        self.repeticoes.setEnabled(False)

        self.exportar_stl.setEnabled(False)

        self.status.setText(

            "Executando experimentos..."
        )

        self.worker = WorkerExperimentosAnatomicos(

            tipos,

            sementes,

            self.exportar_stl.isChecked()
        )

        self.worker.progresso.connect(

            self.atualizar_progresso
        )

        self.worker.mensagem.connect(

            self.log.appendPlainText
        )

        self.worker.resultado.connect(

            self.experimentos_concluidos
        )

        self.worker.erro.connect(

            self.tratar_erro
        )

        self.worker.finished.connect(

            self.liberar_interface
        )

        self.worker.start()

    # ======================================
    # ATUALIZACAO DO PROGRESSO
    # ======================================

    def atualizar_progresso(

        self,

        atual,

        total
    ):

        self.progresso.setMaximum(total)

        self.progresso.setValue(atual)

        self.status.setText(

            f"Experimentos: {atual}/{total}"
        )

    # ======================================
    # PREENCHIMENTO DA TABELA
    # ======================================

    def preencher_tabela(self, tabela):

        self.tabela.setSortingEnabled(False)

        self.tabela.setRowCount(
            len(tabela)
        )

        for linha, (_, dados) in enumerate(

            tabela.iterrows()
        ):

            for coluna, (chave, _) in enumerate(

                self.colunas
            ):

                valor = dados.get(chave)

                if pd.isna(valor):

                    texto = "-"

                elif chave in [

                    "economia",
                    "massa",
                    "qualidade_media",
                    "tempo_total"
                ]:

                    texto = f"{valor:.4f}"

                else:

                    texto = str(valor)

                item = QTableWidgetItem(texto)

                item.setFlags(

                    item.flags()

                    & ~Qt.ItemIsEditable
                )

                self.tabela.setItem(

                    linha,
                    coluna,
                    item
                )

        self.tabela.setSortingEnabled(True)

    # ======================================
    # FINALIZACAO
    # ======================================

    def experimentos_concluidos(self, dados):

        self.tabela_resultados = dados["tabela"]

        self.pasta_resultados = Path(

            dados["pasta"]
        )

        self.preencher_tabela(

            self.tabela_resultados
        )

        total = len(
            self.tabela_resultados
        )

        aprovados = int(

            self.tabela_resultados[
                "aprovada"
            ].sum()
        )

        self.status.setText(

            f"Concluido: {aprovados}/{total} "
            "experimentos aprovados."
        )

        self.botao_pasta.setEnabled(True)

        self.carregar_graficos()

        QMessageBox.information(

            self,

            "Experimentos concluidos",

            f"Total de experimentos: {total}\n"

            f"Aprovados: {aprovados}\n"

            f"Nao aprovados: {total-aprovados}\n\n"

            f"Resultados:\n{self.pasta_resultados}"
        )

    # ======================================
    # CARREGAMENTO DOS GRAFICOS
    # ======================================

    def carregar_graficos(self):

        self.graficos.clear()

        pasta = (

            self.pasta_resultados / "graficos"
        )

        for arquivo in sorted(

            pasta.glob("*.png")
        ):

            self.graficos.addItem(

                arquivo.stem,

                str(arquivo)
            )

        if self.graficos.count() == 0:

            self.imagem.setText(

                "Nenhum grafico disponivel. "
                "Verifique a validacao dos modelos."
            )

    def mostrar_grafico(self, indice):

        if indice < 0:

            return

        arquivo = self.graficos.itemData(

            indice
        )

        pixmap = QPixmap(arquivo)

        if pixmap.isNull():

            self.imagem.setText(

                "Erro ao carregar o grafico."
            )

            return

        self.imagem.setPixmap(

            pixmap.scaled(

                750,

                550,

                Qt.KeepAspectRatio,

                Qt.SmoothTransformation
            )
        )

    # ======================================
    # ABRIR PASTA
    # ======================================

    def abrir_pasta(self):

        if self.pasta_resultados is None:

            return

        QDesktopServices.openUrl(

            QUrl.fromLocalFile(

                str(self.pasta_resultados)
            )
        )

    # ======================================
    # TRATAMENTO DE ERROS
    # ======================================

    def tratar_erro(self, mensagem):

        self.status.setText(

            "Erro durante os experimentos."
        )

        self.log.appendPlainText(

            mensagem
        )

        QMessageBox.critical(

            self,

            "Erro",

            mensagem
        )

    def liberar_interface(self):

        self.botao_executar.setEnabled(True)

        self.tipo.setEnabled(True)

        self.repeticoes.setEnabled(True)

        self.exportar_stl.setEnabled(True)

        if self.worker is not None:

            self.worker.deleteLater()

            self.worker = None

        self.habilitar_ciencia(True)

    def criar_painel_cientifico(self, layout):
        barra = QHBoxLayout()
        self.botao_ciencia = QPushButton("Analisar resultados atuais")
        self.botao_csv = QPushButton("Importar CSV experimental")
        self.botao_comparar = QPushButton("Comparar otimizadores do modelo atual")
        self.botao_ciencia.clicked.connect(self.analisar_atual)
        self.botao_csv.clicked.connect(self.importar_csv)
        self.botao_comparar.clicked.connect(self.comparar_atual)
        for botao in (self.botao_ciencia, self.botao_csv, self.botao_comparar):
            barra.addWidget(botao)
        layout.addLayout(barra)
        self.abas_ciencia = QTabWidget()
        self.tabelas_ciencia = {}
        for chave, titulo in (("taxas", "Aprovacao"), ("resumo", "Estatisticas"),
                              ("comparacoes", "Comparacao com referencia"),
                              ("otimizadores", "Otimizadores"), ("brutos", "Medicoes dos otimizadores")):
            tabela = QTableWidget()
            tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
            tabela.setAlternatingRowColors(True)
            self.tabelas_ciencia[chave] = tabela
            self.abas_ciencia.addTab(tabela, titulo)
        layout.addWidget(self.abas_ciencia)
        self.status_ciencia = QLabel("Analise cientifica: aguardando dados.")
        self.status_ciencia.setWordWrap(True)
        layout.addWidget(self.status_ciencia)

    def habilitar_ciencia(self, habilitar):
        for botao in (self.botao_ciencia, self.botao_csv, self.botao_comparar):
            botao.setEnabled(habilitar)

    def analisar_atual(self):
        if self.ocupado():
            return
        if self.tabela_resultados is None:
            QMessageBox.warning(self, "Analise", "Execute os experimentos primeiro.")
            return
        self.iniciar_ciencia("analise", self.tabela_resultados.copy(), self.pasta_resultados / "cientifico")

    def importar_csv(self):
        if self.ocupado():
            return
        arquivo, _ = QFileDialog.getOpenFileName(self, "CSV experimental", "", "CSV (*.csv)")
        if arquivo:
            self.iniciar_ciencia("analise", Path(arquivo), Path(arquivo).parent / "cientifico")

    def comparar_atual(self):
        if self.ocupado():
            return
        if self.gerenciador is None or not self.gerenciador.aprovado():
            QMessageBox.warning(self, "Otimizacao", "Gere e valide um modelo primeiro.")
            return
        mesa, margem = self.obter_impressora()
        from datetime import datetime
        pasta = Path("resultados_otimizacao") / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dados = (self.gerenciador.obter_malhas(), self.gerenciador.obter_nome(), mesa, margem)
        self.iniciar_ciencia("otimizacao", dados, pasta)

    def iniciar_ciencia(self, modo, dados, pasta):
        self.habilitar_ciencia(False)
        self.botao_executar.setEnabled(False)
        self.status_ciencia.setText("Processando " + modo + "...")
        self.worker_cientifico = WorkerCientifico(modo, dados, pasta)
        self.worker_cientifico.resultado.connect(self.ciencia_concluida)
        self.worker_cientifico.erro.connect(self.erro_ciencia)
        self.worker_cientifico.finished.connect(self.liberar_ciencia)
        self.worker_cientifico.start()

    def ciencia_concluida(self, dados):
        if not hasattr(self, "resultados_cientificos_relatorio"):
            self.resultados_cientificos_relatorio = {}
        chave = "otimizacao" if "otimizadores" in dados["tabelas"] else "analise"
        self.resultados_cientificos_relatorio[chave] = dados

        for chave, tabela in dados["tabelas"].items():
            if tabela is None:
                continue
            widget = self.tabelas_ciencia[chave]
            widget.setSortingEnabled(False)
            widget.clear()
            widget.setColumnCount(len(tabela.columns))
            widget.setHorizontalHeaderLabels([str(c) for c in tabela.columns])
            widget.setRowCount(len(tabela))
            for i, linha in enumerate(tabela.itertuples(index=False, name=None)):
                for j, valor in enumerate(linha):
                    item = QTableWidgetItem("" if pd.isna(valor) else str(valor))
                    widget.setItem(i, j, item)
            widget.resizeColumnsToContents()
        for arquivo in dados.get("graficos", []):
            self.graficos.addItem("Cientifico: " + Path(arquivo).stem, str(arquivo))
        self.status_ciencia.setText("Resultados exportados: " + str(dados["pasta"]))

    def erro_ciencia(self, mensagem):
        self.status_ciencia.setText("Falha na analise: " + mensagem)
        QMessageBox.critical(self, "Analise cientifica", mensagem)

    def liberar_ciencia(self):
        self.worker_cientifico.deleteLater()
        self.worker_cientifico = None
        self.habilitar_ciencia(True)
        self.botao_executar.setEnabled(True)


class WorkerCientifico(QThread):
    resultado = Signal(object)
    erro = Signal(str)

    def __init__(self, modo, dados, pasta):
        super().__init__()
        self.modo = modo
        self.dados = dados
        self.pasta = Path(pasta)

    def run(self):
        try:
            if self.modo == "analise":
                from cientifico.analise_cientifica import carregar_resultados, validar_resultados, exportar_analise
                from cientifico.graficos_cientificos import gerar_graficos_cientificos
                tabela = carregar_resultados(self.dados) if isinstance(self.dados, Path) else validar_resultados(self.dados)
                referencias = {}
                if "variavel" in tabela.columns:
                    for tipo, grupo in tabela.groupby("tipo"):
                        base = grupo[grupo["variavel"].astype(str).str.lower().isin(["base", "referencia", "baseline"])]
                        base = base[base["status"] == "APROVADA"]
                        if base["configuracao"].nunique() == 1:
                            referencias[tipo] = base["configuracao"].iloc[0]
                resultado = exportar_analise(tabela, self.pasta, referencias or None)
                graficos = gerar_graficos_cientificos(tabela, self.pasta / "graficos")
                tabelas = {k: resultado[k] for k in ("taxas", "resumo", "comparacoes")}
                if tabelas["comparacoes"] is None:
                    tabelas["comparacoes"] = pd.DataFrame()
            else:
                from cientifico.experimentos_otimizacao import comparar_otimizadores, salvar_comparacao
                malhas, nome, mesa, margem = self.dados
                tabela = pd.concat([comparar_otimizadores(m, nome + " - metade " + str(i), mesa=mesa, margem=margem) for i, m in enumerate(malhas, 1)], ignore_index=True)
                resumo = salvar_comparacao(tabela, self.pasta)
                tabelas = {"otimizadores": resumo, "brutos": tabela}
                graficos = []
            self.resultado.emit({"tabelas": tabelas, "graficos": graficos, "pasta": str(self.pasta.resolve())})
        except Exception as erro:
            self.erro.emit(str(erro))
