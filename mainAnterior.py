import os
import sys

os.environ["QT_API"] = "pyside6"


def main():

    if "--experimentos" in sys.argv:

        from experimentos import (
            executar_experimentos
        )

        executar_experimentos()

        return

    from PySide6.QtWidgets import (
        QApplication
    )

    from interface_completa import (
        Ortho3DCompleto
    )

    app = QApplication(sys.argv)

    app.setApplicationName(
        "Ortho3D"
    )

    app.setStyle("Fusion")

    janela = Ortho3DCompleto()

    janela.showMaximized()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":

    main()