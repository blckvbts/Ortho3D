
import weakref

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication
from pyvistaqt import QtInteractor


class GerenciadorOpenGL:

    _visualizadores = weakref.WeakSet()
    _encerrando = False

    @classmethod
    def registrar(cls, visualizador):
        cls._visualizadores.add(visualizador)

    @classmethod
    def remover(cls, visualizador):
        cls._visualizadores.discard(visualizador)

    @classmethod
    def quantidade(cls):
        return len(cls._visualizadores)

    @classmethod
    def verificar_thread(cls):

        app = QApplication.instance()

        if app is None:
            raise RuntimeError(
                "QApplication nao inicializada."
            )

        if QThread.currentThread() != app.thread():
            raise RuntimeError(
                "Operacao fora da thread principal."
            )

    @classmethod
    def encerrar_todos(cls):

        cls.verificar_thread()

        if cls._encerrando:
            return

        cls._encerrando = True

        visualizadores = list(cls._visualizadores)

        for visualizador in visualizadores:

            timer = getattr(
                visualizador,
                "render_timer",
                None
            )

            if timer is not None:
                timer.stop()

        for visualizador in visualizadores:

            try:
                visualizador.close()

            except Exception as erro:
                print(
                    "Erro ao fechar visualizador:",
                    erro
                )

        cls._visualizadores.clear()


class VisualizadorSeguro(QtInteractor):

    def __init__(self, parent=None, **kwargs):

        GerenciadorOpenGL.verificar_thread()

        self._encerrado_seguro = False

        kwargs["auto_update"] = False

        super().__init__(
            parent=parent,
            **kwargs
        )

        GerenciadorOpenGL.registrar(self)

    def render(self, *args, **kwargs):

        if getattr(self, "_encerrado_seguro", False):
            return

        if GerenciadorOpenGL._encerrando:
            return

        GerenciadorOpenGL.verificar_thread()

        return super().render(*args, **kwargs)

    def close(self):

        if getattr(self, "_encerrado_seguro", False):
            return

        GerenciadorOpenGL.verificar_thread()

        self._encerrado_seguro = True

        timer = getattr(
            self,
            "render_timer",
            None
        )

        if timer is not None:
            timer.stop()

        try:
            super().close()

        finally:
            GerenciadorOpenGL.remover(self)
