
import numpy as np
import pyvista as pv

from gerenciamento.gerenciador_opengl import VisualizadorSeguro as QtInteractor

from PySide6.QtCore import (

    QThread,

    Signal
)

from PySide6.QtWidgets import (

    QWidget,

    QHBoxLayout,

    QVBoxLayout,

    QFormLayout,

    QGroupBox,

    QLabel,

    QDoubleSpinBox,

    QSpinBox,

    QComboBox,

    QPushButton,

    QProgressBar,

    QPlainTextEdit,

    QMessageBox,

    QFileDialog
)

from fabricacao.segmentacao import (

    SegmentadorOrtese,

    exportar_segmentos
)

from fabricacao.planejamento_conectores import (
    analisar_segmentos,
    sugerir_posicoes_conectores,
)


CORES = [

    "#218e98",

    "#668dc5",

    "#e4a34d",

    "#9b72c5",

    "#d95340",

    "#68ad79"
]


def converter_pyvista(malha):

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


# ==========================================
# THREAD
# ==========================================

class WorkerSegmentacao(QThread):

    mensagem = Signal(str)

    resultado = Signal(object)

    erro = Signal(str)

    def __init__(

        self,

        malha,

        configuracao,

        revisao
    ):

        super().__init__()

        self.malha = malha.copy()

        self.configuracao = configuracao

        self.revisao = revisao

    def run(self):

        try:

            parametros = {

                chave: valor

                for chave, valor

                in self.configuracao.items()

                if chave != "metade"
            }

            segmentador = SegmentadorOrtese(
                **parametros
            )

            segmentos, relatorio = (

                segmentador.segmentar(

                    self.malha,

                    callback=self.mensagem.emit
                )
            )

            self.resultado.emit({

                "original":
                    self.malha,

                "segmentos":
                    segmentos,

                "relatorio":
                    relatorio,

                "configuracao":
                    self.configuracao,

                "revisao":
                    self.revisao
            })

        except Exception as erro:

            self.erro.emit(
                str(erro)
            )


# ==========================================
# INTERFACE
# ==========================================

