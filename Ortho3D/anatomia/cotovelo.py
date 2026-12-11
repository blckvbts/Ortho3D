import numpy as np

from .secoes import PerfilAnatomico
from .trajetoria import TrajetoriaCotovelo


class GeometriaCotovelo:

    def __init__(
        self,

        comprimento_braco=100,
        comprimento_antebraco=180,
        comprimento_palmar=50,

        largura_braco=90,
        profundidade_braco=80,

        largura_cotovelo=80,
        profundidade_cotovelo=70,

        largura_antebraco=75,
        profundidade_antebraco=60,

        largura_punho=50,
        profundidade_punho=35,

        largura_palma=75,
        profundidade_palma=28,

        raio_curvatura=60,
        angulo_flexao=90,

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
                "Assimetria invalida."
            )

        if not np.isfinite(deslocamento_palmar):
            raise ValueError(
                "Deslocamento invalido."
            )

        self.lateralidade = lateralidade

        self.assimetria = assimetria

        self.deslocamento_palmar = (
            deslocamento_palmar
        )

        self.comprimento_palmar = (
            comprimento_palmar
        )

        # Criacao da trajetoria

        self.trajetoria = TrajetoriaCotovelo(

            comprimento_braco=(
                comprimento_braco
            ),

            comprimento_antebraco=(
                comprimento_antebraco
            ),

            comprimento_palmar=(
                comprimento_palmar
            ),

            raio_curvatura=(
                raio_curvatura
            ),

            angulo_flexao=(
                angulo_flexao
            )
        )

        self.comprimento = (
            self.trajetoria.comprimento
        )

        inicio_curva = (
            self.trajetoria.inicio_curva
        )

        fim_curva = (
            self.trajetoria.fim_curva
        )

        inicio_palmar = (
            self.trajetoria.inicio_palmar
        )

        # Secoes anatomicas

        secoes = [

            # Parte superior do braco

            (
                0,
                largura_braco,
                profundidade_braco
            ),

            # Inicio do cotovelo

            (
                inicio_curva,
                largura_cotovelo,
                profundidade_cotovelo
            )
        ]

        # Secoes adicionais quando existe curva

        if self.trajetoria.comprimento_arco > 0:

            secoes.extend([

                # Centro do cotovelo

                (
                    (inicio_curva + fim_curva) / 2,
                    largura_cotovelo,
                    profundidade_cotovelo
                ),

                # Final do cotovelo

                (
                    fim_curva,
                    largura_antebraco,
                    profundidade_antebraco
                )
            ])

        # Antebraco, punho e palma

        secoes.extend([

            (
                fim_curva
                + 0.5 * comprimento_antebraco,

                (largura_antebraco
                 + largura_punho) / 2,

                (profundidade_antebraco
                 + profundidade_punho) / 2
            ),

            # Punho

            (
                inicio_palmar,
                largura_punho,
                profundidade_punho
            ),

            # Transicao palmar

            (
                inicio_palmar
                + 0.5 * comprimento_palmar,

                0.9 * largura_palma,

                profundidade_palma
            ),

            # Extremidade palmar

            (
                self.comprimento,
                largura_palma,
                profundidade_palma
            )
        ])

        self.perfil = PerfilAnatomico(
            secoes
        )

    def fator_palmar(self, s):

        t = (

            s - self.trajetoria.inicio_palmar

        ) / self.comprimento_palmar

        t = np.clip(t, 0, 1)

        return 3 * t**2 - 2 * t**3

    def verificar_curvatura(
        self,
        folga=0,
        camada=0
    ):

        if self.trajetoria.angulo == 0:
            return

        s = np.linspace(

            self.trajetoria.inicio_curva,

            self.trajetoria.fim_curva,

            200
        )

        raio_maximo = np.max(

            self.perfil.a(s)

            + folga

            + camada
        )

        if raio_maximo >= self.trajetoria.raio:

            raise ValueError(

                "Raio de curvatura insuficiente. "
                "Aumente o raio ou reduza "
                "as dimensoes da secao."
            )

    def mapear(
        self,
        theta,
        s,
        folga=0,
        camada=0
    ):

        theta, s, camada = np.broadcast_arrays(

            np.asarray(theta, dtype=float),

            np.asarray(s, dtype=float),

            np.asarray(camada, dtype=float)
        )

        if not np.isfinite(folga) or folga < 0:
            raise ValueError("Folga invalida.")

        if (
            not np.isfinite(camada).all()
            or np.any(camada < 0)
        ):
            raise ValueError("Camada invalida.")

        self.verificar_curvatura(
            folga,
            np.max(camada)
        )

        # Base de coordenadas local

        C, T, N, B = (
            self.trajetoria.calcular(s)
        )

        # Dimensoes da secao

        a = (
            self.perfil.a(s)
            + folga
            + camada
        )

        b = (
            self.perfil.b(s)
            + folga
            + camada
        )

        # Assimetria da palma

        fator = self.fator_palmar(s)

        k = self.assimetria * fator

        deslocamento = (
            self.deslocamento_palmar * fator
        )

        # Coordenadas locais

        u = (
            a * np.cos(theta)
            + deslocamento
        )

        v = (
            b * np.sin(theta)
            * (1 + k * np.cos(theta))
        )

        # Espelhamento da secao local

        if self.lateralidade == "esquerdo":
            u = -u

        # Superficie de varredura

        P = (

            C

            + u[..., None] * N

            + v[..., None] * B
        )

        return (
            P[..., 0],
            P[..., 1],
            P[..., 2]
        )

    def superficie(
        self,
        n_s=200,
        n_theta=120,
        folga=0,
        camada=0
    ):

        s = np.linspace(

            0,

            self.comprimento,

            n_s
        )

        theta = np.linspace(

            0,

            2 * np.pi,

            n_theta + 1
        )

        Theta, S = np.meshgrid(
            theta,
            s
        )

        X, Y, Z = self.mapear(

            Theta,

            S,

            folga,

            camada
        )

        return X, Y, Z, Theta, S