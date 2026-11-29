
from PySide6.QtWidgets import QMessageBox

from interface_profissional import (
    Ortho3DProfissional
)

from interface_anatomica import (
    InterfaceAnatomica
)

from interface_experimentos_anatomicos import (
    InterfaceExperimentosAnatomicos
)


class Ortho3DCompleto(Ortho3DProfissional):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(

            "Ortho3D - Anatomical, Scientific "
            "& Manufacturing Designer"
        )

        self.resize(
            1500,
            950
        )

        # ==================================
        # MODELAGEM ANATOMICA
        # ==================================

        self.anatomica = InterfaceAnatomica()

        self.abas.addTab(

            self.anatomica,

            "Modelagem anatomica"
        )

        # ==================================
        # EXPERIMENTOS ANATOMICOS
        # ==================================

        self.experimentos_anatomicos = (

            InterfaceExperimentosAnatomicos()
        )

        self.abas.addTab(

            self.experimentos_anatomicos,

            "Experimentos anatomicos"
        )

        self.abas.setCurrentWidget(

            self.anatomica
        )

        self.statusBar().showMessage(

            "Ortho3D - Sistema experimental"
        )

    # ======================================
    # PROCESSAMENTOS ATIVOS
    # ======================================

    def ocupado(self):

        anterior = super().ocupado()

        anatomica = getattr(

            self,

            "anatomica",

            None
        )

        experimentos = getattr(

            self,

            "experimentos_anatomicos",

            None
        )

        return bool(

            anterior

            or (

                anatomica is not None

                and anatomica.ocupado()
            )

            or (

                experimentos is not None

                and experimentos.ocupado()
            )
        )

    # ======================================
    # FECHAMENTO DO SOFTWARE
    # ======================================

    def closeEvent(self, evento):

        if (

            self.anatomica.ocupado()

            or self.experimentos_anatomicos.ocupado()
        ):

            QMessageBox.warning(

                self,

                "Processamento em andamento",

                "Aguarde a finalizacao dos "
                "processamentos anatomicos."
            )

            evento.ignore()

            return

        super().closeEvent(evento)

        if evento.isAccepted():

            self.anatomica.plotter.close()
