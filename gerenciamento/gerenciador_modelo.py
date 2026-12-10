
from copy import deepcopy

from PySide6.QtCore import QObject, Signal


class GerenciadorModelo(QObject):

    modelo_atualizado = Signal()

    modelo_invalidado = Signal()

    fabricacao_atualizada = Signal()

    def __init__(self):

        super().__init__()

        self.revisao = 0

        self.limpar()

    def limpar(self):

        self.revisao += 1

        self.tipo = None

        self.metade_1 = None
        self.metade_2 = None

        self.parametros = None
        self.dados = None
        self.validacao = None

        self.fabricacao = None

        self.atualizado = False

    def definir_modelo(
        self,
        tipo,
        metade_1,
        metade_2,
        parametros,
        dados,
        validacao
    ):

        self.revisao += 1

        self.tipo = tipo

        self.metade_1 = metade_1.copy()
        self.metade_2 = metade_2.copy()

        self.parametros = deepcopy(parametros)

        self.dados = deepcopy(dados)

        self.validacao = deepcopy(validacao)

        self.fabricacao = None

        self.atualizado = True

        self.modelo_atualizado.emit()

    def invalidar(self):

        self.revisao += 1

        self.atualizado = False

        self.fabricacao = None

        self.modelo_invalidado.emit()

    def disponivel(self):

        return bool(
            self.atualizado
            and self.metade_1 is not None
            and self.metade_2 is not None
            and self.dados is not None
            and self.validacao is not None
        )

    def aprovado(self):

        if not self.disponivel():
            return False

        return bool(

            self.dados.get("valida", False)

            and self.validacao.get(
                "aprovada", False
            )

            and self.validacao.get(
                "verificacao_completa", False
            )
        )

    def obter_malhas(self):

        if not self.disponivel():

            raise ValueError(
                "Nenhum modelo atualizado."
            )

        return (
            self.metade_1.copy(),
            self.metade_2.copy()
        )

    def obter_nome(self):

        nomes = {

            "tubular": "Ortese tubular",

            "radio": "Ortese antebraquiopalmar",

            "cotovelo": "Ortese braquiopalmar"
        }

        return nomes.get(
            self.tipo,
            "Nenhum modelo"
        )

    # ======================================
    # RESULTADOS DE FABRICACAO
    # ======================================

    def definir_fabricacao(
        self,
        resultados,
        revisao
    ):

        if not self.aprovado():

            raise ValueError(
                "Modelo indisponivel ou nao aprovado."
            )

        if revisao != self.revisao:

            raise ValueError(
                "O modelo foi alterado durante "
                "o processamento."
            )

        self.fabricacao = deepcopy(resultados)

        self.fabricacao_atualizada.emit()

    def invalidar_fabricacao(self):

        self.fabricacao = None

        self.fabricacao_atualizada.emit()

    # ======================================
    # RELATORIO COMPLETO
    # ======================================

    def obter_relatorio(self):

        if not self.disponivel():

            raise ValueError(
                "Modelo indisponivel."
            )

        return {

            "tipo": self.tipo,

            "nome": self.obter_nome(),

            "revisao": self.revisao,

            "parametros": deepcopy(
                self.parametros
            ),

            "dados": deepcopy(
                self.dados
            ),

            "validacao": deepcopy(
                self.validacao
            ),

            "fabricacao": deepcopy(
                self.fabricacao
            ),

            "aprovada": self.aprovado(),

            "finalidade": (
                "Prototipo academico experimental. "
                "Nao destinado ao uso clinico."
            )
        }
