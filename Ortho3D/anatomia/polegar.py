import numpy as np


class AberturaPolegar:

    def __init__(
        self,
        centro_z=205,
        centro_angular=45,
        altura=30,
        abertura_angular=60
    ):

        if altura <= 0:
            raise ValueError(
                "Altura deve ser positiva."
            )

        if not 0 < abertura_angular < 360:
            raise ValueError(
                "Abertura angular invalida."
            )

        self.centro_z = centro_z

        self.centro_angular = np.deg2rad(
            centro_angular
        )

        self.raio_z = altura / 2

        self.raio_angular = np.deg2rad(
            abertura_angular / 2
        )

    def distancia_angular(self, theta):

        diferenca = (
            theta - self.centro_angular
        )

        # Normalizacao entre -pi e pi

        return (
            diferenca + np.pi
        ) % (2 * np.pi) - np.pi

    def mascara(self, theta, z):

        delta_theta = self.distancia_angular(
            theta
        )

        termo_angular = (
            delta_theta / self.raio_angular
        ) ** 2

        termo_z = (
            (z - self.centro_z)
            / self.raio_z
        ) ** 2

        return (
            termo_angular + termo_z
        ) <= 1

    def aplicar(self, X, Y, Z, T):

        mascara = self.mascara(T, Z)

        X_novo = X.copy()
        Y_novo = Y.copy()
        Z_novo = Z.copy()

        # Remocao dos pontos para visualizacao

        X_novo[mascara] = np.nan
        Y_novo[mascara] = np.nan
        Z_novo[mascara] = np.nan

        return (
            X_novo,
            Y_novo,
            Z_novo
        )