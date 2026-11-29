import os

os.environ["QT_API"] = "pyside6"

import json
import time

from pathlib import Path

import numpy as np
import pyvista as pv

from gerenciador_opengl import VisualizadorSeguro as QtInteractor

from PySide6.QtCore import (
    QThread,
    Signal
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QScrollArea,
    QComboBox,
    QDoubleSpinBox,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QLabel,
    QFileDialog,
    QMessageBox,
    QProgressBar,
    QSplitter
)

from PySide6.QtCore import Qt

from geometry import gerar_ortese

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from modelos.validacao_anatomica import (
    validar_ortese
)

from validation import (
    qualidade_triangulos
)


MATERIAIS = {
    "PLA": 1.24,
    "PETG": 1.27,
    "ABS": 1.04,
    "TPU": 1.21
}


# ==========================================
# CONVERSAO PARA PYVISTA
# ==========================================


def aplicar_parametros(
        self,
        tipo,
        parametros
    ):

        if self.ocupado():

            raise RuntimeError(
                "Existe um processamento ativo."
            )

        indice = self.tipo.findData(tipo)

        if indice < 0:

            raise ValueError(
                "Tipo de modelo desconhecido."
            )

        self.tipo.setCurrentIndex(indice)

        self.alterar_tipo()

        anatomicos = parametros.get(
            "parametros_anatomicos", {}
        )

        valores = {

            **parametros,

            **anatomicos
        }

        campos = {

            "comprimento":
                "comprimento",

            "comprimento_antebraco":
                "comprimento_antebraco",

            "comprimento_braco":
                "comprimento_braco",

            "comprimento_palmar":
                "comprimento_palmar",

            "largura_superior":
                "largura_superior",

            "profundidade_superior":
                "profundidade_superior",

            "largura_pulso":
                "largura_punho",

            "profundidade_pulso":
                "profundidade_punho",

            "largura_punho":
                "largura_punho",

            "profundidade_punho":
                "profundidade_punho",

            "largura_palma":
                "largura_palma",

            "profundidade_palma":
                "profundidade_palma",

            "raio_curvatura":
                "raio_curvatura",

            "angulo_flexao":
                "angulo_flexao",

            "folga":
                "folga",

            "espessura":
                "espessura",

            "parede":
                "parede",

            "margem":
                "margem",

            "n_pontos":
                "pontos",

            "separacao":
                "separacao",

            "area_maxima":
                "area_maxima",

            "semente":
                "semente",

            "altura_polegar":
                "altura_polegar",

            "abertura_angular_polegar":
                "abertura_polegar",

            "centro_angular_polegar":
                "centro_polegar",

            "posicao_polegar":
                "posicao_polegar",

            "protecao_polegar":
                "protecao_polegar",

            "quantidade_fixacoes":
                "quantidade_fixacoes",

            "largura_fenda":
                "largura_fenda",

            "altura_fenda":
                "altura_fenda",

            "largura_fixacao":
                "largura_fixacao",

            "altura_fixacao":
                "altura_fixacao",

            "reforco_minimo":
                "reforco"
        }

        for chave, atributo in campos.items():

            if chave not in valores:
                continue

            campo = getattr(
                self,
                atributo,
                None
            )

            if campo is None:

                raise ValueError(
                    f"Campo inexistente: {atributo}"
                )

            valor = valores[chave]

            if not (
                campo.minimum()
                <= valor
                <= campo.maximum()
            ):

                raise ValueError(
                    f"Valor fora do intervalo: "
                    f"{chave} = {valor}"
                )

            campo.setValue(valor)

        # LATERALIDADE

        lateralidade = valores.get(
            "lateralidade"
        )

        if lateralidade is not None:

            indice = self.lateralidade.findData(
                lateralidade
            )

            if indice < 0:

                indice = self.lateralidade.findText(
                    lateralidade.capitalize()
                )

            if indice < 0:

                raise ValueError(
                    "Lateralidade desconhecida."
                )

            self.lateralidade.setCurrentIndex(
                indice
            )

        # FECHAMENTO

        fechamento = valores.get(

            "com_fechamento",

            valores.get(
                "com_fixacao",
                True
            )
        )

        self.com_fechamento.setChecked(
            bool(fechamento)
        )

        # MATERIAL

        densidade = valores.get("densidade")

        if densidade is not None:

            materiais = {

                "PLA": 1.24,

                "PETG": 1.27,

                "ABS": 1.04,

                "TPU": 1.21
            }

            encontrado = False

            for i in range(
                self.material.count()
            ):

                nome = self.material.itemText(i)

                for material, rho in materiais.items():

                    if (
                        nome.upper().startswith(material)
                        and abs(rho - densidade) < 0.0001
                    ):

                        self.material.setCurrentIndex(i)

                        encontrado = True

                        break

                if encontrado:
                    break

            if not encontrado:

                raise ValueError(
                    "Material nao reconhecido."
                )

        self.marcar_alteracao()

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
# PROCESSAMENTO EM SEGUNDO PLANO
# ==========================================

