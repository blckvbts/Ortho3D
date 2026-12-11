import numpy as np


class TrajetoriaCotovelo:

    def __init__(
        self,
        comprimento_braco=100,
        comprimento_antebraco=180,
        comprimento_palmar=50,
        raio_curvatura=60,
        angulo_flexao=90
    ):

        valores = [
            comprimento_braco,
            comprimento_antebraco,
            comprimento_palmar,
            raio_curvatura,
            angulo_flexao
        ]

        if not np.isfinite(valores).all():
            raise ValueError(
                "Parametros nao finitos."
            )

        if any(v <= 0 for v in valores[:4]):
            raise ValueError(
                "Comprimentos e raio devem ser positivos."
            )

        if not 0 <= angulo_flexao <= 120:
            raise ValueError(
                "Angulo geometrico invalido."
            )

        self.comprimento_braco = comprimento_braco

        self.comprimento_antebraco = (
            comprimento_antebraco
        )

        self.comprimento_palmar = (
            comprimento_palmar
        )

        self.raio = raio_curvatura

        self.angulo = np.deg2rad(
            angulo_flexao
        )

        # Comprimento do arco circular

        self.comprimento_arco = (
            self.raio * self.angulo
        )

        # Posicoes das transicoes

        self.inicio_curva = (
            comprimento_braco
        )

        self.fim_curva = (
            self.inicio_curva
            + self.comprimento_arco
        )

        self.inicio_palmar = (
            self.fim_curva
            + comprimento_antebraco
        )

        self.comprimento = (
            self.inicio_palmar
            + comprimento_palmar
        )

    def calcular(self, s):

        s = np.asarray(
            s,
            dtype=float
        )

        if not np.isfinite(s).all():
            raise ValueError(
                "Coordenada longitudinal invalida."
            )

        if np.any(
            (s < 0)
            | (s > self.comprimento)
        ):
            raise ValueError(
                "Posicao fora da trajetoria."
            )

        # Distancia percorrida dentro do arco

        distancia_arco = np.clip(
            s - self.inicio_curva,
            0,
            self.comprimento_arco
        )

        phi = (
            distancia_arco / self.raio
        )

        # Segmento reto inicial

        distancia_braco = np.minimum(
            s,
            self.inicio_curva
        )

        # Segmento reto depois da curva

        distancia_final = np.maximum(
            s - self.fim_curva,
            0
        )

        # Coordenadas da trajetoria

        X = (
            self.raio * (1 - np.cos(phi))
            + distancia_final * np.sin(phi)
        )

        Y = np.zeros_like(s)

        Z = (
            distancia_braco
            + self.raio * np.sin(phi)
            + distancia_final * np.cos(phi)
        )

        C = np.stack(
            [X, Y, Z],
            axis=-1
        )

        # Vetor tangente

        T = np.stack([

            np.sin(phi),

            np.zeros_like(phi),

            np.cos(phi)

        ], axis=-1)

        # Vetor normal local

        N = np.stack([

            np.cos(phi),

            np.zeros_like(phi),

            -np.sin(phi)

        ], axis=-1)

        # Vetor binormal

        B = np.cross(T, N)

        return C, T, N, B

    def amostrar(self, quantidade=200):

        s = np.linspace(
            0,
            self.comprimento,
            quantidade
        )

        C, T, N, B = self.calcular(s)

        return s, C, T, N, B