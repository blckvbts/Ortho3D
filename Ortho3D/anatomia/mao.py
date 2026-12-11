import numpy as np

from .antebraco import perfil_radio


class GeometriaMao:

    def __init__(
        self,
        comprimento_antebraco=180,
        comprimento_palmar=50,
        largura_superior=80,
        profundidade_superior=60,
        largura_punho=50,
        profundidade_punho=35,
        largura_palma=75,
        profundidade_palma=28,
        lateralidade="direito",
        assimetria=0.20,
        deslocamento_palmar=5
    ):

        if lateralidade not in (
            "direito",
            "esquerdo"
        ):
            raise ValueError(
                "Lateralidade invalida."
            )

        if not 0 <= assimetria <= 0.5:
            raise ValueError(
                "Assimetria deve estar entre 0 e 0.5."
            )

        if (
            comprimento_antebraco <= 0
            or comprimento_palmar <= 0
        ):
            raise ValueError(
                "Comprimentos devem ser positivos."
            )

        if not np.isfinite(deslocamento_palmar):
            raise ValueError(
                "Deslocamento invalido."
            )

        self.comprimento_antebraco = (
            comprimento_antebraco
        )

        self.comprimento_palmar = (
            comprimento_palmar
        )

        self.lateralidade = lateralidade
        self.assimetria = assimetria

        self.deslocamento_palmar = (
            deslocamento_palmar
        )

        self.perfil = perfil_radio(
            comprimento_antebraco,
            comprimento_palmar,
            largura_superior,
            profundidade_superior,
            largura_punho,
            profundidade_punho,
            largura_palma,
            profundidade_palma
        )

        self.comprimento = (
            self.perfil.comprimento
        )

    def fator_palmar(self, z):

        # Transicao entre punho e palma

        t = (
            z - self.comprimento_antebraco
        ) / self.comprimento_palmar

        t = np.clip(t, 0, 1)

        # Smoothstep
        return 3 * t**2 - 2 * t**3

    def mapear(
        self,
        theta,
        z,
        folga=0,
        camada=0
    ):

        theta = np.asarray(theta)
        z = np.asarray(z)

        fator = self.fator_palmar(z)

        a = self.perfil.a(z)
        b = self.perfil.b(z)

        a = a + folga + camada
        b = b + folga + camada

        deslocamento = (
            self.deslocamento_palmar * fator
        )

        k = self.assimetria * fator

        X = (
            a * np.cos(theta)
            + deslocamento
        )

        Y = (
            b * np.sin(theta)
            * (1 + k * np.cos(theta))
        )

        Z = z

        # Espelhamento do membro

        if self.lateralidade == "esquerdo":
            X = -X

        return X, Y, Z

    def superficie(
        self,
        n_z=160,
        n_theta=180,
        folga=0,
        camada=0
    ):

        z = np.linspace(
            0,
            self.comprimento,
            n_z
        )

        theta = np.linspace(
            0,
            2 * np.pi,
            n_theta + 1
        )

        T, Z = np.meshgrid(theta, z)

        X, Y, Z = self.mapear(
            T,
            Z,
            folga,
            camada
        )

        return X, Y, Z, T