class WorkerAnatomico(QThread):

    resultado = Signal(object)
    erro = Signal(str)
    mensagem = Signal(str)

    def __init__(
        self,
        tipo,
        parametros
    ):

        super().__init__()

        self.tipo = tipo
        self.parametros = parametros

    def run(self):

        try:

            inicio = time.perf_counter()

            self.mensagem.emit(
                "Gerando geometria..."
            )

            if self.tipo == "tubular":

                m1, m2, dados = gerar_ortese(
                    **self.parametros
                )

            else:

                m1, m2, dados = (
                    gerar_modelo_voronoi(
                        tipo=self.tipo,
                        **self.parametros
                    )
                )

            dados["tipo"] = self.tipo

            dados["tempo_geracao"] = (
                time.perf_counter() - inicio
            )

            self.mensagem.emit(
                "Executando validacao geometrica..."
            )

            inicio_validacao = (
                time.perf_counter()
            )

            validacao = validar_ortese(
                m1,
                m2
            )

            dados["tempo_validacao"] = (
                time.perf_counter()
                - inicio_validacao
            )

            dados["qualidade_media"] = (
                validacao["qualidade_media"]
            )

            dados["aprovada"] = bool(
                dados["valida"]
                and validacao["aprovada"]
            )

            self.resultado.emit({

                "metade_1": m1,

                "metade_2": m2,

                "dados": dados,

                "validacao": validacao,

                "parametros": self.parametros,

                "tipo": self.tipo
            })

        except Exception as erro:

            self.erro.emit(str(erro))


# ==========================================
# INTERFACE ANATOMICA
# ==========================================

