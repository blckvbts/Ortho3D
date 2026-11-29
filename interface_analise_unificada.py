
import numpy as np
import pyvista as pv

from gerenciador_opengl import VisualizadorSeguro as QtInteractor

from matplotlib.figure import Figure

from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg
)

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)

from validation import qualidade_triangulos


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


class InterfaceAnaliseUnificada(QWidget):

    def __init__(self, gerenciador):

        super().__init__()

        self.gerenciador = gerenciador

        self.criar_interface()

        self.gerenciador.modelo_atualizado.connect(
            self.atualizar
        )

        self.gerenciador.modelo_invalidado.connect(
            self.limpar
        )

    def criar_interface(self):

        layout = QVBoxLayout(self)

        titulo = QLabel(
            "Analise geometrica e topologica"
        )

        titulo.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
        )

        layout.addWidget(titulo)

        self.status = QLabel(
            "Gere um modelo na aba Modelagem."
        )

        layout.addWidget(self.status)

        painel = QSplitter(Qt.Horizontal)

        # ==================================
        # PAINEL ESQUERDO
        # ==================================

        esquerda = QWidget()

        layout_esquerda = QVBoxLayout(
            esquerda
        )

        self.tabela = QTableWidget()

        self.tabela.setColumnCount(3)

        self.tabela.setHorizontalHeaderLabels([

            "Indicador",

            "Metade 1",

            "Metade 2"
        ])

        self.tabela.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        layout_esquerda.addWidget(
            self.tabela
        )

        self.figura = Figure(
            figsize=(5, 3)
        )

        self.canvas = FigureCanvasQTAgg(
            self.figura
        )

        layout_esquerda.addWidget(
            self.canvas
        )

        # ==================================
        # PAINEL DIREITO
        # ==================================

        direita = QWidget()

        layout_direita = QVBoxLayout(
            direita
        )

        controles = QHBoxLayout()

        self.modo = QComboBox()

        self.modo.addItems([

            "Montado",

            "Explodido",

            "Metade 1",

            "Metade 2"
        ])

        self.modo.currentIndexChanged.connect(
            self.visualizar
        )

        controles.addWidget(
            self.modo
        )

        botao_camera = QPushButton(
            "Restaurar camera"
        )

        botao_camera.clicked.connect(
            self.restaurar_camera
        )

        controles.addWidget(
            botao_camera
        )

        layout_direita.addLayout(
            controles
        )

        self.plotter = QtInteractor(
            direita
        )

        layout_direita.addWidget(
            self.plotter.interactor
        )

        painel.addWidget(esquerda)

        painel.addWidget(direita)

        painel.setSizes([550, 850])

        layout.addWidget(painel)

    def atualizar(self):

        if not self.gerenciador.disponivel():

            self.limpar()

            return

        validacao = self.gerenciador.validacao

        analise_1 = validacao[
            "metade_1"
        ]["analise"]

        analise_2 = validacao[
            "metade_2"
        ]["analise"]

        avancada_1 = validacao[
            "metade_1"
        ]["validacao_avancada"]

        avancada_2 = validacao[
            "metade_2"
        ]["validacao_avancada"]

        dados_1 = {
            **analise_1,
            **avancada_1
        }

        dados_2 = {
            **analise_2,
            **avancada_2
        }

        indicadores = [

            ("vertices", "Vertices"),

            ("faces", "Faces"),

            (
                "volume_cm3",
                "Volume (cm3)"
            ),

            (
                "area_superficie_mm2",
                "Area superficial (mm2)"
            ),

            (
                "arestas_abertas",
                "Arestas abertas"
            ),

            (
                "arestas_nao_manifold",
                "Arestas nao manifold"
            ),

            (
                "vertices_duplicados",
                "Vertices duplicados"
            ),

            (
                "faces_degeneradas",
                "Faces degeneradas"
            ),

            (
                "componentes",
                "Componentes"
            ),

            (
                "malha_fechada",
                "Malha fechada"
            ),

            (
                "volume_valido",
                "Volume valido"
            ),

            (
                "orientacao_consistente",
                "Orientacao consistente"
            ),

            (
                "autointersecoes",
                "Autointersecoes"
            ),

            (
                "qualidade_minima",
                "Qualidade minima"
            ),

            (
                "qualidade_media",
                "Qualidade media"
            ),

            (
                "qualidade_maxima",
                "Qualidade maxima"
            ),

            (
                "percentual_triangulos_bons",
                "Triangulos bons (%)"
            )
        ]

        self.tabela.setRowCount(
            len(indicadores)
        )

        for linha, (chave, nome) in enumerate(
            indicadores
        ):

            valores = [

                nome,

                self.formatar(
                    dados_1.get(chave)
                ),

                self.formatar(
                    dados_2.get(chave)
                )
            ]

            for coluna, valor in enumerate(
                valores
            ):

                item = QTableWidgetItem(
                    str(valor)
                )

                item.setFlags(

                    item.flags()

                    & ~Qt.ItemIsEditable
                )

                self.tabela.setItem(

                    linha,

                    coluna,

                    item
                )

        interferencia = validacao[
            "interferencia"
        ].get("interferencia")

        if self.gerenciador.aprovado():

            resultado = "APROVADA"

        elif not validacao.get(
            "verificacao_completa", False
        ):

            resultado = "INCOMPLETA"

        else:

            resultado = "REPROVADA"

        self.status.setText(

            f"{self.gerenciador.obter_nome()}"

            f" | Validacao: {resultado}"

            f" | Interferencia: "
            f"{self.formatar(interferencia)}"
        )

        self.gerar_histograma()

        self.visualizar()

        self.restaurar_camera()

    def formatar(self, valor):

        if valor is None:

            return "Nao verificado"

        if isinstance(
            valor,
            (bool, np.bool_)
        ):

            return "Sim" if valor else "Nao"

        if isinstance(
            valor,
            (float, np.floating)
        ):

            return f"{valor:.4f}"

        return str(valor)

    def gerar_histograma(self):

        metade_1, metade_2 = (
            self.gerenciador.obter_malhas()
        )

        qualidade_1 = qualidade_triangulos(
            metade_1
        )

        qualidade_2 = qualidade_triangulos(
            metade_2
        )

        self.figura.clear()

        ax = self.figura.add_subplot(111)

        ax.hist(

            [qualidade_1, qualidade_2],

            bins=np.linspace(0, 1, 21),

            label=["Metade 1", "Metade 2"]
        )

        ax.set_title(
            "Distribuicao da qualidade"
        )

        ax.set_xlabel(
            "Qualidade dos triangulos"
        )

        ax.set_ylabel(
            "Quantidade"
        )

        ax.set_xlim(0, 1)

        ax.legend()

        ax.grid(
            True,
            alpha=0.2
        )

        self.figura.tight_layout()

        self.canvas.draw()

    def visualizar(self, *_):

        if not self.gerenciador.disponivel():

            return

        metade_1, metade_2 = (
            self.gerenciador.obter_malhas()
        )

        self.plotter.clear()

        modo = self.modo.currentText()

        if modo == "Explodido":

            distancia = max(

                40,

                metade_1.extents[1],

                metade_2.extents[1]
            )

            metade_1.apply_translation(
                [0, distancia, 0]
            )

            metade_2.apply_translation(
                [0, -distancia, 0]
            )

        malhas = []

        if modo != "Metade 2":

            malhas.append(metade_1)

        if modo != "Metade 1":

            malhas.append(metade_2)

        for malha in malhas:

            superficie = converter_pyvista(
                malha
            )

            superficie.cell_data[
                "Qualidade"
            ] = qualidade_triangulos(
                malha
            )

            self.plotter.add_mesh(

                superficie,

                scalars="Qualidade",

                cmap="RdYlGn",

                clim=[0, 1],

                show_edges=True,

                scalar_bar_args={

                    "title": "Qualidade"
                }
            )

        self.plotter.add_axes()

        self.plotter.show_grid()

        self.plotter.render()

    def restaurar_camera(self):

        self.plotter.view_isometric()

        self.plotter.reset_camera()

    def limpar(self):

        self.status.setText(

            "Modelo indisponivel ou desatualizado."
        )

        self.tabela.setRowCount(0)

        self.plotter.clear()

        self.figura.clear()

        self.canvas.draw()

