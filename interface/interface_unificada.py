
from PySide6.QtCore import Signal

from PySide6.QtGui import QAction

from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QMessageBox
)

from gerenciamento.gerenciador_modelo import (
    GerenciadorModelo
)

from interface.interface_anatomica import (
    InterfaceAnatomica
)

from interface.interface_analise_unificada import (
    InterfaceAnaliseUnificada
)

from interface.interface_relatorios_unificada import (
    InterfaceRelatoriosUnificada
)

from interface.interface_experimentos_anatomicos import (
    InterfaceExperimentosAnatomicos
)

from interface.interface_fabricacao_unificada import (
    InterfaceFabricacaoUnificada
)


# ==========================================
# MODELAGEM INTEGRADA
# ==========================================

class ModelagemUnificada(InterfaceAnatomica):

    modelo_invalidado = Signal()

    def marcar_alteracao(self, *args):

        super().marcar_alteracao()

        self.modelo_invalidado.emit()

    def gerar_modelo(self):

        if self.ocupado():

            return

        self.modelo_invalidado.emit()

        super().gerar_modelo()


# ==========================================
# JANELA PRINCIPAL
# ==========================================

class Ortho3DUnificado(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(

            "Ortho3D - Anatomical Designer"
        )

        self.resize(1500, 950)

        self.gerenciador = (
            GerenciadorModelo()
        )

        self.criar_interface()

        self.criar_menus()

        self.conectar_sinais()

        self.statusBar().showMessage(

            "Ortho3D - Aguardando modelagem"
        )

    # ======================================
    # ABAS
    # ======================================

    def criar_interface(self):

        self.abas = QTabWidget()

        self.setCentralWidget(
            self.abas
        )

        # MODELAGEM

        self.modelagem = (
            ModelagemUnificada()
        )

        self.abas.addTab(

            self.modelagem,

            "Modelagem"
        )

        # ANALISE

        self.analise = (
            InterfaceAnaliseUnificada(
                self.gerenciador
            )
        )

        self.abas.addTab(

            self.analise,

            "Analise geometrica"
        )

        # EXPERIMENTOS

        self.experimentos = (
            InterfaceExperimentosAnatomicos()
        )

        self.abas.addTab(

            self.experimentos,

            "Experimentos"
        )

        # FABRICACAO

        self.fabricacao = (
            InterfaceFabricacaoUnificada(
                self.gerenciador
            )
        )

        self.abas.addTab(

            self.fabricacao,

            "Fabricacao 3D"
        )

        # RELATORIOS

        self.relatorios = (
            InterfaceRelatoriosUnificada(
                self.gerenciador
            )
        )

        self.relatorios.definir_interface_fabricacao(
            self.fabricacao
        )

        self.abas.addTab(

            self.relatorios,

            "Relatorios"
        )

    # ======================================
    # MENUS
    # ======================================

    def criar_menus(self):

        menu_arquivo = (
            self.menuBar().addMenu(
                "Arquivo"
            )
        )

        acao_exportar = QAction(

            "Exportar STL original",

            self
        )

        acao_exportar.triggered.connect(
            self.fabricacao.exportar_original
        )

        menu_arquivo.addAction(
            acao_exportar
        )

        acao_impressao = QAction(

            "Exportar STL para impressao",

            self
        )

        acao_impressao.triggered.connect(
            self.fabricacao.exportar
        )

        menu_arquivo.addAction(
            acao_impressao
        )

        menu_arquivo.addSeparator()

        acao_pdf = QAction(
              "Exportar relatorio PDF",
                self
            )
        
        acao_pdf.setShortcut(
              "Ctrl+Shift+P"
            )
        
        acao_pdf.triggered.connect(
              self.relatorios.exportar_pdf
            )
        
        menu_arquivo.addAction(
            acao_pdf
        )

        acao_sair = QAction(
            "Sair",
            self
        )

        acao_sair.triggered.connect(
            self.close
        )

        menu_arquivo.addAction(
            acao_sair
        )

        menu_ajuda = (
            self.menuBar().addMenu(
                "Ajuda"
            )
        )

        acao_sobre = QAction(

            "Sobre o Ortho3D",

            self
        )

        acao_sobre.triggered.connect(
            self.mostrar_sobre
        )

        menu_ajuda.addAction(
            acao_sobre
        )

    # ======================================
    # CONEXOES
    # ======================================

    def conectar_sinais(self):

        self.modelagem.modelo_atualizado.connect(
            self.sincronizar_modelo
        )

        self.modelagem.modelo_invalidado.connect(
            self.gerenciador.invalidar
        )

        self.gerenciador.modelo_atualizado.connect(
            self.atualizar_status
        )

        self.gerenciador.modelo_invalidado.connect(
            self.invalidar_status
        )

        self.gerenciador.fabricacao_atualizada.connect(
            self.relatorios.atualizar
        )

    # ======================================
    # SINCRONIZACAO DO MODELO
    # ======================================

    def sincronizar_modelo(self):

        modelo = self.modelagem

        if (

            modelo.metade_1 is None

            or modelo.metade_2 is None

            or modelo.parametros is None

            or modelo.validacao is None
        ):

            self.gerenciador.invalidar()

            return

        if (

            modelo.tipo.currentData()
            != modelo.tipo_gerado

            or modelo.obter_parametros()
            != modelo.parametros
        ):

            self.gerenciador.invalidar()

            return

        self.gerenciador.definir_modelo(

            tipo=modelo.tipo_gerado,

            metade_1=modelo.metade_1,

            metade_2=modelo.metade_2,

            parametros=modelo.parametros,

            dados=modelo.dados,

            validacao=modelo.validacao
        )

    # ======================================
    # STATUS
    # ======================================

    def atualizar_status(self):

        nome = (
            self.gerenciador.obter_nome()
        )

        if self.gerenciador.aprovado():

            estado = "Validacao aprovada"

        else:

            estado = (
                "Validacao nao aprovada "
                "ou incompleta"
            )

        self.statusBar().showMessage(

            f"Modelo ativo: {nome} | {estado}"
        )

    def invalidar_status(self):

        self.statusBar().showMessage(

            "Parametros alterados. "
            "Gere novamente o modelo."
        )

    # ======================================
    # SOBRE
    # ======================================

    def mostrar_sobre(self):

        QMessageBox.about(

            self,

            "Sobre o Ortho3D",

            """
            <h2>Ortho3D</h2>

            <p>
            Sistema de modelagem parametrica
            de orteses ortopedicas.
            </p>

            <p>
            Computacao Grafica,
            diagramas de Voronoi,
            geometria computacional
            e fabricacao aditiva.
            </p>

            <p>
            Engenharia da Computacao - IFMA
            </p>

            <p>
            Prototipo academico experimental.
            Nao destinado ao uso clinico.
            </p>
            """
        )

    # ======================================
    # PROCESSAMENTOS ATIVOS
    # ======================================

    def ocupado(self):
        for nome in ("modelagem", "experimentos", "fabricacao",
                     "relatorios", "segmentacao"):
            interface = getattr(self, nome, None)
            metodo = getattr(interface, "ocupado", None)
            if callable(metodo) and metodo():
                return True
            worker = getattr(interface, "worker", None)
            if worker is not None and callable(getattr(worker, "isRunning", None)):
                if worker.isRunning():
                    return True
        return False


    # ======================================
    # ENCERRAMENTO
    # ======================================

    def closeEvent(self, evento):

        if self.ocupado():

            QMessageBox.warning(

                self,

                "Processamento ativo",

                "Aguarde a finalizacao "
                "do processamento."
            )

            evento.ignore()

            return

        self.modelagem.plotter.close()

        self.analise.plotter.close()

        self.fabricacao.plotter.close()

        evento.accept()
