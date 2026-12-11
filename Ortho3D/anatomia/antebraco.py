from .secoes import PerfilAnatomico


def perfil_radio(
    comprimento_antebraco=180,
    comprimento_palmar=50,
    largura_superior=80,
    profundidade_superior=60,
    largura_punho=50,
    profundidade_punho=35,
    largura_palma=75,
    profundidade_palma=28
):

    L = comprimento_antebraco
    P = comprimento_palmar

    secoes = [

        # S1 - Parte superior do antebraco
        (
            0,
            largura_superior,
            profundidade_superior
        ),

        # S2 - Regiao intermediaria
        (
            0.55 * L,
            (largura_superior + largura_punho) / 2,
            (profundidade_superior + profundidade_punho) / 2
        ),

        # S3 - Punho
        (
            L,
            largura_punho,
            profundidade_punho
        ),

        # S4 - Transicao para a palma
        (
            L + 0.5 * P,
            0.9 * largura_palma,
            profundidade_palma
        ),

        # S5 - Extremidade palmar
        (
            L + P,
            largura_palma,
            profundidade_palma
        )
    ]

    return PerfilAnatomico(secoes)