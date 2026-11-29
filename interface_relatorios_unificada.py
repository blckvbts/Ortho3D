
import json

from pathlib import Path

from tempfile import TemporaryDirectory

import numpy as np

import pyvista as pv

from matplotlib.figure import Figure

from matplotlib.backends.backend_agg import (
    FigureCanvasAgg
)

from PySide6.QtWidgets import (

    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QPlainTextEdit,
    QFileDialog,
    QMessageBox,
    QLineEdit,
    QFormLayout,
    QGroupBox,
    QApplication
)

from validation import qualidade_triangulos


# ==========================================
# FUNCOES AUXILIARES
# ==========================================

def converter_json(objeto):

    if isinstance(objeto, np.generic):
        return objeto.item()

    if isinstance(objeto, np.ndarray):
        return objeto.tolist()

    if isinstance(objeto, Path):
        return str(objeto)

    raise TypeError(
        f"Tipo nao serializavel: {type(objeto)}"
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
# CAPTURA INDEPENDENTE DO MODELO
# ==========================================

def gerar_imagem_modelo(

    metade_1,

    metade_2,

    arquivo,

    qualidade=False
):

    plotter = pv.Plotter(

        off_screen=True,

        window_size=(1400, 1000)
    )

    try:

        plotter.set_background("white")

        for indice, malha in enumerate(

            [metade_1, metade_2]
        ):

            superficie = converter_pyvista(
                malha
            )

            if qualidade:

                superficie.cell_data[
                    "Qualidade"
                ] = qualidade_triangulos(
                    malha
                )

                plotter.add_mesh(

                    superficie,

                    scalars="Qualidade",

                    cmap="RdYlGn",

                    clim=[0, 1],

                    show_edges=True,

                    scalar_bar_args={

                        "title": "Qualidade",

                        "color": "black"
                    }
                )

            else:

                cores = [

                    "#218e98",

                    "#65b8c0"
                ]

                plotter.add_mesh(

                    superficie,

                    color=cores[indice],

                    smooth_shading=True
                )

        plotter.add_axes()

        plotter.view_isometric()

        plotter.reset_camera()

        plotter.show(

            screenshot=str(arquivo),

            auto_close=False
        )

    finally:

        plotter.close()


# ==========================================
# HISTOGRAMA DA QUALIDADE
# ==========================================

def gerar_histograma(
    metade_1,
    metade_2,
    arquivo
):

    q1 = qualidade_triangulos(
        metade_1
    )

    q2 = qualidade_triangulos(
        metade_2
    )

    figura = Figure(
        figsize=(8, 4.5)
    )

    FigureCanvasAgg(figura)

    ax = figura.add_subplot(111)

    ax.hist(

        [q1, q2],

        bins=np.linspace(0, 1, 21),

        label=[
            "Metade 1",
            "Metade 2"
        ],

        color=[
            "#218e98",
            "#173344"
        ]
    )

    ax.set_title(

        "Distribuição da qualidade "
        "dos triângulos"
    )

    ax.set_xlabel(
        "Qualidade"
    )

    ax.set_ylabel(
        "Quantidade de triângulos"
    )

    ax.set_xlim(0, 1)

    ax.grid(
        True,
        alpha=0.2
    )

    ax.legend()

    figura.tight_layout()

    figura.savefig(

        str(arquivo),

        dpi=180
    )

    figura.clear()


# ==========================================
# GRAFICO DE ECONOMIA
# ==========================================

def gerar_grafico_economia(
    dados,
    arquivo
):

    volume_solido = dados.get(
        "volume_solido"
    )

    volume_vazado = dados.get(
        "volume"
    )

    if (

        volume_solido is None

        or volume_vazado is None
    ):

        return False

    figura = Figure(
        figsize=(7, 4)
    )

    FigureCanvasAgg(figura)

    ax = figura.add_subplot(111)

    valores = [

        volume_solido,

        volume_vazado
    ]

    barras = ax.bar(

        [
            "Referência",
            "Voronoi"
        ],

        valores,

        color=[
            "#a5afb6",
            "#218e98"
        ]
    )

    for barra, valor in zip(

        barras,
        valores
    ):

        ax.annotate(

            f"{valor:.2f} cm³",

            (

                barra.get_x()
                + barra.get_width() / 2,

                barra.get_height()
            ),

            xytext=(0, 5),

            textcoords="offset points",

            ha="center"
        )

    ax.set_ylabel(
        "Volume (cm³)"
    )

    ax.set_title(
        "Comparação do consumo de material"
    )

    ax.set_ylim(

        0,

        max(valores) * 1.2
        if max(valores) > 0 else 1
    )

    ax.grid(

        True,

        axis="y",

        alpha=0.2
    )

    figura.tight_layout()

    figura.savefig(

        str(arquivo),

        dpi=180
    )

    figura.clear()

    return True


# ==========================================
# INTERFACE DE RELATORIOS
# ==========================================

class InterfaceRelatoriosUnificada(QWidget):

    def __init__(
        self,
        gerenciador
    ):

        super().__init__()

        self.gerenciador = gerenciador

        self.interface_fabricacao = None

        self.exportando = False

        self.criar_interface()

        self.gerenciador.modelo_atualizado.connect(
            self.atualizar
        )

        self.gerenciador.modelo_invalidado.connect(
            self.limpar
        )

    def definir_interface_fabricacao(
        self,
        interface
    ):

        self.interface_fabricacao = interface

    def obter_relatorio_integrado(self):
        relatorio = self.gerenciador.obter_relatorio()
        segmentacao = getattr(self, "interface_segmentacao", None)
        if segmentacao is not None and segmentacao.resultado_atual():
            resultado = segmentacao.resultado
            relatorio["segmentacao"] = {
                "configuracao": resultado["configuracao"],
                "relatorio": resultado["relatorio"]
            }
        experimentos = getattr(self, "interface_experimentos", None)
        ciencia = getattr(experimentos, "resultados_cientificos_relatorio", {})
        relatorio["experimentos_cientificos"] = {}
        for chave, dados in ciencia.items():
            relatorio["experimentos_cientificos"][chave] = {
                "pasta": dados["pasta"],
                "graficos": dados.get("graficos", []),
                "tabelas": {
                    nome: {"colunas": list(tabela.columns),
                           "linhas": tabela.astype(object).where(tabela.notna(), None).values.tolist()}
                    for nome, tabela in dados["tabelas"].items() if tabela is not None
                }
            }
        return relatorio

    def ocupado(self):

        return self.exportando

    # ======================================
    # CONSTRUCAO DA INTERFACE
    # ======================================

    def criar_interface(self):

        layout = QVBoxLayout(self)

        titulo = QLabel(
            "Documentação técnica do modelo"
        )

        titulo.setStyleSheet(

            "font-size: 22px;"

            "font-weight: bold;"
        )

        layout.addWidget(titulo)

        grupo = QGroupBox(
            "Identificação do relatório"
        )

        formulario = QFormLayout(grupo)

        self.autor = QLineEdit()

        self.autor.setPlaceholderText(

            "Nome do autor ou integrantes"
        )

        self.instituicao = QLineEdit(

            "Instituto Federal do Maranhão - IFMA"
        )

        formulario.addRow(

            "Autor(es):",

            self.autor
        )

        formulario.addRow(

            "Instituição:",

            self.instituicao
        )

        layout.addWidget(grupo)

        botoes = QHBoxLayout()

        self.botao_pdf = QPushButton(

            "Exportar relatório PDF"
        )

        self.botao_pdf.clicked.connect(
            self.exportar_pdf
        )

        self.botao_json = QPushButton(

            "Exportar JSON"
        )

        self.botao_json.clicked.connect(
            self.exportar_json
        )

        self.botao_txt = QPushButton(

            "Exportar TXT"
        )

        self.botao_txt.clicked.connect(
            self.exportar_txt
        )

        botoes.addWidget(self.botao_pdf)

        botoes.addWidget(self.botao_json)

        botoes.addWidget(self.botao_txt)

        layout.addLayout(botoes)

        self.status = QLabel()

        layout.addWidget(self.status)

        self.texto = QPlainTextEdit()

        self.texto.setReadOnly(True)

        layout.addWidget(self.texto)

        self.limpar()

    # ======================================
    # ATUALIZACAO
    # ======================================

    def atualizar(self):

        if not self.gerenciador.disponivel():

            self.limpar()

            return

        relatorio = (

            self.obter_relatorio_integrado()
        )

        dados = relatorio["dados"]

        linhas = [

            "=" * 55,

            "ORTHO3D - RELATÓRIO TÉCNICO",

            "=" * 55,

            "",

            f"Modelo: {relatorio['nome']}",

            f"Tipo: {relatorio['tipo']}",

            f"Revisão: {relatorio['revisao']}",

            "",

            "RESULTADOS GEOMÉTRICOS",

            "-" * 55
        ]

        indicadores = [

            ("vertices", "Vértices"),

            ("faces", "Faces"),

            ("volume", "Volume (cm³)"),

            (
                "volume_solido",
                "Volume de referência (cm³)"
            ),

            (
                "massa_vazada",
                "Massa estimada (g)"
            ),

            (
                "economia",
                "Economia de material (%)"
            ),

            (
                "area_vazada",
                "Área vazada (%)"
            ),

            (
                "qualidade_media",
                "Qualidade média"
            ),

            (
                "tempo_geracao",
                "Tempo de geração (s)"
            ),

            (
                "tempo_validacao",
                "Tempo de validação (s)"
            )
        ]

        for chave, nome in indicadores:

            valor = dados.get(chave)

            if valor is None:

                valor = "Não disponível"

            elif isinstance(

                valor,

                (float, np.floating)
            ):

                valor = f"{valor:.4f}"

            linhas.append(

                f"{nome}: {valor}"
            )

        secoes = [

            (
                "PARÂMETROS",
                relatorio["parametros"]
            ),

            (
                "VALIDAÇÃO GEOMÉTRICA",
                relatorio["validacao"]
            ),

            (
                "FABRICAÇÃO ADITIVA",
                relatorio["fabricacao"]
            )
        ]

        for titulo, conteudo in secoes:

            linhas.extend([

                "",

                titulo,

                "-" * 55
            ])

            if conteudo is None:

                linhas.append(
                    "Não disponível."
                )

            else:

                linhas.append(

                    json.dumps(

                        conteudo,

                        indent=4,

                        ensure_ascii=False,

                        default=converter_json
                    )
                )

        linhas.extend([

            "",

            "FINALIDADE",

            "-" * 55,

            relatorio["finalidade"]
        ])

        self.texto.setPlainText(

            "\n".join(linhas)
        )

        self.status.setText(

            "Relatório disponível."
        )

        self.botao_pdf.setEnabled(True)

        self.botao_json.setEnabled(True)

        self.botao_txt.setEnabled(True)

    # ======================================
    # EXPORTACAO PDF
    # ======================================

    def exportar_pdf(self):

        if self.exportando:
            return

        if not self.gerenciador.disponivel():

            QMessageBox.warning(

                self,

                "Modelo indisponível",

                "Gere um modelo atualizado."
            )

            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatório PDF",

            f"Ortho3D_{self.gerenciador.tipo}.pdf",

            "PDF (*.pdf)"
        )

        if not arquivo:
            return

        if not arquivo.lower().endswith(".pdf"):

            arquivo += ".pdf"

        self.exportando = True

        self.botao_pdf.setEnabled(False)

        self.status.setText(

            "Gerando imagens e relatório PDF..."
        )

        try:

            # Importacao tardia para evitar
            # falhas na abertura do programa.

            from pdf_unificado import (
                gerar_pdf_unificado
            )

            relatorio = (

                self.obter_relatorio_integrado()
            )

            metade_1, metade_2 = (

                self.gerenciador.obter_malhas()
            )

            with TemporaryDirectory() as pasta:

                pasta = Path(pasta)

                imagem_modelo = (

                    pasta / "modelo.png"
                )

                imagem_qualidade = (

                    pasta / "qualidade.png"
                )

                imagem_histograma = (

                    pasta / "histograma.png"
                )

                imagem_economia = (

                    pasta / "economia.png"
                )

                # MODELO TRIDIMENSIONAL

                gerar_imagem_modelo(

                    metade_1,

                    metade_2,

                    imagem_modelo
                )

                # MAPA DE QUALIDADE

                gerar_imagem_modelo(

                    metade_1,

                    metade_2,

                    imagem_qualidade,

                    qualidade=True
                )

                # HISTOGRAMA

                gerar_histograma(

                    metade_1,

                    metade_2,

                    imagem_histograma
                )

                # ECONOMIA DE MATERIAL

                sucesso = gerar_grafico_economia(

                    relatorio["dados"],

                    imagem_economia
                )

                if not sucesso:

                    imagem_economia = None

                # IMAGEM DA FABRICACAO

                imagem_fabricacao = None

                interface = (
                    self.interface_fabricacao
                )

                if (

                    interface is not None

                    and interface.resultado_atual()

                    and not interface.ocupado()
                ):

                    imagem_fabricacao = (

                        pasta / "fabricacao.png"
                    )

                    interface.plotter.render()

                    interface.plotter.screenshot(

                        str(imagem_fabricacao)
                    )

                # CONSTRUCAO DO DOCUMENTO

                gerar_pdf_unificado(

                    arquivo=arquivo,

                    relatorio=relatorio,

                    imagem_modelo=imagem_modelo,

                    imagem_qualidade=imagem_qualidade,

                    imagem_histograma=imagem_histograma,

                    imagem_economia=imagem_economia,

                    imagem_fabricacao=imagem_fabricacao,

                    autor=self.autor.text().strip(),

                    instituicao=(
                        self.instituicao.text().strip()
                    )
                )

            self.status.setText(

                "Relatório PDF exportado."
            )

            QMessageBox.information(

                self,

                "Exportação concluída",

                f"Relatório salvo em:\n{arquivo}"
            )

        except Exception as erro:

            self.status.setText(

                "Erro ao gerar relatório."
            )

            QMessageBox.critical(

                self,

                "Erro na exportação PDF",

                str(erro)
            )

        finally:

            self.exportando = False

            self.botao_pdf.setEnabled(

                self.gerenciador.disponivel()
            )

    # ======================================
    # EXPORTACAO JSON
    # ======================================

    def exportar_json(self):

        if not self.gerenciador.disponivel():
            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatório JSON",

            "relatorio_ortho3d.json",

            "JSON (*.json)"
        )

        if not arquivo:
            return

        if not arquivo.lower().endswith(".json"):

            arquivo += ".json"

        try:

            relatorio = (

                self.obter_relatorio_integrado()
            )

            relatorio["autor"] = (
                self.autor.text()
            )

            relatorio["instituicao"] = (
                self.instituicao.text()
            )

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

                    default=converter_json
                )

            QMessageBox.information(

                self,

                "Exportação",

                "Relatório JSON salvo."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro",

                str(erro)
            )

    # ======================================
    # EXPORTACAO TXT
    # ======================================

    def exportar_txt(self):

        if not self.gerenciador.disponivel():
            return

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatório TXT",

            "relatorio_ortho3d.txt",

            "Texto (*.txt)"
        )

        if not arquivo:
            return

        if not arquivo.lower().endswith(".txt"):

            arquivo += ".txt"

        try:

            identificacao = (

                f"Autor(es): {self.autor.text()}\n"

                f"Instituição: "
                f"{self.instituicao.text()}\n\n"
            )

            Path(arquivo).write_text(

                identificacao

                + self.texto.toPlainText(),

                encoding="utf-8"
            )

            QMessageBox.information(

                self,

                "Exportação",

                "Relatório TXT salvo."
            )

        except Exception as erro:

            QMessageBox.critical(

                self,

                "Erro",

                str(erro)
            )

    # ======================================
    # LIMPEZA
    # ======================================

    def limpar(self):

        self.texto.setPlainText(

            "Gere um modelo atualizado "
            "na aba Modelagem."
        )

        self.status.setText(

            "Aguardando modelagem."
        )

        self.botao_pdf.setEnabled(False)

        self.botao_json.setEnabled(False)

        self.botao_txt.setEnabled(False)
