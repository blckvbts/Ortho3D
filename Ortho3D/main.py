
import os
import sys


os.environ["QT_API"] = "pyside6"


def main():

    if "--experimentos" in sys.argv:

        from cientifico.experimentos import (
            executar_experimentos
        )

        executar_experimentos()

        return

    from PySide6.QtWidgets import QApplication

    from interface.interface_projeto_unificado import (
        Ortho3DProjetoUnificado
    )

    app = QApplication(sys.argv)

    app.setApplicationName("Ortho3D")

    from interface.tema_visual import aplicar_tema

    aplicar_tema(app)

    janela = Ortho3DProjetoUnificado()

    janela.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()

