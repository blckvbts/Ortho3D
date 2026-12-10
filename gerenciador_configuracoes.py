from PySide6.QtCore import QObject, Signal

from fabricacao.configuracoes_fabricacao import (
    ConfiguracoesFabricacao
)


class GerenciadorConfiguracoes(QObject):

    configuracao_alterada = Signal(object)

    geometria_impressao_alterada = Signal()

    otimizacao_alterada = Signal()

    material_alterado = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self._configuracao = (
            ConfiguracoesFabricacao()
        )

        self._revisao = 0

    @property
    def configuracao(self):

        return self._configuracao

    @property
    def revisao(self):

        return self._revisao

    def obter(self):

        return self._configuracao

    def atualizar(self, **alteracoes):

        anterior = self._configuracao

        nova = anterior.atualizar(
            **alteracoes
        )

        if nova == anterior:

            return False

        mudou_mesa = (
            anterior.mesa != nova.mesa
            or anterior.margem != nova.margem
        )

        mudou_otimizacao = any([
            anterior.metodo != nova.metodo,

            anterior.angulo_limite
            != nova.angulo_limite,

            anterior.peso_suporte
            != nova.peso_suporte,

            anterior.passo_global
            != nova.passo_global
        ])

        mudou_material = any([
            anterior.densidade
            != nova.densidade,

            anterior.diametro_filamento
            != nova.diametro_filamento,

            anterior.preco_kg
            != nova.preco_kg
        ])

        self._configuracao = nova

        self._revisao += 1

        if mudou_mesa:

            self.geometria_impressao_alterada.emit()

        if mudou_otimizacao:

            self.otimizacao_alterada.emit()

        if mudou_material:

            self.material_alterado.emit()

        self.configuracao_alterada.emit(
            nova
        )

        return True

    def restaurar(self):

        padrao = ConfiguracoesFabricacao()

        return self.atualizar(
            **padrao.para_dict()
        )

    def carregar(self, dados):

        configuracao = (
            ConfiguracoesFabricacao.de_dict(
                dados
            )
        )

        return self.atualizar(
            **configuracao.para_dict()
        )

    def exportar(self):

        return (
            self._configuracao.para_dict()
        )

    def revisao_atual(self, revisao):

        return revisao == self._revisao