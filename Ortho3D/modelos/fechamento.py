import numpy as np

from shapely.geometry import box
from shapely.ops import unary_union


def retangulo_arredondado(
    x1,
    y1,
    x2,
    y2,
    raio=1
):

    largura = x2 - x1
    altura = y2 - y1

    if largura <= 0 or altura <= 0:
        raise ValueError(
            "Dimensoes invalidas."
        )

    if raio <= 0 or raio >= min(
        largura,
        altura
    ) / 2:

        raise ValueError(
            "Raio de arredondamento invalido."
        )

    return box(
        x1 + raio,
        y1 + raio,
        x2 - raio,
        y2 - raio
    ).buffer(
        raio,
        resolution=12
    )


def calcular_posicoes(
    comprimento,
    quantidade=3
):

    if not isinstance(
        quantidade,
        (int, np.integer)
    ) or quantidade < 1:

        raise ValueError(
            "Quantidade de fixacoes invalida."
        )

    if quantidade == 1:

        proporcoes = [0.5]

    else:

        proporcoes = np.linspace(
            0.2,
            0.8,
            quantidade
        )

    return [
        float(comprimento * p)
        for p in proporcoes
    ]


def adicionar_fechamento(

    estrutura,

    largura,
    comprimento,

    quantidade=3,

    largura_regiao=12,
    altura_regiao=24,

    largura_fenda=4,
    altura_fenda=16,

    raio=1,

    reforco_minimo=2

):

    # ==================================
    # 1. VALIDACAO DOS PARAMETROS
    # ==================================

    valores = [
        largura,
        comprimento,
        largura_regiao,
        altura_regiao,
        largura_fenda,
        altura_fenda,
        raio,
        reforco_minimo
    ]

    if not np.isfinite(valores).all():
        raise ValueError(
            "Parametros nao finitos."
        )

    if any(v <= 0 for v in valores):
        raise ValueError(
            "Dimensoes devem ser positivas."
        )

    if estrutura.is_empty:
        raise ValueError(
            "Estrutura vazia."
        )

    if not estrutura.is_valid:
        raise ValueError(
            "Estrutura original invalida."
        )

    if estrutura.geom_type != "Polygon":
        raise ValueError(
            "Estrutura desconectada."
        )

    if 2 * largura_regiao >= largura:
        raise ValueError(
            "Regioes de fixacao muito largas."
        )

    if (
        largura_fenda + 2 * reforco_minimo
        > largura_regiao
    ):

        raise ValueError(
            "Reforco lateral insuficiente."
        )

    if (
        altura_fenda + 2 * reforco_minimo
        > altura_regiao
    ):

        raise ValueError(
            "Reforco longitudinal insuficiente."
        )

    # ==================================
    # 2. POSICOES LONGITUDINAIS
    # ==================================

    posicoes = calcular_posicoes(
        comprimento,
        quantidade
    )

    for s in posicoes:

        if (
            s - altura_regiao / 2 <= 0
            or s + altura_regiao / 2
            >= comprimento
        ):

            raise ValueError(
                "Fixacao muito proxima "
                "da extremidade."
            )

    for i in range(len(posicoes) - 1):

        distancia = (
            posicoes[i + 1]
            - posicoes[i]
        )

        if distancia < altura_regiao:

            raise ValueError(
                "Regioes de fixacao sobrepostas."
            )

    # ==================================
    # 3. CONSTRUCAO DAS FENDAS
    # ==================================

    fendas = []
    informacoes = []

    centros = [

        (
            "esquerda",
            largura_regiao / 2
        ),

        (
            "direita",
            largura - largura_regiao / 2
        )
    ]

    for indice, s in enumerate(posicoes):

        for lado, u in centros:

            x1 = u - largura_fenda / 2
            x2 = u + largura_fenda / 2

            y1 = s - altura_fenda / 2
            y2 = s + altura_fenda / 2

            fenda = retangulo_arredondado(
                x1,
                y1,
                x2,
                y2,
                raio
            )

            # Verifica se existe material
            # suficiente ao redor da fenda

            regiao_protegida = fenda.buffer(
                reforco_minimo
            )

            if not estrutura.buffer(
                1e-7
            ).covers(regiao_protegida):

                raise ValueError(

                    f"Fixacao {indice + 1}, "
                    f"lado {lado}: material "
                    "insuficiente ao redor "
                    "da fenda."
                )

            fendas.append(fenda)

            informacoes.append({

                "indice": indice + 1,

                "lado": lado,

                "centro_u": float(u),

                "centro_s": float(s),

                "largura": largura_fenda,

                "altura": altura_fenda,

                "area": float(fenda.area)
            })

    # ==================================
    # 4. VERIFICACAO DE SOBREPOSICAO
    # ==================================

    for i in range(len(fendas)):

        for j in range(i + 1, len(fendas)):

            if fendas[i].distance(
                fendas[j]
            ) < 2 * reforco_minimo:

                raise ValueError(
                    "Fendas muito proximas."
                )

    # ==================================
    # 5. OPERACAO BOOLEANA
    # ==================================

    area_original = estrutura.area

    conjunto_fendas = unary_union(
        fendas
    )

    estrutura_final = estrutura.difference(
        conjunto_fendas
    )

    # ==================================
    # 6. VALIDACAO FINAL
    # ==================================

    if estrutura_final.is_empty:

        raise ValueError(
            "Estrutura final vazia."
        )

    if not estrutura_final.is_valid:

        raise ValueError(
            "Estrutura final invalida."
        )

    if estrutura_final.geom_type != "Polygon":

        raise ValueError(
            "O fechamento desconectou "
            "a estrutura."
        )

    # ==================================
    # 7. ESTATISTICAS
    # ==================================

    dados = {

        "quantidade_fixacoes": quantidade,

        "quantidade_fendas": len(fendas),

        "largura_fenda": largura_fenda,

        "altura_fenda": altura_fenda,

        "raio": raio,

        "reforco_minimo_2d": reforco_minimo,

        "posicoes": posicoes,

        "area_removida": float(
            area_original
            - estrutura_final.area
        ),

        "fendas": informacoes
    }

    return estrutura_final, dados