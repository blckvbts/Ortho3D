from dataclasses import dataclass, asdict, replace

import math


@dataclass(frozen=True)
class ConfiguracoesFabricacao:

    mesa_x: float = 220.0
    mesa_y: float = 220.0
    mesa_z: float = 250.0

    margem: float = 2.0

    angulo_limite: float = 45.0

    metodo: str = "avancado"

    peso_suporte: float = 0.8

    passo_global: int = 30

    densidade: float = 1.24

    diametro_filamento: float = 1.75

    preco_kg: float = 100.0

    def __post_init__(self):

        self.validar()

    @property
    def mesa(self):

        return (
            self.mesa_x,
            self.mesa_y,
            self.mesa_z
        )

    @property
    def volume_util(self):

        return tuple(
            dimensao - 2 * self.margem
            for dimensao in self.mesa
        )

    @property
    def peso_altura(self):

        return 1 - self.peso_suporte

    def validar(self):

        valores = [
            *self.mesa,
            self.margem,
            self.angulo_limite,
            self.peso_suporte,
            self.densidade,
            self.diametro_filamento,
            self.preco_kg
        ]

        if not all(
            math.isfinite(v)
            for v in valores
        ):

            raise ValueError(
                "Existem valores nao finitos."
            )

        if self.margem < 0:

            raise ValueError(
                "A margem nao pode ser negativa."
            )

        if any(
            d <= 2 * self.margem
            for d in self.mesa
        ):

            raise ValueError(
                "Dimensoes insuficientes da mesa."
            )

        if not 0 < self.angulo_limite < 90:

            raise ValueError(
                "Angulo limite invalido."
            )

        if self.metodo not in (
            "original",
            "rapido",
            "avancado"
        ):

            raise ValueError(
                "Metodo de otimizacao invalido."
            )

        if not 0 <= self.peso_suporte <= 1:

            raise ValueError(
                "Peso de suporte invalido."
            )

        if self.passo_global not in (
            15, 30, 60
        ):

            raise ValueError(
                "Passo angular invalido."
            )

        if self.densidade <= 0:

            raise ValueError(
                "Densidade invalida."
            )

        if self.diametro_filamento <= 0:

            raise ValueError(
                "Diametro invalido."
            )

        if self.preco_kg < 0:

            raise ValueError(
                "Preco invalido."
            )

        return True

    def para_dict(self):

        return asdict(self)

    @classmethod
    def de_dict(cls, dados):

        return cls(**dados)

    def atualizar(self, **alteracoes):

        return replace(
            self,
            **alteracoes
        )

    def parametros_otimizacao(self):

        return {
            "metodo": self.metodo,
            "mesa": self.mesa,
            "margem": self.margem,
            "angulo_limite": self.angulo_limite,
            "peso_suporte": self.peso_suporte,
            "passo_global": self.passo_global,
            "densidade": self.densidade,
            "diametro_filamento":
                self.diametro_filamento,
            "preco_kg": self.preco_kg
        }

    def parametros_segmentacao(self):

        return {
            "mesa": self.mesa,
            "margem": self.margem,
            "angulo_limite": self.angulo_limite,
            "peso_suporte": self.peso_suporte
        }