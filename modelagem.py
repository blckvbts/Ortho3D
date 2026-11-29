
import os
import sys

os.environ["QT_API"] = "pyside6"

import numpy as np
import pyvista as pv

from pathlib import Path
from gerenciador_opengl import VisualizadorSeguro as QtInteractor

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QDoubleSpinBox,
    QSpinBox,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QScrollArea,
    QProgressBar
)

from geometry import (
    gerar_ortese,
    gerar_antebraco
)


# ======================================
# DENSIDADES DOS MATERIAIS
# Valores nominais em g/cm3
# ======================================

MATERIAIS = {
    "PLA": 1.24,
    "PETG": 1.27,
    "ABS": 1.04,
    "TPU": 1.21
}


# ======================================
# JANELA PRINCIPAL
# ======================================

class Ortho3D(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Ortho3D - Modelagem Paramétrica de Órteses"
        )

        self.resize(1400, 850)

        self.metade_1 = None
        self.metade_2 = None
        self.dados = None
        self.parametros = None

        # ==============================
        # ESTRUTURA PRINCIPAL
        # ==============================

        central = QWidget()

        self.setCentralWidget(central)

        layout = QHBoxLayout(central)

        layout.setContentsMargins(
            10, 10, 10, 10
        )

        painel = QWidget()

        lateral = QVBoxLayout(painel)

        # ==============================
        # TITULO
        # ==============================

        titulo = QLabel("Ortho3D")

        titulo.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #50d1d1;
        """)

        lateral.addWidget(titulo)

        subtitulo = QLabel(
            "Parametric Orthosis Designer"
        )

        subtitulo.setStyleSheet(
            "color: #9eb4c2;"
        )

        lateral.addWidget(subtitulo)

        # ==============================
        # DIMENSOES DO ANTEBRACO
        # ==============================

        grupo_medidas = QGroupBox(
            "Dimensões do antebraço"
        )

        medidas = QFormLayout(
            grupo_medidas
        )

        self.comprimento = self.campo(
            100, 400, 230
        )

        self.largura_pulso = self.campo(
            20, 120, 50
        )

        self.profundidade_pulso = self.campo(
            20, 120, 35
        )

        self.largura_superior = self.campo(
            30, 160, 80
        )

        self.profundidade_superior = self.campo(
            30, 160, 60
        )

        medidas.addRow(
            "Comprimento:",
            self.comprimento
        )

        medidas.addRow(
            "Largura do pulso:",
            self.largura_pulso
        )

        medidas.addRow(
            "Profundidade do pulso:",
            self.profundidade_pulso
        )

        medidas.addRow(
            "Largura superior:",
            self.largura_superior
        )

        medidas.addRow(
            "Profundidade superior:",
            self.profundidade_superior
        )

        lateral.addWidget(
            grupo_medidas
        )

        # ==============================
        # PARAMETROS DA ORTESE
        # ==============================

        grupo_ortese = QGroupBox(
            "Estrutura de Voronoi"
        )

        ortese = QFormLayout(
            grupo_ortese
        )

        self.folga = self.campo(
            0.5, 10, 2
        )

        self.espessura = self.campo(
            1, 10, 3
        )

        self.parede = self.campo(
            1, 10, 3
        )

        self.margem = self.campo(
            2, 20, 6
        )

        self.pontos = QSpinBox()

        self.pontos.setRange(
            5, 100
        )

        self.pontos.setValue(25)

        self.area_maxima = self.campo(
            1, 20, 4,
            sufixo=" mm²"
        )

        ortese.addRow(
            "Folga:",
            self.folga
        )

        ortese.addRow(
            "Espessura:",
            self.espessura
        )

        ortese.addRow(
            "Pontos geradores:",
            self.pontos
        )

        ortese.addRow(
            "Largura da parede:",
            self.parede
        )

        ortese.addRow(
            "Margem:",
            self.margem
        )

        ortese.addRow(
            "Área máxima do triângulo:",
            self.area_maxima
        )

        lateral.addWidget(
            grupo_ortese
        )

        # ==============================
        # SISTEMA DE FIXACAO
        # ==============================

        grupo_fixacao = QGroupBox(
            "Sistema de fixação"
        )

        fixacao = QFormLayout(
            grupo_fixacao
        )

        self.com_fixacao = QCheckBox(
            "Adicionar fendas de fixação"
        )

        self.com_fixacao.setChecked(True)

        self.quantidade_fixacoes = QSpinBox()

        self.quantidade_fixacoes.setRange(
            1, 3
        )

        self.quantidade_fixacoes.setValue(3)

        self.com_fixacao.toggled.connect(
            self.quantidade_fixacoes.setEnabled
        )

        self.separacao = self.campo(
            0, 20, 4,
            sufixo="°"
        )

        fixacao.addRow(
            self.com_fixacao
        )

        fixacao.addRow(
            "Quantidade por lateral:",
            self.quantidade_fixacoes
        )

        fixacao.addRow(
            "Separação angular total:",
            self.separacao
        )

        lateral.addWidget(
            grupo_fixacao
        )

        # ==============================
        # MATERIAL
        # ==============================

        grupo_material = QGroupBox(
            "Material de impressão"
        )

        material_layout = QFormLayout(
            grupo_material
        )

        self.material = QComboBox()

        self.material.addItems(
            list(MATERIAIS.keys())
        )

        self.densidade_label = QLabel(
            "1.24 g/cm³"
        )

        self.material.currentTextChanged.connect(
            self.atualizar_densidade
        )

        material_layout.addRow(
            "Material:",
            self.material
        )

        material_layout.addRow(
            "Densidade nominal:",
            self.densidade_label
        )

        lateral.addWidget(
            grupo_material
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

        self.modo = QComboBox()

        self.modo.addItems([
            "Órtese montada",
            "Vista explodida",
            "Metade 1",
            "Metade 2",
            "Somente antebraço"
        ])

        self.modo.currentIndexChanged.connect(
            self.atualizar_visualizacao
        )

        visual.addWidget(
            self.modo
        )

        self.mostrar_braco = QCheckBox(
            "Mostrar antebraço"
        )

        self.mostrar_braco.toggled.connect(
            self.atualizar_visualizacao
        )

        visual.addWidget(
            self.mostrar_braco
        )

        self.wireframe = QCheckBox(
            "Mostrar malha triangular"
        )

        self.wireframe.toggled.connect(
            self.atualizar_visualizacao
        )

        visual.addWidget(
            self.wireframe
        )

        self.transparencia = QCheckBox(
            "Órtese transparente"
        )

        self.transparencia.toggled.connect(
            self.atualizar_visualizacao
        )

        visual.addWidget(
            self.transparencia
        )

        self.cor = QComboBox()

        self.cores = {
            "Turquesa": "#38bfc4",
            "Azul": "#4285f4",
            "Verde": "#48b878",
            "Roxo": "#9569db",
            "Laranja": "#ed9742",
            "Branco": "#e5e5e5",
            "Cinza": "#89949e"
        }

        self.cor.addItems(
            list(self.cores.keys())
        )

        self.cor.currentTextChanged.connect(
            self.atualizar_visualizacao
        )

        visual.addWidget(
            QLabel("Cor da órtese:")
        )

        visual.addWidget(
            self.cor
        )

        lateral.addWidget(
            grupo_visual
        )

        # ==============================
        # BOTOES PRINCIPAIS
        # ==============================

        self.botao_gerar = QPushButton(
            "Gerar modelo 3D"
        )

        self.botao_gerar.clicked.connect(
            self.gerar_modelo
        )

        lateral.addWidget(
            self.botao_gerar
        )

        self.botao_exportar = QPushButton(
            "Exportar arquivos STL"
        )

        self.botao_exportar.setEnabled(False)

        self.botao_exportar.clicked.connect(
            self.exportar
        )

        lateral.addWidget(
            self.botao_exportar
        )

        botao_camera = QPushButton(
            "Restaurar câmera"
        )

        botao_camera.clicked.connect(
            self.restaurar_camera
        )

        lateral.addWidget(
            botao_camera
        )

        botao_padrao = QPushButton(
            "Restaurar parâmetros padrão"
        )

        botao_padrao.clicked.connect(
            self.restaurar_parametros
        )

        lateral.addWidget(
            botao_padrao
        )

        # ==============================
        # INFORMACOES GEOMETRICAS
        # ==============================

        grupo_info = QGroupBox(
            "Informações geométricas"
        )

        info = QVBoxLayout(
            grupo_info
        )

        self.informacoes = QLabel(
            "Nenhum modelo gerado."
        )

        self.informacoes.setWordWrap(True)

        info.addWidget(
            self.informacoes
        )

        lateral.addWidget(
            grupo_info
        )

        # ==============================
        # ECONOMIA DE MATERIAL
        # ==============================

        grupo_economia = QGroupBox(
            "Economia de material"
        )

        economia_layout = QVBoxLayout(
            grupo_economia
        )

        self.economia_label = QLabel(
            "0.00%"
        )

        self.economia_label.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #50d1a1;
        """)

        economia_layout.addWidget(
            self.economia_label
        )

        self.barra_economia = QProgressBar()

        self.barra_economia.setRange(
            0, 100
        )

        self.barra_economia.setValue(0)

        economia_layout.addWidget(
            self.barra_economia
        )

        self.massas_label = QLabel(
            "Aguardando geração."
        )

        self.massas_label.setWordWrap(True)

        economia_layout.addWidget(
            self.massas_label
        )

        lateral.addWidget(
            grupo_economia
        )

        # ==============================
        # VALIDACAO
        # ==============================

        grupo_validacao = QGroupBox(
            "Validação geométrica"
        )

        validacao_layout = QVBoxLayout(
            grupo_validacao
        )

        self.validacao_label = QLabel(
            "Aguardando análise."
        )

        self.validacao_label.setWordWrap(True)

        validacao_layout.addWidget(
            self.validacao_label
        )

        lateral.addWidget(
            grupo_validacao
        )

        # ==============================
        # AVISO ACADEMICO
        # ==============================

        aviso = QLabel(
            "Protótipo acadêmico experimental.\n"
            "Não destinado ao uso clínico."
        )

        aviso.setWordWrap(True)

        aviso.setStyleSheet("""
            color: #9baab5;
            font-size: 11px;
            padding: 5px;
        """)

        lateral.addWidget(aviso)

        lateral.addStretch()

        # ==============================
        # PAINEL COM ROLAGEM
        # ==============================

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setWidget(painel)

        scroll.setFixedWidth(390)

        layout.addWidget(scroll)

        # ==============================
        # VISUALIZADOR TRIDIMENSIONAL
        # ==============================

        self.plotter = QtInteractor(
            central
        )

        layout.addWidget(
            self.plotter.interactor,
            stretch=1
        )

        self.plotter.set_background(
            "#111820"
        )

        self.plotter.add_axes()

        # ==============================
        # CONFIGURACOES INICIAIS
        # ==============================

        self.aplicar_estilo()

        self.statusBar().showMessage(
            "Ortho3D iniciado."
        )

        # Alteracoes geometricas exigem
        # a geracao de um novo modelo

        campos_geometricos = [
            self.comprimento,
            self.largura_pulso,
            self.profundidade_pulso,
            self.largura_superior,
            self.profundidade_superior,
            self.folga,
            self.espessura,
            self.parede,
            self.margem,
            self.pontos,
            self.area_maxima,
            self.quantidade_fixacoes,
            self.separacao
        ]

        for campo in campos_geometricos:

            campo.valueChanged.connect(
                self.marcar_alteracao
            )

        self.com_fixacao.toggled.connect(
            self.marcar_alteracao
        )

        self.gerar_modelo()

    # ==================================
    # CRIACAO DE CAMPO NUMERICO
    # ==================================

    def campo(
        self,
        minimo,
        maximo,
        valor,
        sufixo=" mm"
    ):

        campo = QDoubleSpinBox()

        campo.setDecimals(1)

        campo.setRange(
            minimo,
            maximo
        )

        campo.setValue(valor)

        campo.setSingleStep(0.5)

        campo.setSuffix(sufixo)

        return campo

    # ==================================
    # ALTERACAO DOS PARAMETROS
    # ==================================

    def marcar_alteracao(self, *_):

        self.botao_exportar.setEnabled(
            False
        )

        self.statusBar().showMessage(
            "Parâmetros alterados. Gere um novo modelo."
        )

    # ==================================
    # ATUALIZACAO DO MATERIAL
    # ==================================

    def atualizar_densidade(self, material):

        densidade = MATERIAIS[material]

        self.densidade_label.setText(
            f"{densidade:.2f} g/cm³"
        )

        if self.dados is not None:

            self.dados["densidade"] = densidade

            self.dados["massa_solida"] = (
                self.dados["volume_solido"]
                * densidade
            )

            self.dados["massa_vazada"] = (
                self.dados["volume"]
                * densidade
            )

            self.dados["reducao_massa"] = (
                self.dados["massa_solida"]
                - self.dados["massa_vazada"]
            )

            self.parametros["densidade"] = densidade

            self.atualizar_informacoes()

    # ==================================
    # LEITURA DOS PARAMETROS
    # ==================================

    def obter_parametros(self):

        return {

            "comprimento":
                self.comprimento.value(),

            "largura_pulso":
                self.largura_pulso.value(),

            "profundidade_pulso":
                self.profundidade_pulso.value(),

            "largura_superior":
                self.largura_superior.value(),

            "profundidade_superior":
                self.profundidade_superior.value(),

            "folga":
                self.folga.value(),

            "espessura":
                self.espessura.value(),

            "n_pontos":
                self.pontos.value(),

            "parede":
                self.parede.value(),

            "margem":
                self.margem.value(),

            "area_maxima":
                self.area_maxima.value(),

            "com_fixacao":
                self.com_fixacao.isChecked(),

            "quantidade_fixacoes":
                self.quantidade_fixacoes.value(),

            "separacao":
                self.separacao.value(),

            "densidade":
                MATERIAIS[
                    self.material.currentText()
                ]
        }

    # ==================================
    # GERACAO DO MODELO
    # ==================================

    def gerar_modelo(self):

        self.statusBar().showMessage(
            "Gerando modelo tridimensional..."
        )

        self.botao_gerar.setEnabled(False)

        self.botao_exportar.setEnabled(False)

        try:

            parametros = self.obter_parametros()

            (
                metade_1,
                metade_2,
                dados
            ) = gerar_ortese(**parametros)

            self.metade_1 = metade_1

            self.metade_2 = metade_2

            self.dados = dados

            self.parametros = parametros

            self.atualizar_informacoes()

            self.atualizar_visualizacao()

            self.restaurar_camera()

            self.botao_exportar.setEnabled(
                dados["valida"]
            )

            if dados["valida"]:

                self.statusBar().showMessage(
                    "Modelo gerado. "
                    "Verificações básicas aprovadas."
                )

            else:

                self.statusBar().showMessage(
                    "Modelo gerado com problemas geométricos."
                )

        except Exception as erro:

            QMessageBox.critical(
                self,
                "Erro na geração",
                str(erro)
            )

            self.statusBar().showMessage(
                "Falha na geração. "
                "O modelo anterior pode permanecer visível."
            )

        finally:

            self.botao_gerar.setEnabled(True)

    # ==================================
    # INFORMACOES GEOMETRICAS
    # ==================================

    def atualizar_informacoes(self):

        if self.dados is None:
            return

        dados = self.dados

        material = self.material.currentText()

        self.informacoes.setText(

            f"Vértices: "
            f"{dados['vertices']}\n"

            f"Faces: "
            f"{dados['faces']}\n\n"

            f"Volume sólido: "
            f"{dados['volume_solido']:.2f} cm³\n"

            f"Volume vazado: "
            f"{dados['volume']:.2f} cm³\n"

            f"Área vazada 2D: "
            f"{dados['area_vazada']:.2f}%\n"

            f"Área total 2D: "
            f"{dados['area_total_2d']:.2f} mm²\n"

            f"Área de material 2D: "
            f"{dados['area_material_2d']:.2f} mm²\n\n"

            f"Separação angular total: "
            f"{dados['separacao']:.1f}°\n"

            f"Fixações por lateral: "
            f"{dados['quantidade_fixacoes']}"
        )

        # ==============================
        # ECONOMIA
        # ==============================

        economia = dados["economia"]

        self.economia_label.setText(
            f"{economia:.2f}%"
        )

        self.barra_economia.setValue(
            int(np.clip(economia, 0, 100))
        )

        self.massas_label.setText(

            f"Material: {material}\n\n"

            f"Massa sólida estimada: "
            f"{dados['massa_solida']:.2f} g\n"

            f"Massa vazada estimada: "
            f"{dados['massa_vazada']:.2f} g\n"

            f"Redução de massa: "
            f"{dados['reducao_massa']:.2f} g"
        )

        # ==============================
        # VALIDACAO INDIVIDUAL
        # ==============================

        v1 = dados["validacao_metade_1"]

        v2 = dados["validacao_metade_2"]

        texto = (
            "METADE 1\n"
            f"Malha fechada: "
            f"{self.sim_nao(v1['fechada'])}\n"

            f"Orientação consistente: "
            f"{self.sim_nao(v1['orientacao_consistente'])}\n"

            f"Volume válido: "
            f"{self.sim_nao(v1['volume_valido'])}\n"

            f"Componentes: "
            f"{v1['componentes']}\n\n"

            "METADE 2\n"

            f"Malha fechada: "
            f"{self.sim_nao(v2['fechada'])}\n"

            f"Orientação consistente: "
            f"{self.sim_nao(v2['orientacao_consistente'])}\n"

            f"Volume válido: "
            f"{self.sim_nao(v2['volume_valido'])}\n"

            f"Componentes: "
            f"{v2['componentes']}\n\n"
        )

        if dados["valida"]:

            texto += (
                "Verificações básicas aprovadas."
            )

            self.validacao_label.setStyleSheet(
                "color: #50d1a1;"
            )

        else:

            texto += (
                "Problemas geométricos encontrados."
            )

            self.validacao_label.setStyleSheet(
                "color: #ff7777;"
            )

        self.validacao_label.setText(
            texto
        )

    def sim_nao(self, valor):

        return "Sim" if valor else "Não"

    # ==================================
    # CONVERSAO TRIMESH PARA PYVISTA
    # ==================================

    def converter_malha(self, malha):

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
    # VISUALIZACAO DO MODELO
    # ==================================

    def atualizar_visualizacao(self, *_):

        if self.metade_1 is None:
            return

        camera = self.plotter.camera_position

        self.plotter.clear()

        self.plotter.add_axes()

        parte_1 = self.metade_1.copy()

        parte_2 = self.metade_2.copy()

        modo = self.modo.currentIndex()

        # ==============================
        # VISTA EXPLODIDA
        # ==============================

        if modo == 1:

            deslocamento = max(

                self.parametros[
                    "profundidade_pulso"
                ],

                self.parametros[
                    "profundidade_superior"
                ]

            ) * 0.6

            parte_1.apply_translation([
                0,
                deslocamento,
                0
            ])

            parte_2.apply_translation([
                0,
                -deslocamento,
                0
            ])

        # ==============================
        # COR E TRANSPARENCIA
        # ==============================

        cor = self.cores[
            self.cor.currentText()
        ]

        opacidade = (

            0.35

            if self.transparencia.isChecked()

            else 1.0

        )

        opcoes = {

            "color": cor,

            "opacity": opacidade,

            "show_edges":
                self.wireframe.isChecked(),

            "edge_color": "#24474e",

            "smooth_shading": False,

            "ambient": 0.3,

            "diffuse": 0.7,

            "specular": 0.2,

            "reset_camera": False
        }

        # ==============================
        # PRIMEIRA METADE
        # ==============================

        if modo in [0, 1, 2]:

            self.plotter.add_mesh(

                self.converter_malha(
                    parte_1
                ),

                **opcoes
            )

        # ==============================
        # SEGUNDA METADE
        # ==============================

        if modo in [0, 1, 3]:

            self.plotter.add_mesh(

                self.converter_malha(
                    parte_2
                ),

                **opcoes
            )

        # ==============================
        # MODELO DO ANTEBRACO
        # ==============================

        if (
            self.mostrar_braco.isChecked()
            or modo == 4
        ):

            p = self.parametros

            X, Y, Z = gerar_antebraco(

                p["comprimento"],

                p["largura_pulso"],

                p["profundidade_pulso"],

                p["largura_superior"],

                p["profundidade_superior"]
            )

            braco = pv.StructuredGrid(
                X, Y, Z
            )

            self.plotter.add_mesh(

                braco,

                color="#d5aa8c",

                opacity=0.9,

                smooth_shading=True,

                reset_camera=False
            )

        # ==============================
        # TEXTO NA AREA 3D
        # ==============================

        self.plotter.add_text(

            self.modo.currentText(),

            position="upper_left",

            font_size=12,

            color="white"
        )

        self.plotter.add_text(

            "Ortho3D | Protótipo acadêmico",

            position="lower_right",

            font_size=9,

            color="#9eb4c2"
        )

        # Preserva a camera atual

        self.plotter.camera_position = camera

        self.plotter.render()

    # ==================================
    # RESTAURACAO DA CAMERA
    # ==================================

    def restaurar_camera(self):

        self.plotter.view_isometric()

        self.plotter.reset_camera()

        self.plotter.render()

    # ==================================
    # RESTAURAR PARAMETROS
    # ==================================

    def restaurar_parametros(self):

        self.comprimento.setValue(230)

        self.largura_pulso.setValue(50)

        self.profundidade_pulso.setValue(35)

        self.largura_superior.setValue(80)

        self.profundidade_superior.setValue(60)

        self.folga.setValue(2)

        self.espessura.setValue(3)

        self.parede.setValue(3)

        self.margem.setValue(6)

        self.pontos.setValue(25)

        self.area_maxima.setValue(4)

        self.com_fixacao.setChecked(True)

        self.quantidade_fixacoes.setValue(3)

        self.separacao.setValue(4)

        self.material.setCurrentText("PLA")

        self.cor.setCurrentText("Turquesa")

        self.modo.setCurrentIndex(0)

        self.wireframe.setChecked(False)

        self.transparencia.setChecked(False)

        self.mostrar_braco.setChecked(False)

        self.gerar_modelo()

    # ==================================
    # EXPORTACAO STL
    # ==================================

    def exportar(self):

        if self.metade_1 is None:
            return

        if not self.dados["valida"]:

            QMessageBox.warning(

                self,

                "Malha inválida",

                "Não é possível exportar "
                "uma malha que falhou na validação."
            )

            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de exportação"
        )

        if not pasta:
            return

        try:

            pasta = Path(pasta)

            arquivo_1 = (
                pasta / "ortese_metade_1.stl"
            )

            arquivo_2 = (
                pasta / "ortese_metade_2.stl"
            )

            if arquivo_1.exists() or arquivo_2.exists():

                resposta = QMessageBox.question(

                    self,

                    "Confirmar substituição",

                    "Já existem arquivos STL com "
                    "esses nomes. Deseja substituí-los?",

                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,

                    QMessageBox.StandardButton.No
                )

                if resposta != QMessageBox.StandardButton.Yes:
                    return

            self.metade_1.export(
                str(arquivo_1)
            )

            self.metade_2.export(
                str(arquivo_2)
            )

            QMessageBox.information(

                self,

                "Exportação concluída",

                "Arquivos STL exportados:\n\n"

                f"{arquivo_1}\n\n"

                f"{arquivo_2}"
            )

            self.statusBar().showMessage(
                "Exportação STL concluída."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro na exportação",

                str(erro)
            )

    # ==================================
    # ESTILO DA INTERFACE
    # ==================================

    def aplicar_estilo(self):

        self.setStyleSheet("""

            QMainWindow, QWidget {

                background-color: #19232d;

                color: #e4ebf0;

                font-size: 13px;
            }

            QGroupBox {

                border: 1px solid #394b59;

                border-radius: 8px;

                margin-top: 15px;

                padding-top: 14px;

                padding-bottom: 8px;

                font-weight: bold;
            }

            QGroupBox::title {

                subcontrol-origin: margin;

                left: 12px;

                color: #63cbd0;
            }

            QDoubleSpinBox,
            QSpinBox,
            QComboBox {

                background-color: #101820;

                border: 1px solid #40525f;

                border-radius: 5px;

                padding: 6px;

                min-height: 20px;
            }

            QComboBox QAbstractItemView {

                background-color: #19232d;

                selection-background-color: #19868c;

                color: white;
            }

            QPushButton {

                background-color: #19868c;

                border: none;

                border-radius: 6px;

                padding: 11px;

                font-weight: bold;

                color: white;
            }

            QPushButton:hover {

                background-color: #25a3aa;
            }

            QPushButton:pressed {

                background-color: #146b70;
            }

            QPushButton:disabled {

                background-color: #394b59;

                color: #81909a;
            }

            QCheckBox {

                spacing: 8px;

                padding: 4px;
            }

            QProgressBar {

                background-color: #101820;

                border: 1px solid #40525f;

                border-radius: 5px;

                text-align: center;

                min-height: 18px;

                color: white;
            }

            QProgressBar::chunk {

                background-color: #249c8d;

                border-radius: 4px;
            }

            QScrollArea {

                border: none;
            }

            QScrollBar:vertical {

                background: #101820;

                width: 10px;
            }

            QScrollBar::handle:vertical {

                background: #40525f;

                border-radius: 5px;

                min-height: 30px;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {

                height: 0px;
            }

            QStatusBar {

                background-color: #101820;

                color: #9eb4c2;
            }

            QToolTip {

                background-color: #19232d;

                color: white;

                border: 1px solid #40525f;
            }

        """)

    # ==================================
    # ENCERRAMENTO
    # ==================================

    def closeEvent(self, event):

        self.plotter.close()

        super().closeEvent(event)


# ======================================
# INICIALIZACAO DO SOFTWARE
# ======================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    janela = Ortho3D()

    janela.show()

    sys.exit(app.exec())