class InterfaceSegmentacao(QWidget):

    def __init__(
        self,
        gerenciador
    ):

        super().__init__()

        self.gerenciador = gerenciador

        self.worker = None

        self.resultado = None

        self.controles = []

        self.criar_interface()

        self.gerenciador.modelo_atualizado.connect(

            self.invalidar
        )

        self.gerenciador.modelo_invalidado.connect(

            self.invalidar
        )

    # ======================================
    # CAMPOS
    # ======================================

    def campo_decimal(

        self,

        valor,

        minimo,

        maximo,

        sufixo=" mm"
    ):

        campo = QDoubleSpinBox()

        campo.setRange(
            minimo,
            maximo
        )

        campo.setDecimals(2)

        campo.setValue(valor)

        campo.setSuffix(sufixo)

        campo.valueChanged.connect(
            self.invalidar
        )

        self.controles.append(campo)

        return campo

    # ======================================
    # INTERFACE GRAFICA
    # ======================================

    def criar_interface(self):

        layout = QHBoxLayout(self)

        painel = QWidget()

        painel.setMaximumWidth(400)

        esquerda = QVBoxLayout(painel)

        titulo = QLabel(
            "Segmentacao automatica"
        )

        titulo.setStyleSheet(

            "font-size: 20px;"

            "font-weight: bold;"
        )

        esquerda.addWidget(titulo)

        grupo = QGroupBox(
            "Configuracao"
        )

        formulario = QFormLayout(grupo)

        self.metade = QComboBox()

        self.metade.addItems([

            "Metade 1",

            "Metade 2"
        ])

        self.metade.currentIndexChanged.connect(

            self.invalidar
        )

        self.controles.append(
            self.metade
        )

        self.mesa_x = self.campo_decimal(

            220, 50, 2000
        )

        self.mesa_y = self.campo_decimal(

            220, 50, 2000
        )

        self.mesa_z = self.campo_decimal(

            250, 50, 2000
        )

        self.margem = self.campo_decimal(

            2, 0, 30
        )

        self.max_segmentos = QSpinBox()

        self.max_segmentos.setRange(
            1, 32
        )

        self.max_segmentos.setValue(12)

        self.max_segmentos.valueChanged.connect(

            self.invalidar
        )

        self.controles.append(
            self.max_segmentos
        )

        self.passo = QComboBox()

        self.passo.addItem(
            "Rapida - 60 graus",
            60
        )

        self.passo.addItem(
            "Equilibrada - 30 graus",
            30
        )

        self.passo.currentIndexChanged.connect(

            self.invalidar
        )

        self.controles.append(
            self.passo
        )

        formulario.addRow(

            "Metade:",

            self.metade
        )

        formulario.addRow(

            "Dimensao X:",

            self.mesa_x
        )

        formulario.addRow(

            "Dimensao Y:",

            self.mesa_y
        )

        formulario.addRow(

            "Dimensao Z:",

            self.mesa_z
        )

        formulario.addRow(

            "Margem:",

            self.margem
        )

        formulario.addRow(

            "Max. segmentos:",

            self.max_segmentos
        )

        formulario.addRow(

            "Busca angular:",

            self.passo
        )

        esquerda.addWidget(grupo)

        self.botao_segmentar = QPushButton(

            "Executar segmentacao"
        )

        self.botao_segmentar.clicked.connect(

            self.iniciar
        )

        esquerda.addWidget(
            self.botao_segmentar
        )

        self.progresso = QProgressBar()

        self.progresso.setRange(0, 1)

        esquerda.addWidget(
            self.progresso
        )

        self.status = QLabel(

            "Gere um modelo atualizado."
        )

        self.status.setWordWrap(True)

        esquerda.addWidget(
            self.status
        )

        self.modo = QComboBox()

        self.modo.addItems([

            "Original",

            "Segmentos montados",

            "Vista explodida",

            "Orientacao de impressao"
        ])

        self.modo.setCurrentIndex(2)

        self.modo.currentIndexChanged.connect(

            self.visualizar
        )

        esquerda.addWidget(self.modo)

        self.selecao = QComboBox()

        self.selecao.currentIndexChanged.connect(

            self.visualizar
        )

        esquerda.addWidget(
            self.selecao
        )

        self.texto = QPlainTextEdit()

        self.texto.setReadOnly(True)

        esquerda.addWidget(self.texto)

        self.botao_analisar = QPushButton(
            "Analisar geometria dos segmentos"
        )
        self.botao_analisar.clicked.connect(self.analisar_geometria)
        esquerda.addWidget(self.botao_analisar)

        grupo_conectores = QGroupBox("Posicionamento dos conectores")
        form_conectores = QFormLayout(grupo_conectores)
        self.corte_selecionado = QComboBox()
        form_conectores.addRow("Corte:", self.corte_selecionado)
        self.quantidade_conectores = QSpinBox()
        self.quantidade_conectores.setRange(1, 8)
        self.quantidade_conectores.setValue(2)
        form_conectores.addRow("Quantidade:", self.quantidade_conectores)
        self.botao_sugerir_conectores = QPushButton("Sugerir posições")
        self.botao_sugerir_conectores.clicked.connect(self.sugerir_conectores)
        form_conectores.addRow(self.botao_sugerir_conectores)
        esquerda.addWidget(grupo_conectores)

        self.botao_exportar = QPushButton(

            "Exportar segmentos STL"
        )

        self.botao_exportar.setEnabled(False)

        self.botao_exportar.clicked.connect(

            self.exportar
        )

        esquerda.addWidget(
            self.botao_exportar
        )

        aviso = QLabel(
            "As sugestões de conectores são geométricas. Para verificar zonas de "
            "Voronoi e superfície anatômica, forneça essas malhas como zonas de "
            "exclusão ao serviço de planejamento. Revise clinicamente antes de fabricar."
        )

        aviso.setWordWrap(True)

        esquerda.addWidget(aviso)

        layout.addWidget(painel)

        self.plotter = QtInteractor(self)

        layout.addWidget(

            self.plotter.interactor,

            1
        )

        self.plotter.set_background(

            "#202830"
        )

        self.plotter.add_axes()

    # ======================================
    # CONFIGURACAO
    # ======================================

    def obter_configuracao(self):

        return {

            "metade":

                self.metade.currentIndex(),

            "mesa": [

                self.mesa_x.value(),

                self.mesa_y.value(),

                self.mesa_z.value()
            ],

            "margem":

                self.margem.value(),

            "max_segmentos":

                self.max_segmentos.value(),

            "passo_angular":

                self.passo.currentData()
        }

    def ocupado(self):

        return (

            self.worker is not None

            and self.worker.isRunning()
        )

    def invalidar(self, *_):

        self.resultado = None

        self.botao_exportar.setEnabled(False)

        self.selecao.clear()

        self.texto.clear()

        self.plotter.clear()

        self.status.setText(

            "Segmentacao desatualizada."
        )

    def resultado_atual(self):

        if (

            self.resultado is None

            or not self.gerenciador.disponivel()
        ):

            return False

        relatorio = (

            self.gerenciador.obter_relatorio()
        )

        return (

            self.resultado["revisao"]

            == relatorio["revisao"]

            and self.resultado["configuracao"]

            == self.obter_configuracao()
        )

    # ======================================
    # EXECUCAO
    # ======================================

    def iniciar(self):

        if self.ocupado():
            return

        if not self.gerenciador.disponivel():

            QMessageBox.warning(

                self,

                "Modelo indisponivel",

                "Gere uma ortese atualizada."
            )

            return

        relatorio = (

            self.gerenciador.obter_relatorio()
        )

        if not relatorio.get(
            "aprovada",
            False
        ):

            QMessageBox.warning(

                self,

                "Validacao geometrica",

                "O modelo original precisa "
                "ser aprovado geometricamente."
            )

            return

        self.invalidar()

        configuracao = (

            self.obter_configuracao()
        )

        malhas = (

            self.gerenciador.obter_malhas()
        )

        malha = malhas[

            configuracao["metade"]
        ]

        self.worker = WorkerSegmentacao(

            malha,

            configuracao,

            relatorio["revisao"]
        )

        self.worker.mensagem.connect(

            self.status.setText
        )

        self.worker.resultado.connect(

            self.concluir
        )

        self.worker.erro.connect(

            self.tratar_erro
        )

        self.worker.finished.connect(

            self.liberar_interface
        )

        for campo in self.controles:

            campo.setEnabled(False)

        self.botao_segmentar.setEnabled(False)

        self.progresso.setRange(0, 0)

        self.worker.start()

    # ======================================
    # RESULTADOS
    # ======================================

    def concluir(self, resultado):

        self.resultado = resultado

        if not self.resultado_atual():

            self.invalidar()

            return

        relatorio = resultado[
            "relatorio"
        ]

        self.selecao.blockSignals(True)

        self.selecao.clear()

        for segmento in resultado[
            "segmentos"
        ]:

            self.selecao.addItem(

                segmento["id"]
            )

        self.selecao.blockSignals(False)

        self.corte_selecionado.clear()
        for indice, corte in enumerate(relatorio.get("cortes", []), start=1):
            self.corte_selecionado.addItem(
                f"Corte {indice}: {corte.get('segmento_pai', 'segmento')}", indice - 1
            )

        linhas = [

            "RESULTADOS DA SEGMENTACAO",

            "=" * 35,

            "",

            f'Segmentos: '
            f'{relatorio["quantidade_segmentos"]}',

            f'Cortes: '
            f'{relatorio["quantidade_cortes"]}',

            "",

            f'Volume original: '
            f'{relatorio["volume_original_cm3"]:.3f} cm3',

            f'Volume final: '
            f'{relatorio["volume_segmentado_cm3"]:.3f} cm3',

            f'Erro volumetrico: '
            f'{relatorio["erro_volume_percentual"]:.8f}%',

            f'Tempo: '
            f'{relatorio["tempo_s"]:.2f} s',

            "",

            f'Aprovada: '
            f'{relatorio["aprovada"]}'
        ]

        for segmento in resultado[
            "segmentos"
        ]:

            dados = segmento["dados"]

            dimensoes = dados[
                "dimensoes_mm"
            ]

            linhas.extend([

                "",

                f'SEGMENTO {dados["id"]}',

                "-" * 35,

                f'X: {dimensoes[0]:.2f} mm',

                f'Y: {dimensoes[1]:.2f} mm',

                f'Z: {dimensoes[2]:.2f} mm',

                f'Volume: '
                f'{dados["volume_mm3"]/1000:.3f} cm3',

                f'Aprovado: '
                f'{dados["aprovada"]}'
            ])

        self.texto.setPlainText(

            "\n".join(linhas)
        )

        if relatorio["aprovada"]:

            self.status.setText(

                "Segmentacao aprovada "
                "geometricamente."
            )

        else:

            self.status.setText(

                "Segmentacao nao aprovada."
            )

        self.visualizar()

    # ======================================
    # ANALISE GEOMETRICA E CONECTORES
    # ======================================

    def analisar_geometria(self):
        if not self.resultado_atual():
            return
        try:
            config = self.resultado["configuracao"]
            relatorio = analisar_segmentos(
                self.resultado["segmentos"],
                dimensoes_impressora=config["mesa"],
                margem=config["margem"],
            )
            linhas = [
                "ANÁLISE GEOMÉTRICA DOS SEGMENTOS",
                f"Segmentos analisados: {relatorio['quantidade']}",
                f"Aprovados: {relatorio['aprovados']}",
                f"Aprovação global: {relatorio['aprovacao_global']}",
            ]
            for item in relatorio["segmentos"]:
                geo = item["geometria"]
                impressora = item["impressora"]
                linhas.extend([
                    "", f"{item['id']} — aprovado: {item['aprovado']}",
                    f"Arestas abertas: {geo['arestas_abertas']}",
                    f"Não manifold: {geo['arestas_nao_manifold']}",
                    f"Faces degeneradas: {geo['faces_degeneradas']}",
                    f"Autointerseções: {geo['autointersecoes']}",
                    f"Dimensões: {impressora['dimensoes_mm']}",
                    f"Cabe na impressora: {impressora['compativel']}",
                ])
            self.texto.setPlainText("\n".join(linhas))
        except Exception as erro:
            QMessageBox.critical(self, "Falha na análise", str(erro))

    def sugerir_conectores(self):
        if not self.resultado_atual():
            return
        indice = self.corte_selecionado.currentIndex()
        cortes = self.resultado["relatorio"].get("cortes", [])
        if indice < 0 or indice >= len(cortes):
            QMessageBox.information(self, "Conectores", "Não há corte selecionado.")
            return
        corte = cortes[indice]
        por_id = {item["id"]: item for item in self.resultado["segmentos"]}
        filhos = corte.get("segmentos_filhos", [])
        if len(filhos) != 2 or any(fid not in por_id for fid in filhos):
            QMessageBox.information(
                self, "Conectores",
                "Os filhos deste corte foram subdivididos novamente. "
                "Selecione um corte cujos dois filhos ainda sejam segmentos finais "
                "para obter sugestões diretas. A API também aceita pares de malhas escolhidos manualmente."
            )
            return
        try:
            resultado = sugerir_posicoes_conectores(
                por_id[filhos[0]]["original"],
                por_id[filhos[1]]["original"],
                corte["origem"],
                corte["normal"],
                quantidade=self.quantidade_conectores.value(),
            )
            linhas = [
                f"SUGESTÕES PARA O CORTE {corte.get('segmento_pai', '')}",
                f"Pontos encontrados: {len(resultado['sugestoes'])}",
                resultado.get("aviso", ""),
                resultado.get("motivo") or "Revise e ajuste manualmente as coordenadas antes de aplicar.",
                "", "Coordenadas XYZ (mm):",
            ] + [str(ponto) for ponto in resultado["sugestoes"]]
            self.texto.setPlainText("\n".join(linhas))
        except Exception as erro:
            QMessageBox.warning(self, "Sugestão indisponível", str(erro))

    # ======================================
    # VISUALIZACAO
    # ======================================

    def visualizar(self, *_):

        if not self.resultado_atual():
            return

        self.plotter.clear()

        original = self.resultado[
            "original"
        ]

        segmentos = self.resultado[
            "segmentos"
        ]

        modo = self.modo.currentIndex()

        if modo == 0:

            self.plotter.add_mesh(

                converter_pyvista(original),

                color="#218e98"
            )

        elif modo in (1, 2):

            centro = original.bounds.mean(
                axis=0
            )

            for i, segmento in enumerate(
                segmentos
            ):

                malha = segmento[
                    "original"
                ].copy()

                if modo == 2:

                    direcao = (

                        malha.bounds.mean(
                            axis=0
                        )

                        - centro
                    )

                    norma = np.linalg.norm(
                        direcao
                    )

                    if norma > 1e-8:

                        malha.apply_translation(

                            40 * direcao / norma
                        )

                self.plotter.add_mesh(

                    converter_pyvista(malha),

                    color=CORES[
                        i % len(CORES)
                    ]
                )

        elif modo == 3:

            indice = self.selecao.currentIndex()

            if indice < 0:
                return

            segmento = segmentos[indice]

            malha = segmento[
                "impressao"
            ]

            self.plotter.add_mesh(

                converter_pyvista(malha),

                color=CORES[
                    indice % len(CORES)
                ]
            )

            mesa = self.resultado[
                "configuracao"
            ]["mesa"]

            caixa = pv.Box(

                bounds=(

                    0, mesa[0],

                    0, mesa[1],

                    0, mesa[2]
                )
            )

            self.plotter.add_mesh(

                caixa,

                style="wireframe",

                color="white",

                opacity=0.4
            )

        self.plotter.add_axes()

        self.plotter.view_isometric()

        self.plotter.reset_camera()

        self.plotter.render()

    # ======================================
    # EXPORTACAO
    # ======================================

    def exportar(self):

        if self.ocupado():
            return

        if not self.resultado_atual():
            return

        relatorio = self.resultado[
            "relatorio"
        ]

        if not relatorio["aprovada"]:
            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de exportacao"
        )

        if not pasta:
            return

        try:

            metade = (

                self.metade.currentIndex()

                + 1
            )

            destino = exportar_segmentos(

                self.resultado["segmentos"],

                relatorio,

                pasta,

                prefixo=f"metade_{metade}"
            )

            QMessageBox.information(

                self,

                "Exportacao concluida",

                f"Arquivos salvos em:\n{destino}"
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro",

                str(erro)
            )

    # ======================================
    # FINALIZACAO
    # ======================================

    def tratar_erro(self, mensagem):

        self.status.setText(

            "Erro durante a segmentacao."
        )

        QMessageBox.critical(

            self,

            "Erro",

            mensagem
        )

    def liberar_interface(self):

        for campo in self.controles:

            campo.setEnabled(True)

        self.botao_segmentar.setEnabled(True)

        self.progresso.setRange(0, 1)

        self.progresso.setValue(1)

        pode_exportar = (

            self.resultado_atual()

            and self.resultado[
                "relatorio"
            ]["aprovada"]
        )

        self.botao_exportar.setEnabled(

            bool(pode_exportar)
        )

        if self.worker is not None:

            self.worker.deleteLater()

            self.worker = None

