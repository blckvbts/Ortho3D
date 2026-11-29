
import json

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

    QLabel,

    QDoubleSpinBox,

    QComboBox,

    QPushButton,

    QProgressBar,

    QPlainTextEdit,

    QFileDialog,

    QMessageBox
)

from otimizacao_orientacao import (

    OtimizadorOrientacao,

    identificar_faces_criticas
)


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
# THREAD DE OTIMIZACAO
# ==========================================

class WorkerOtimizacao(QThread):

    progresso = Signal(int, str)

    resultado = Signal(object)

    erro = Signal(str)

    def __init__(
        self,
        malhas,
        configuracao,
        revisao
    ):

        super().__init__()

        self.malhas = [

            malha.copy()

            for malha in malhas
        ]

        self.configuracao = configuracao

        self.revisao = revisao

    def run(self):

        try:

            modelos = []

            relatorios = []

            configuracao = (
                self.configuracao
            )

            for i, malha in enumerate(

                self.malhas
            ):

                otimizador = (

                    OtimizadorOrientacao(

                        malha,

                        mesa=configuracao["mesa"],

                        angulo_limite=(

                            configuracao[
                                "angulo_limite"
                            ]
                        ),

                        peso_suporte=(

                            configuracao[
                                "peso_suporte"
                            ]
                        ),

                        margem=configuracao[
                            "margem"
                        ]
                    )
                )

                def atualizar(
                    percentual,
                    mensagem
                ):

                    self.progresso.emit(

                        int(

                            i * 50

                            + percentual / 2
                        ),

                        f"Metade {i + 1}: "
                        f"{mensagem}"
                    )

                modelo, relatorio = (

                    otimizador.otimizar(

                        passo_global=(

                            configuracao[
                                "passo_global"
                            ]
                        ),

                        candidatos=3,

                        callback=atualizar
                    )
                )

                modelos.append(modelo)

                relatorios.append(
                    relatorio
                )

            self.resultado.emit({

                "modelos": modelos,

                "relatorios": relatorios,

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

class InterfaceOtimizacao(QWidget):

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
    # CAMPOS NUMERICOS
    # ======================================

    def campo(
        self,
        valor,
        minimo,
        maximo,
        passo=1,
        sufixo=""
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
            self.invalidar
        )

        self.controles.append(campo)

        return campo

    # ======================================
    # CONSTRUCAO DA INTERFACE
    # ======================================

    def criar_interface(self):

        layout = QHBoxLayout(self)

        painel = QWidget()

        painel.setMaximumWidth(400)

        esquerda = QVBoxLayout(painel)

        titulo = QLabel(
            "Otimizacao de orientacao"
        )

        titulo.setStyleSheet(

            "font-size: 20px;"

            "font-weight: bold;"
        )

        esquerda.addWidget(titulo)

        grupo = QGroupBox(
            "Volume de impressao"
        )

        formulario = QFormLayout(grupo)

        self.mesa_x = self.campo(

            220, 50, 2000,

            sufixo=" mm"
        )

        self.mesa_y = self.campo(

            220, 50, 2000,

            sufixo=" mm"
        )

        self.mesa_z = self.campo(

            250, 50, 2000,

            sufixo=" mm"
        )

        self.margem = self.campo(

            2, 0, 30,

            passo=0.5,

            sufixo=" mm"
        )

        formulario.addRow(
            "Dimensao X:", self.mesa_x
        )

        formulario.addRow(
            "Dimensao Y:", self.mesa_y
        )

        formulario.addRow(
            "Dimensao Z:", self.mesa_z
        )

        formulario.addRow(
            "Margem:", self.margem
        )

        esquerda.addWidget(grupo)

        grupo_busca = QGroupBox(
            "Parametros de otimizacao"
        )

        formulario = QFormLayout(
            grupo_busca
        )

        self.angulo_limite = self.campo(

            45, 0, 90,

            sufixo=" graus"
        )

        self.peso_suporte = self.campo(

            80, 0, 100,

            passo=5,

            sufixo=" %"
        )

        self.passo_global = QComboBox()

        self.passo_global.addItem(

            "Rapida - 60 graus",

            60
        )

        self.passo_global.addItem(

            "Equilibrada - 30 graus",

            30
        )

        self.passo_global.addItem(

            "Detalhada - 15 graus",

            15
        )

        self.passo_global.setCurrentIndex(1)

        self.passo_global.currentIndexChanged.connect(

            self.invalidar
        )

        self.controles.append(
            self.passo_global
        )

        formulario.addRow(

            "Angulo limite:",

            self.angulo_limite
        )

        formulario.addRow(

            "Peso dos suportes:",

            self.peso_suporte
        )

        formulario.addRow(

            "Resolucao da busca:",

            self.passo_global
        )

        esquerda.addWidget(
            grupo_busca
        )

        self.botao_otimizar = QPushButton(

            "Otimizar orientacoes"
        )

        self.botao_otimizar.clicked.connect(

            self.iniciar
        )

        esquerda.addWidget(
            self.botao_otimizar
        )

        self.progresso = QProgressBar()

        self.progresso.setRange(
            0, 100
        )

        esquerda.addWidget(
            self.progresso
        )

        self.status = QLabel(

            "Gere um modelo na aba Modelagem."
        )

        self.status.setWordWrap(True)

        esquerda.addWidget(
            self.status
        )

        self.selecao = QComboBox()

        self.selecao.addItems([

            "Metade 1",

            "Metade 2"
        ])

        self.selecao.currentIndexChanged.connect(

            self.visualizar
        )

        esquerda.addWidget(
            self.selecao
        )

        self.texto = QPlainTextEdit()

        self.texto.setReadOnly(True)

        esquerda.addWidget(
            self.texto
        )

        self.botao_exportar = QPushButton(

            "Exportar STL otimizado"
        )

        self.botao_exportar.clicked.connect(

            self.exportar
        )

        self.botao_exportar.setEnabled(False)

        esquerda.addWidget(
            self.botao_exportar
        )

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

            "mesa": [

                self.mesa_x.value(),

                self.mesa_y.value(),

                self.mesa_z.value()
            ],

            "margem":
                self.margem.value(),

            "angulo_limite":
                self.angulo_limite.value(),

            "peso_suporte":

                self.peso_suporte.value() / 100,

            "passo_global":

                self.passo_global.currentData()
        }

    def ocupado(self):

        return (

            self.worker is not None

            and self.worker.isRunning()
        )

    def invalidar(self, *_):

        self.resultado = None

        self.botao_exportar.setEnabled(False)

        self.texto.clear()

        self.plotter.clear()

        self.status.setText(

            "Otimizacao desatualizada."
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
    # INICIAR OTIMIZACAO
    # ======================================

    def iniciar(self):

        if self.ocupado():
            return

        if not self.gerenciador.disponivel():

            QMessageBox.warning(

                self,

                "Modelo indisponivel",

                "Gere um modelo atualizado."
            )

            return

        relatorio = (

            self.gerenciador.obter_relatorio()
        )

        if not relatorio.get(
            "aprovada", False
        ):

            QMessageBox.warning(

                self,

                "Validacao geometrica",

                "O modelo precisa ser aprovado "
                "nas verificacoes geometricas."
            )

            return

        self.invalidar()

        malhas = (

            self.gerenciador.obter_malhas()
        )

        self.worker = WorkerOtimizacao(

            malhas,

            self.obter_configuracao(),

            relatorio["revisao"]
        )

        self.worker.progresso.connect(

            self.atualizar_progresso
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

        self.botao_otimizar.setEnabled(False)

        self.progresso.setValue(0)

        self.worker.start()

    def atualizar_progresso(
        self,
        percentual,
        mensagem
    ):

        self.progresso.setValue(
            percentual
        )

        self.status.setText(
            mensagem
        )

    # ======================================
    # RESULTADOS
    # ======================================

    def concluir(self, resultado):

        self.resultado = resultado

        if not self.resultado_atual():

            self.invalidar()

            return

        cabe = all(

            modelo is not None

            for modelo in resultado["modelos"]
        )

        if cabe:

            self.status.setText(

                "Orientacoes compativeis encontradas."
            )

        else:

            self.status.setText(

                "Uma ou mais metades nao possuem "
                "orientacao compativel encontrada."
            )

        self.visualizar()

    def tratar_erro(self, mensagem):

        self.status.setText(
            "Erro na otimizacao."
        )

        QMessageBox.critical(

            self,

            "Erro",

            mensagem
        )

    def liberar_interface(self):

        for campo in self.controles:

            campo.setEnabled(True)

        self.botao_otimizar.setEnabled(True)

        pode_exportar = (

            self.resultado_atual()

            and all(

                modelo is not None

                for modelo in self.resultado[
                    "modelos"
                ]
            )
        )

        self.botao_exportar.setEnabled(
            bool(pode_exportar)
        )

        if self.worker is not None:

            self.worker.deleteLater()

            self.worker = None

    # ======================================
    # VISUALIZACAO
    # ======================================

    def visualizar(self, *_):

        if not self.resultado_atual():
            return

        indice = self.selecao.currentIndex()

        modelo = self.resultado[
            "modelos"
        ][indice]

        relatorio = self.resultado[
            "relatorios"
        ][indice]

        self.plotter.clear()

        mesa = relatorio["mesa_mm"]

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

            opacity=0.3
        )

        plano = pv.Plane(

            center=(

                mesa[0] / 2,

                mesa[1] / 2,

                0
            ),

            direction=(0, 0, 1),

            i_size=mesa[0],

            j_size=mesa[1]
        )

        self.plotter.add_mesh(

            plano,

            color="gray",

            opacity=0.2
        )

        if modelo is not None:

            superficie = converter_pyvista(
                modelo
            )

            mascara = (

                identificar_faces_criticas(

                    modelo,

                    relatorio["angulo_limite"]
                )
            )

            superficie.cell_data["Critica"] = (

                mascara.astype(int)
            )

            self.plotter.add_mesh(

                superficie,

                scalars="Critica",

                cmap=[

                    "#218e98",

                    "#d95340"
                ],

                clim=[0, 1],

                show_scalar_bar=False
            )

        self.plotter.add_axes()

        self.plotter.view_isometric()

        self.plotter.reset_camera()

        self.plotter.render()

        linhas = []

        for chave in [

            "original",

            "basica",

            "avancada"
        ]:

            dados = relatorio[chave]

            linhas.extend([

                chave.upper(),

                "-" * 35,

                f'Angulos: {dados["angulos"]}',

                f'Altura: {dados["altura_mm"]:.2f} mm',

                f'Area critica: '
                f'{dados["percentual_critico"]:.2f}%',

                f'Custo: {dados["custo"]:.6f}',

                f'Cabe: {dados["cabe_na_mesa"]}',

                ""
            ])

        linhas.extend([

            f'Orientacoes avaliadas: '
            f'{relatorio["orientacoes_avaliadas"]}',

            f'Tempo: {relatorio["tempo_s"]:.2f} s'
        ])

        self.texto.setPlainText(

            "\n".join(linhas)
        )

    # ======================================
    # EXPORTACAO
    # ======================================

    def exportar(self):

        if self.ocupado():
            return

        if not self.resultado_atual():

            QMessageBox.warning(

                self,

                "Resultado desatualizado",

                "Execute novamente a otimizacao."
            )

            return

        relatorio_modelo = (

            self.gerenciador.obter_relatorio()
        )

        if not relatorio_modelo.get(
            "aprovada", False
        ):

            return

        modelos = self.resultado[
            "modelos"
        ]

        if any(
            modelo is None
            for modelo in modelos
        ):

            return

        pasta = QFileDialog.getExistingDirectory(

            self,

            "Selecionar pasta de exportacao"
        )

        if not pasta:
            return

        pasta = Path(pasta)

        try:

            originais = (

                self.gerenciador.obter_malhas()
            )

            for i, modelo in enumerate(modelos):

                if not modelo.is_volume:

                    raise ValueError(

                        "Malha otimizada invalida."
                    )

                if not np.isclose(

                    modelo.volume,

                    originais[i].volume,

                    rtol=1e-6
                ):

                    raise ValueError(

                        "Volume nao preservado."
                    )

            from datetime import datetime

            destino = pasta / (

                "otimizacao_"

                + datetime.now().strftime(

                    "%Y%m%d_%H%M%S_%f"
                )
            )

            destino.mkdir(
                exist_ok=False
            )

            for i, modelo in enumerate(

                modelos,

                start=1
            ):

                modelo.export(

                    destino /

                    f"metade_{i}_otimizada.stl"
                )

            dados = {

                "configuracao":

                    self.resultado[
                        "configuracao"
                    ],

                "relatorios":

                    self.resultado[
                        "relatorios"
                    ],

                "finalidade":

                    "Prototipo experimental. "
                    "Nao destinado ao uso clinico."
            }

            with open(

                destino / "otimizacao.json",

                "w",

                encoding="utf-8"
            ) as f:

                json.dump(

                    dados,

                    f,

                    indent=4,

                    ensure_ascii=False
                )

            QMessageBox.information(

                self,

                "Exportacao concluida",

                f"Arquivos salvos em:\n{destino}"
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro na exportacao",

                str(erro)
            )

