from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox
)

from PySide6.QtGui import QAction

from interface_projeto import Ortho3DProjeto

from validation import analisar_malha


class Ortho3DProfissional(Ortho3DProjeto):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Ortho3D - Professional Designer"
        )

        self.criar_menu_documentacao()

    # ==========================================
    # MENU DE DOCUMENTACAO
    # ==========================================

    def criar_menu_documentacao(self):

        menu = self.menuBar().addMenu(
            "Documentação"
        )

        self.acao_pdf = QAction(
            "Exportar relatório técnico em PDF",
            self
        )

        self.acao_pdf.setShortcut(
            "Ctrl+Shift+P"
        )

        self.acao_pdf.triggered.connect(
            self.exportar_pdf
        )

        menu.addAction(
            self.acao_pdf
        )

        menu.addSeparator()

        acao_sobre = QAction(
            "Sobre o Ortho3D",
            self
        )

        acao_sobre.triggered.connect(
            self.mostrar_sobre
        )

        menu.addAction(
            acao_sobre
        )

    # ==========================================
    # EXPORTACAO DO RELATORIO PDF
    # ==========================================

    def exportar_pdf(self):

        if self.ocupado():

            QMessageBox.warning(

                self,

                "Processamento em andamento",

                "Aguarde o processamento terminar."
            )

            return

        if not self.modelo_disponivel():

            QMessageBox.warning(

                self,

                "Modelo indisponível",

                "Gere um modelo atualizado "
                "na aba de modelagem original."
            )

            return

        modelo = self.modelagem

        arquivo, _ = QFileDialog.getSaveFileName(

            self,

            "Salvar relatório técnico",

            "Ortho3D_Relatorio_Tecnico.pdf",

            "Arquivos PDF (*.pdf)"
        )

        if not arquivo:

            return

        if not arquivo.lower().endswith(".pdf"):

            arquivo += ".pdf"

        try:

            # Importacao realizada somente
            # quando o PDF for solicitado

            from pdf_tecnico import gerar_pdf

            self.statusBar().showMessage(
                "Gerando relatório técnico..."
            )

            # Analise geometrica das metades

            validacao_1 = analisar_malha(
                modelo.metade_1
            )

            validacao_2 = analisar_malha(
                modelo.metade_2
            )

            # Dados opcionais de fabricacao

            fabricacao = None

            verificar_fabricacao = getattr(
                self,
                "fabricacao_atual",
                None
            )

            if callable(verificar_fabricacao):

                if verificar_fabricacao():

                    fabricacao = getattr(
                        self,
                        "resultado_fabricacao",
                        None
                    )

            # Pasta temporaria para a imagem

            with TemporaryDirectory() as pasta:

                imagem = (
                    Path(pasta)
                    / "modelo_ortho3d.png"
                )

                # Captura da visualizacao 3D

                modelo.plotter.render()

                modelo.plotter.screenshot(
                    str(imagem)
                )

                # Geracao do relatorio

                gerar_pdf(

                    arquivo,

                    modelo.parametros,

                    modelo.dados,

                    validacao_1,

                    validacao_2,

                    str(imagem),

                    fabricacao
                )

            self.statusBar().showMessage(

                "Relatório técnico exportado.",

                5000
            )

            QMessageBox.information(

                self,

                "Exportação concluída",

                "Relatório técnico salvo em:\n\n"
                + arquivo
            )

        except Exception as erro:

            self.statusBar().showMessage(

                "Erro ao gerar relatório.",

                5000
            )

            QMessageBox.critical(

                self,

                "Erro na exportação do PDF",

                str(erro)
            )

    # ==========================================
    # INFORMACOES SOBRE O SOFTWARE
    # ==========================================

    def mostrar_sobre(self):

        QMessageBox.about(

            self,

            "Sobre o Ortho3D",

            """
            <h2>Ortho3D</h2>

            <p>
                Sistema de modelagem paramétrica
                de órteses ortopédicas.
            </p>

            <p><b>Funcionalidades:</b></p>

            <ul>
                <li>Modelagem paramétrica</li>
                <li>Diagramas de Voronoi</li>
                <li>Visualização tridimensional</li>
                <li>Validação geométrica</li>
                <li>Análise da qualidade da malha</li>
                <li>Experimentos computacionais</li>
                <li>Preparação para fabricação aditiva</li>
                <li>Exportação STL</li>
                <li>Relatórios técnicos</li>
            </ul>

            <p><b>Tecnologias utilizadas:</b></p>

            <p>
                Python, NumPy, SciPy, Shapely,
                Trimesh, PyVista, PySide6,
                Open3D e ReportLab.
            </p>

            <p><b>Projeto acadêmico</b></p>

            <p>
                Engenharia da Computação<br>
                Instituto Federal do Maranhão - IFMA
            </p>

            <p>
                Protótipo experimental.
                Não destinado ao uso clínico.
            </p>
            """
        )