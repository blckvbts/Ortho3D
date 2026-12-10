from dataclasses import dataclass


@dataclass(frozen=True)
class RevisaoProcessamento:

    modelo: int

    configuracao: int


class ControleRevisao:

    def __init__(
        self,
        gerenciador_modelo,
        gerenciador_configuracoes
    ):

        self.gerenciador_modelo = (
            gerenciador_modelo
        )

        self.gerenciador_configuracoes = (
            gerenciador_configuracoes
        )

    def capturar(self):

        return RevisaoProcessamento(
            modelo=(
                self.gerenciador_modelo.revisao
            ),

            configuracao=(
                self.gerenciador_configuracoes.revisao
            )
        )

    def resultado_atual(self, revisao):

        if not isinstance(
            revisao,
            RevisaoProcessamento
        ):

            return False

        return (
            revisao == self.capturar()
            and self.gerenciador_modelo.disponivel()
            and self.gerenciador_modelo.aprovado()
        )

    def verificar(self, revisao):

        if not self.resultado_atual(revisao):

            raise RuntimeError(
                "O resultado pertence a uma "
                "configuracao ou modelo desatualizado."
            )

        return True