class InterfaceAnatomica(QWidget):

    modelo_atualizado = Signal()

    def __init__(self):

        super().__init__()

        self.metade_1 = None
        self.metade_2 = None

        self.dados = None
        self.validacao = None
        self.parametros = None

        self.tipo_gerado = None

        self.worker = None

        self.controles = []

        self.criar_interface()


    # ======================================
    # CRIACAO DOS CAMPOS
    # ======================================

    def campo_decimal(
        self,
        valor,
        minimo,
        maximo,
        passo=1,
        sufixo=" mm"
    ):

        campo = QDoubleSpinBox()

        campo.setRange(
            minimo,
            maximo
        )

        campo.setDecimals(2)

        campo.setSingleStep(passo)

        campo.setValue(valor)

        campo.setSuffix(sufixo)

        campo.valueChanged.connect(
            self.marcar_alteracao
        )

        self.controles.append(campo)

        return campo


    def campo_inteiro(
        self,
        valor,
        minimo,
        maximo
    ):

        campo = QSpinBox()

        campo.setRange(
            minimo,
            maximo
        )

        campo.setValue(valor)

        campo.valueChanged.connect(
            self.marcar_alteracao
        )

        self.controles.append(campo)

        return campo


    def campo_checkbox(
        self,
        texto,
        marcado=True
    ):

        campo = QCheckBox(texto)

        campo.setChecked(marcado)

        campo.toggled.connect(
            self.marcar_alteracao
        )

        self.controles.append(campo)

        return campo


    # ======================================
    # INTERFACE PRINCIPAL
    # ======================================

    def criar_interface(self):

        layout = QHBoxLayout(self)

        divisor = QSplitter(
            Qt.Orientation.Horizontal
        )

        layout.addWidget(divisor)

        # Painel de configuracoes

        painel = QWidget()

        painel_layout = QVBoxLayout(
            painel
        )

        titulo = QLabel(
            "Modelagem anatomica"
        )

        titulo.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
        )

        painel_layout.addWidget(titulo)

        aviso = QLabel(
            "Protótipo acadêmico. "
            "Não destinado ao uso clínico."
        )

        aviso.setWordWrap(True)

        painel_layout.addWidget(aviso)

        # ==================================
        # TIPO DE ORTESE
        # ==================================

        grupo_tipo = QGroupBox(
            "Tipo de ortese"
        )

        form_tipo = QFormLayout(
            grupo_tipo
        )

        self.tipo = QComboBox()

        self.tipo.addItem(
            "Tubular",
            "tubular"
        )

        self.tipo.addItem(
            "Antebraquiopalmar - Radio",
            "radio"
        )

        self.tipo.addItem(
            "Braquiopalmar - Cotovelo",
            "cotovelo"
        )

        self.tipo.setCurrentIndex(1)

        self.lateralidade = QComboBox()

        self.lateralidade.addItems([
            "direito",
            "esquerdo"
        ])

        form_tipo.addRow(
            "Modelo:",
            self.tipo
        )

        form_tipo.addRow(
            "Lateralidade:",
            self.lateralidade
        )

        self.controles.extend([
            self.tipo,
            self.lateralidade
        ])

        self.lateralidade.currentIndexChanged.connect(
            self.marcar_alteracao
        )

        painel_layout.addWidget(
            grupo_tipo
        )

        # ==================================
        # DIMENSOES ANATOMICAS
        # ==================================

        self.grupo_anatomia = QGroupBox(
            "Dimensoes anatomicas"
        )

        self.form_anatomia = QFormLayout(
            self.grupo_anatomia
        )

        self.comprimento = (
            self.campo_decimal(
                230, 80, 600
            )
        )

        self.comprimento_antebraco = (
            self.campo_decimal(
                180, 80, 400
            )
        )

        self.comprimento_braco = (
            self.campo_decimal(
                100, 50, 400
            )
        )

        self.comprimento_palmar = (
            self.campo_decimal(
                50, 25, 120
            )
        )

        self.largura_superior = (
            self.campo_decimal(
                80, 30, 180
            )
        )

        self.profundidade_superior = (
            self.campo_decimal(
                60, 25, 180
            )
        )

        self.largura_punho = (
            self.campo_decimal(
                50, 25, 120
            )
        )

        self.profundidade_punho = (
            self.campo_decimal(
                35, 20, 100
            )
        )

        self.largura_palma = (
            self.campo_decimal(
                75, 35, 140
            )
        )

        self.profundidade_palma = (
            self.campo_decimal(
                28, 15, 100
            )
        )

        self.raio_curvatura = (
            self.campo_decimal(
                60, 30, 200
            )
        )

        self.angulo_flexao = (
            self.campo_decimal(
                90,
                15,
                120,
                5,
                " graus"
            )
        )

        campos_anatomicos = [

            (
                "Comprimento tubular:",
                self.comprimento
            ),

            (
                "Comprimento do braco:",
                self.comprimento_braco
            ),

            (
                "Comprimento do antebraco:",
                self.comprimento_antebraco
            ),

            (
                "Comprimento palmar:",
                self.comprimento_palmar
            ),

            (
                "Largura superior:",
                self.largura_superior
            ),

            (
                "Profundidade superior:",
                self.profundidade_superior
            ),

            (
                "Largura do punho:",
                self.largura_punho
            ),

            (
                "Profundidade do punho:",
                self.profundidade_punho
            ),

            (
                "Largura da palma:",
                self.largura_palma
            ),

            (
                "Profundidade da palma:",
                self.profundidade_palma
            ),

            (
                "Raio da curvatura:",
                self.raio_curvatura
            ),

            (
                "Angulo de flexao:",
                self.angulo_flexao
            )
        ]

        for nome, campo in campos_anatomicos:

            self.form_anatomia.addRow(
                nome,
                campo
            )

        painel_layout.addWidget(
            self.grupo_anatomia
        )

        # ==================================
        # ESTRUTURA VORONOI
        # ==================================

        grupo_estrutura = QGroupBox(
            "Estrutura Voronoi"
        )

        form_estrutura = QFormLayout(
            grupo_estrutura
        )

        self.folga = self.campo_decimal(
            2, 0, 10, 0.5
        )

        self.espessura = self.campo_decimal(
            3, 1, 10, 0.5
        )

        self.parede = self.campo_decimal(
            3, 1, 10, 0.5
        )

        self.margem = self.campo_decimal(
            6, 2, 20
        )

        self.pontos = self.campo_inteiro(
            35, 5, 200
        )

        self.separacao = self.campo_decimal(
            4, 0.5, 20, 0.5, " graus"
        )

        self.area_maxima = (
            self.campo_decimal(
                4,
                0.5,
                30,
                0.5,
                " mm²"
            )
        )

        self.semente = self.campo_inteiro(
            42, 0, 100000
        )

        campos_estrutura = [

            ("Folga:", self.folga),

            ("Espessura:", self.espessura),

            ("Parede:", self.parede),

            ("Margem:", self.margem),

            ("Pontos:", self.pontos),

            ("Separacao:", self.separacao),

            ("Area maxima:", self.area_maxima),

            ("Semente:", self.semente)
        ]

        for nome, campo in campos_estrutura:

            form_estrutura.addRow(
                nome,
                campo
            )

        painel_layout.addWidget(
            grupo_estrutura
        )

        # ==================================
        # ABERTURA DO POLEGAR
        # ==================================

        self.grupo_polegar = QGroupBox(
            "Abertura do polegar"
        )

        form_polegar = QFormLayout(
            self.grupo_polegar
        )

        self.altura_polegar = (
            self.campo_decimal(
                30, 10, 60
            )
        )

        self.abertura_polegar = (
            self.campo_decimal(
                60,
                15,
                120,
                5,
                " graus"
            )
        )

        self.centro_polegar = (
            self.campo_decimal(
                45,
                10,
                170,
                5,
                " graus"
            )
        )

        self.posicao_polegar = (
            self.campo_decimal(
                0.5,
                0.1,
                0.9,
                0.05,
                ""
            )
        )

        self.protecao_polegar = (
            self.campo_decimal(
                5, 1, 15
            )
        )

        form_polegar.addRow(
            "Altura:",
            self.altura_polegar
        )

        form_polegar.addRow(
            "Abertura angular:",
            self.abertura_polegar
        )

        form_polegar.addRow(
            "Centro angular:",
            self.centro_polegar
        )

        form_polegar.addRow(
            "Posicao relativa:",
            self.posicao_polegar
        )

        form_polegar.addRow(
            "Protecao:",
            self.protecao_polegar
        )

        painel_layout.addWidget(
            self.grupo_polegar
        )

        # ==================================
        # SISTEMA DE FECHAMENTO
        # ==================================

        grupo_fixacao = QGroupBox(
            "Sistema de fechamento"
        )

        form_fixacao = QFormLayout(
            grupo_fixacao
        )

        self.com_fechamento = (
            self.campo_checkbox(
                "Adicionar fendas"
            )
        )

        self.quantidade_fixacoes = (
            self.campo_inteiro(
                3, 1, 6
            )
        )

        self.largura_fenda = (
            self.campo_decimal(
                4, 2, 8, 0.5
            )
        )

        self.altura_fenda = (
            self.campo_decimal(
                16, 8, 20
            )
        )

        self.largura_fixacao = (
            self.campo_decimal(
                12, 8, 25
            )
        )

        self.altura_fixacao = (
            self.campo_decimal(
                24, 15, 40
            )
        )

        self.reforco = (
            self.campo_decimal(
                2, 1, 6, 0.5
            )
        )

        form_fixacao.addRow(
            self.com_fechamento
        )

        form_fixacao.addRow(
            "Quantidade por borda:",
            self.quantidade_fixacoes
        )

        form_fixacao.addRow(
            "Largura da regiao:",
            self.largura_fixacao
        )

        form_fixacao.addRow(
            "Altura da regiao:",
            self.altura_fixacao
        )

        form_fixacao.addRow(
            "Largura da fenda:",
            self.largura_fenda
        )

        form_fixacao.addRow(
            "Altura da fenda:",
            self.altura_fenda
        )

        form_fixacao.addRow(
            "Reforco minimo:",
            self.reforco
        )

        painel_layout.addWidget(
            grupo_fixacao
        )

        # ==================================
        # MATERIAL
        # ==================================

        grupo_material = QGroupBox(
            "Material"
        )

        form_material = QFormLayout(
            grupo_material
        )

        self.material = QComboBox()

        self.material.addItems(
            list(MATERIAIS.keys())
        )

        self.material.currentIndexChanged.connect(
            self.marcar_alteracao
        )

        self.controles.append(
            self.material
        )

        form_material.addRow(
            "Material:",
            self.material
        )

        painel_layout.addWidget(
            grupo_material
        )

        # ==================================
        # BOTOES
        # ==================================

        self.botao_gerar = QPushButton(
            "Gerar e validar modelo"
        )

        self.botao_gerar.setMinimumHeight(
            42
        )

        self.botao_gerar.setStyleSheet(
            "background-color: #218e98;"
            "color: white;"
            "font-weight: bold;"
            "border-radius: 5px;"
        )

        self.botao_gerar.clicked.connect(
            self.gerar_modelo
        )

        self.botao_exportar = QPushButton(
            "Exportar STL"
        )

        self.botao_exportar.setEnabled(
            False
        )

        self.botao_exportar.clicked.connect(
            self.exportar_stl
        )

        self.botao_relatorio = QPushButton(
            "Exportar relatorio JSON"
        )

        self.botao_relatorio.setEnabled(
            False
        )

        self.botao_relatorio.clicked.connect(
            self.exportar_relatorio
        )

        self.progresso = QProgressBar()

        self.progresso.setRange(0, 1)

        self.progresso.setValue(0)

        self.status = QLabel(
            "Configure os parametros."
        )

        self.status.setWordWrap(True)

        painel_layout.addWidget(
            self.botao_gerar
        )

        painel_layout.addWidget(
            self.botao_exportar
        )

        painel_layout.addWidget(
            self.botao_relatorio
        )

        painel_layout.addWidget(
            self.progresso
        )

        painel_layout.addWidget(
            self.status
        )

        painel_layout.addStretch()

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setWidget(painel)

        scroll.setMinimumWidth(350)

        divisor.addWidget(scroll)

        # ==================================
        # PAINEL DE VISUALIZACAO
        # ==================================

        painel_visual = QWidget()

        visual_layout = QVBoxLayout(
            painel_visual
        )

        barra = QHBoxLayout()

        self.modo = QComboBox()

        self.modo.addItems([

            "Montado",

            "Explodido",

            "Metade 1",

            "Metade 2",

            "Qualidade dos triangulos"
        ])

        self.modo.currentIndexChanged.connect(
            self.atualizar_visualizacao
        )

        self.wireframe = QCheckBox(
            "Arestas"
        )

        self.wireframe.toggled.connect(
            self.atualizar_visualizacao
        )

        self.transparencia = QCheckBox(
            "Transparencia"
        )

        self.transparencia.toggled.connect(
            self.atualizar_visualizacao
        )

        botao_camera = QPushButton(
            "Restaurar camera"
        )

        botao_camera.clicked.connect(
            self.restaurar_camera
        )

        barra.addWidget(self.modo)

        barra.addWidget(self.wireframe)

        barra.addWidget(self.transparencia)

        barra.addWidget(botao_camera)

        visual_layout.addLayout(barra)

        self.plotter = QtInteractor(
            painel_visual
        )

        self.plotter.set_background(
            "#17232e"
        )

        visual_layout.addWidget(
            self.plotter.interactor,
            stretch=1
        )

        grupo_resultados = QGroupBox(
            "Informacoes do modelo"
        )

        resultados_layout = QVBoxLayout(
            grupo_resultados
        )

        self.informacoes = QLabel(
            "Nenhum modelo gerado."
        )

        self.informacoes.setWordWrap(
            True
        )

        self.informacoes.setTextFormat(
            Qt.TextFormat.PlainText
        )

        resultados_layout.addWidget(
            self.informacoes
        )

        visual_layout.addWidget(
            grupo_resultados
        )

        divisor.addWidget(
            painel_visual
        )

        divisor.setSizes([
            380,
            1000
        ])

        self.tipo.currentIndexChanged.connect(
            self.alterar_tipo
        )

        self.alterar_tipo()

    # ======================================
    # ALTERACAO DO TIPO DE ORTESE
    # ======================================

    def alterar_tipo(self, *_):

        tipo = self.tipo.currentData()

        tubular = tipo == "tubular"

        cotovelo = tipo == "cotovelo"

        campos = [

            (self.comprimento, tubular),

            (
                self.comprimento_antebraco,
                not tubular
            ),

            (
                self.comprimento_palmar,
                not tubular
            ),

            (
                self.comprimento_braco,
                cotovelo
            ),

            (
                self.raio_curvatura,
                cotovelo
            ),

            (
                self.angulo_flexao,
                cotovelo
            ),

            (
                self.largura_superior,
                not cotovelo
            ),

            (
                self.profundidade_superior,
                not cotovelo
            ),

            (
                self.largura_punho,
                not cotovelo
            ),

            (
                self.profundidade_punho,
                not cotovelo
            ),

            (
                self.largura_palma,
                tipo == "radio"
            ),

            (
                self.profundidade_palma,
                tipo == "radio"
            )
        ]

        for campo, visivel in campos:

            campo.setVisible(visivel)

            rotulo = (
                self.form_anatomia.labelForField(
                    campo
                )
            )

            if rotulo is not None:

                rotulo.setVisible(visivel)

        self.grupo_polegar.setVisible(
            not tubular
        )

        self.lateralidade.setEnabled(
            not tubular
        )

        self.semente.setEnabled(
            not tubular
        )

        for campo in [

            self.largura_fenda,

            self.altura_fenda,

            self.largura_fixacao,

            self.altura_fixacao,

            self.reforco

        ]:

            campo.setEnabled(
                not tubular
            )

        self.quantidade_fixacoes.setMaximum(
            3 if tubular else 6
        )

        if tubular:

            self.pontos.setValue(25)

            self.quantidade_fixacoes.setValue(3)

        elif tipo == "radio":

            self.pontos.setValue(35)

            self.quantidade_fixacoes.setValue(3)

        else:

            self.pontos.setValue(70)

            self.quantidade_fixacoes.setValue(4)

        self.marcar_alteracao()


    # ======================================
    # INVALIDAR MODELO ANTERIOR
    # ======================================

    def marcar_alteracao(self, *_):

        self.botao_exportar.setEnabled(
            False
        )

        self.botao_relatorio.setEnabled(
            False
        )

        self.status.setText(
            "Parametros alterados. "
            "Gere novamente o modelo."
        )


    # ======================================
    # OBTER PARAMETROS
    # ======================================

    def obter_parametros(self):

        tipo = self.tipo.currentData()

        densidade = MATERIAIS[
            self.material.currentText()
        ]

        comuns = {

            "folga": self.folga.value(),

            "espessura": self.espessura.value(),

            "parede": self.parede.value(),

            "margem": self.margem.value(),

            "n_pontos": self.pontos.value(),

            "separacao": self.separacao.value(),

            "area_maxima": self.area_maxima.value(),

            "densidade": densidade
        }

        # Modelo tubular original

        if tipo == "tubular":

            return {

                **comuns,

                "comprimento": (
                    self.comprimento.value()
                ),

                "largura_pulso": (
                    self.largura_punho.value()
                ),

                "profundidade_pulso": (
                    self.profundidade_punho.value()
                ),

                "largura_superior": (
                    self.largura_superior.value()
                ),

                "profundidade_superior": (
                    self.profundidade_superior.value()
                ),

                "com_fixacao": (
                    self.com_fechamento.isChecked()
                ),

                "quantidade_fixacoes": (
                    self.quantidade_fixacoes.value()
                )
            }

        # Parametros anatomicos compartilhados

        anatomia = {

            "comprimento_antebraco": (
                self.comprimento_antebraco.value()
            ),

            "comprimento_palmar": (
                self.comprimento_palmar.value()
            ),

            "lateralidade": (
                self.lateralidade.currentText()
            )
        }

        if tipo == "radio":

            anatomia.update({

                "largura_superior": (
                    self.largura_superior.value()
                ),

                "profundidade_superior": (
                    self.profundidade_superior.value()
                ),

                "largura_punho": (
                    self.largura_punho.value()
                ),

                "profundidade_punho": (
                    self.profundidade_punho.value()
                ),

                "largura_palma": (
                    self.largura_palma.value()
                ),

                "profundidade_palma": (
                    self.profundidade_palma.value()
                )
            })

        elif tipo == "cotovelo":

            anatomia.update({

                "comprimento_braco": (
                    self.comprimento_braco.value()
                ),

                "raio_curvatura": (
                    self.raio_curvatura.value()
                ),

                "angulo_flexao": (
                    self.angulo_flexao.value()
                )
            })

        fechamento = (
            self.com_fechamento.isChecked()
        )

        return {

            **comuns,

            "parametros_anatomicos": anatomia,

            "semente": self.semente.value(),

            "altura_polegar": (
                self.altura_polegar.value()
            ),

            "abertura_angular_polegar": (
                self.abertura_polegar.value()
            ),

            "centro_angular_polegar": (
                self.centro_polegar.value()
            ),

            "posicao_polegar": (
                self.posicao_polegar.value()
            ),

            "protecao_polegar": (
                self.protecao_polegar.value()
            ),

            "reservar_fixacoes": fechamento,

            "com_fechamento": fechamento,

            "quantidade_fixacoes": (
                self.quantidade_fixacoes.value()
            ),

            "largura_fixacao": (
                self.largura_fixacao.value()
            ),

            "altura_fixacao": (
                self.altura_fixacao.value()
            ),

            "largura_fenda": (
                self.largura_fenda.value()
            ),

            "altura_fenda": (
                self.altura_fenda.value()
            ),

            "reforco_minimo": (
                self.reforco.value()
            )
        }


    # ======================================
    # GERACAO DO MODELO
    # ======================================

    def ocupado(self):

        return (
            self.worker is not None
            and self.worker.isRunning()
        )


    def gerar_modelo(self):

        if self.ocupado():

            return

        tipo = self.tipo.currentData()

        parametros = (
            self.obter_parametros()
        )

        self.botao_gerar.setEnabled(
            False
        )

        self.botao_exportar.setEnabled(
            False
        )

        self.botao_relatorio.setEnabled(
            False
        )

        for campo in self.controles:

            campo.setEnabled(False)

        self.progresso.setRange(0, 0)

        self.status.setText(
            "Iniciando processamento..."
        )

        self.worker = WorkerAnatomico(

            tipo,

            parametros
        )

        self.worker.mensagem.connect(
            self.status.setText
        )

        self.worker.resultado.connect(
            self.modelo_concluido
        )

        self.worker.erro.connect(
            self.erro_geracao
        )

        self.worker.finished.connect(
            self.liberar_interface
        )

        self.worker.start()


    # ======================================
    # MODELO CONCLUIDO
    # ======================================

    def modelo_concluido(self, resultado):

        self.metade_1 = resultado[
            "metade_1"
        ]

        self.metade_2 = resultado[
            "metade_2"
        ]

        self.dados = resultado[
            "dados"
        ]

        self.validacao = resultado[
            "validacao"
        ]

        self.parametros = resultado[
            "parametros"
        ]

        self.tipo_gerado = resultado[
            "tipo"
        ]

        self.atualizar_informacoes()

        self.atualizar_visualizacao()

        self.restaurar_camera()

        self.botao_exportar.setEnabled(
            self.dados["aprovada"]
        )

        self.botao_relatorio.setEnabled(
            True
        )

        if self.dados["aprovada"]:

            self.status.setText(
                "Modelo gerado e aprovado "
                "nas verificacoes geometricas."
            )

        elif not self.validacao[
            "verificacao_completa"
        ]:

            self.status.setText(
                "Modelo gerado, mas a "
                "validacao esta incompleta."
            )

        else:

            self.status.setText(
                "Modelo gerado, mas "
                "reprovado na validacao."
            )

        self.modelo_atualizado.emit()


    def erro_geracao(self, mensagem):

        self.status.setText(
            "Falha na geracao."
        )

        QMessageBox.critical(

            self,

            "Erro na modelagem",

            mensagem
        )


    def liberar_interface(self):

        for campo in self.controles:

            campo.setEnabled(True)

        tubular = (
            self.tipo.currentData()
            == "tubular"
        )

        self.lateralidade.setEnabled(
            not tubular
        )

        self.semente.setEnabled(
            not tubular
        )

        for campo in [

            self.largura_fenda,

            self.altura_fenda,

            self.largura_fixacao,

            self.altura_fixacao,

            self.reforco

        ]:

            campo.setEnabled(
                not tubular
            )

        self.botao_gerar.setEnabled(
            True
        )

        self.progresso.setRange(0, 1)

        self.progresso.setValue(1)

        if self.worker is not None:

            self.worker.deleteLater()

            self.worker = None


    # ======================================
    # INFORMACOES DO MODELO
    # ======================================

    def atualizar_informacoes(self):

        if self.dados is None:

            return

        d = self.dados

        texto = (

            f"Modelo: {self.tipo_gerado}\n"

            f"Vertices: {d['vertices']:,}\n"

            f"Faces: {d['faces']:,}\n"

            f"Volume: {d['volume']:.2f} cm³\n"

            f"Volume de referencia: "
            f"{d['volume_solido']:.2f} cm³\n"

            f"Massa estimada: "
            f"{d['massa_vazada']:.2f} g\n"

            f"Economia de material: "
            f"{d['economia']:.2f}%\n"

            f"Area vazada 2D: "
            f"{d['area_vazada']:.2f}%\n"

            f"Qualidade media: "
            f"{d['qualidade_media']:.4f}\n"

            f"Quantidade de fendas: "
            f"{d.get('quantidade_fendas', 'N/D')}\n"

            f"Tempo de geracao: "
            f"{d['tempo_geracao']:.3f} s\n"

            f"Tempo de validacao: "
            f"{d['tempo_validacao']:.3f} s\n"

            f"Validacao completa: "
            f"{self.validacao['verificacao_completa']}\n"

            f"Aprovacao geometrica: "
            f"{d['aprovada']}"
        )

        self.informacoes.setText(
            texto
        )


    # ======================================
    # VISUALIZACAO 3D
    # ======================================

    def atualizar_visualizacao(self, *_):

        if self.metade_1 is None:

            return

        camera = self.plotter.camera_position

        self.plotter.clear()

        m1 = self.metade_1.copy()

        m2 = self.metade_2.copy()

        modo = self.modo.currentText()

        if modo == "Explodido":

            largura = max(

                m1.extents[1],

                m2.extents[1]
            )

            deslocamento = max(
                40,
                largura * 0.8
            )

            m1.apply_translation([

                0,

                deslocamento,

                0
            ])

            m2.apply_translation([

                0,

                -deslocamento,

                0
            ])

        modelos = []

        if modo != "Metade 2":

            modelos.append((
                m1,
                "#36a9ae"
            ))

        if modo != "Metade 1":

            modelos.append((
                m2,
                "#4385be"
            ))

        opacidade = (

            0.35

            if self.transparencia.isChecked()

            else 1.0
        )

        for indice, (malha, cor) in enumerate(
            modelos
        ):

            modelo = converter_pyvista(
                malha
            )

            if modo == "Qualidade dos triangulos":

                modelo.cell_data["Qualidade"] = (
                    qualidade_triangulos(
                        malha
                    )
                )

                self.plotter.add_mesh(

                    modelo,

                    scalars="Qualidade",

                    preference="cell",

                    cmap="RdYlGn",

                    clim=[0, 1],

                    show_edges=True,

                    opacity=opacidade,

                    show_scalar_bar=(
                        indice == len(modelos) - 1
                    ),

                    scalar_bar_args={
                        "title": "Qualidade"
                    }
                )

            else:

                self.plotter.add_mesh(

                    modelo,

                    color=cor,

                    opacity=opacidade,

                    show_edges=(
                        self.wireframe.isChecked()
                    ),

                    smooth_shading=True
                )

        self.plotter.add_axes()

        self.plotter.show_grid()

        self.plotter.camera_position = (
            camera
        )

        self.plotter.render()


    def restaurar_camera(self):

        self.plotter.view_isometric()

        self.plotter.reset_camera()

        self.plotter.render()


    # ======================================
    # VERIFICAR MODELO ATUAL
    # ======================================

    def modelo_disponivel(self):

        return (

            self.metade_1 is not None

            and self.metade_2 is not None

            and self.dados is not None

            and self.tipo_gerado
            == self.tipo.currentData()

            and self.parametros
            == self.obter_parametros()

            and not self.ocupado()
        )


    # ======================================
    # EXPORTACAO STL
    # ======================================

    def exportar_stl(self):

        if not self.modelo_disponivel():

            QMessageBox.warning(

                self,

                "Modelo desatualizado",

                "Gere novamente o modelo."
            )

            return

        if not self.dados["aprovada"]:

            QMessageBox.warning(

                self,

                "Exportacao bloqueada",

                "A validacao geometrica "
                "nao foi aprovada."
            )

            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de exportacao"
        )

        if not pasta:

            return

        pasta = Path(pasta)

        nome = self.tipo_gerado

        try:

            self.metade_1.export(

                str(
                    pasta / f"{nome}_metade_1.stl"
                )
            )

            self.metade_2.export(

                str(
                    pasta / f"{nome}_metade_2.stl"
                )
            )

            QMessageBox.information(

                self,

                "Exportacao concluida",

                "As duas metades foram "
                "exportadas com sucesso."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro de exportacao",

                str(erro)
            )


    # ======================================
    # EXPORTACAO JSON
    # ======================================

    def exportar_relatorio(self):

        if not self.modelo_disponivel():

            QMessageBox.warning(

                self,

                "Modelo indisponivel",

                "Gere novamente o modelo."
            )

            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatorio",

            f"{self.tipo_gerado}_relatorio.json",

            "JSON (*.json)"
        )

        if not arquivo:

            return

        if not arquivo.lower().endswith(".json"):

            arquivo += ".json"

        relatorio = {

            "tipo": self.tipo_gerado,

            "parametros": self.parametros,

            "resultados": self.dados,

            "validacao": self.validacao,

            "finalidade": (
                "Prototipo academico experimental"
            )
        }

        try:

            with open(

                arquivo,

                "w",

                encoding="utf-8"

            ) as f:

                json.dump(

                    relatorio,

                    f,

                    indent=4,

                    ensure_ascii=False,

                    default=lambda x: (

                        x.item()

                        if isinstance(x, np.generic)

                        else str(x)
                    )
                )

            QMessageBox.information(

                self,

                "Relatorio",

                "Relatorio salvo com sucesso."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro no relatorio",

                str(erro)
            )
