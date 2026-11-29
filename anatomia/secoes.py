import numpy as np
from scipy.interpolate import PchipInterpolator


class PerfilAnatomico:

    def __init__(self, secoes):

        dados = np.asarray(secoes, dtype=float)

        # Validacao das secoes
        if (
            dados.ndim != 2
            or dados.shape[1] != 3
            or len(dados) < 2
        ):
            raise ValueError(
                "Informe pelo menos duas secoes "
                "(z, largura, profundidade)."
            )

        if (
            not np.isfinite(dados).all()
            or dados[0, 0] != 0
            or np.any(np.diff(dados[:, 0]) <= 0)
            or np.any(dados[:, 1:] <= 0)
        ):
            raise ValueError(
                "Secoes invalidas: z crescente a partir "
                "de zero e dimensoes positivas."
            )

        self.comprimento = dados[-1, 0]

        # Interpolacao do semieixo maior
        self.a = PchipInterpolator(
            dados[:, 0],
            dados[:, 1] / 2,
            extrapolate=False
        )

        # Interpolacao do semieixo menor
        self.b = PchipInterpolator(
            dados[:, 0],
            dados[:, 2] / 2,
            extrapolate=False
        )

    def superficie(
        self,
        n_z=100,
        n_theta=100,
        folga=0
    ):

        if (
            n_z < 2
            or n_theta < 3
            or not np.isfinite(folga)
            or folga < 0
        ):
            raise ValueError(
                "Resolucao ou folga invalida."
            )

        # Discretizacao longitudinal
        z = np.linspace(
            0,
            self.comprimento,
            n_z
        )

        # Discretizacao angular
        theta = np.linspace(
            0,
            2 * np.pi,
            n_theta + 1
        )

        T, Z = np.meshgrid(theta, z)

        # Equacoes parametricas
        X = (self.a(Z) + folga) * np.cos(T)
        Y = (self.b(Z) + folga) * np.sin(T)

        return X, Y, Z