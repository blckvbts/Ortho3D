import numpy as np

from shapely.geometry import (
    MultiPoint,
    box
)

from shapely.ops import (
    voronoi_diagram,
    unary_union
)


def criar_regioes_fixacao(
    largura,
    comprimento,
    quantidade=3,
    largura_regiao=12,
    altura_regiao=24
):

    if quantidade < 1:
        raise ValueError(
            "Quantidade de fixacoes invalida."
        )

    if largura_regiao * 2 >= largura:
        raise ValueError(
            "Regioes de fixacao muito largas."
        )

    if altura_regiao >= comprimento:
        raise ValueError(
            "Regioes de fixacao muito altas."
        )

    regioes = []

    if quantidade == 1:

        posicoes = [0.5]

    else:

        posicoes = np.linspace(
            0.2,
            0.8,
            quantidade
        )

    for proporcao in posicoes:

        centro = comprimento * proporcao

        y1 = centro - altura_regiao / 2

        y2 = centro + altura_regiao / 2

        # Regiao esquerda

        esquerda = box(
            0,
            y1,
            largura_regiao,
            y2
        )

        # Regiao direita

        direita = box(
            largura - largura_regiao,
            y1,
            largura,
            y2
        )

        regioes.extend([
            esquerda,
            direita
        ])

    return unary_union(regioes)


def gerar_voronoi_anatomico(

    largura,
    comprimento,

    estrutura_base=None,

    n_pontos=35,

    parede=3,
    margem=6,

    protecao_polegar=5,

    reservar_fixacoes=True,

    quantidade_fixacoes=3,

    largura_fixacao=12,
    altura_fixacao=24,

    area_minima_abertura=15,

    semente=42

):

    # ==================================
    # VALIDACAO
    # ==================================

    valores = [
        largura,
        comprimento,
        parede,
        margem,
        protecao_polegar,
        area_minima_abertura
    ]

    if not np.isfinite(valores).all():
        raise ValueError(
            "Parametros nao finitos."
        )

    if largura <= 0 or comprimento <= 0:
        raise ValueError(
            "Dimensoes invalidas."
        )

    if parede <= 0:
        raise ValueError(
            "Parede deve ser positiva."
        )

    if margem < 0 or protecao_polegar < 0:
        raise ValueError(
            "Margens invalidas."
        )

    if area_minima_abertura < 0:
        raise ValueError(
            "Area minima invalida."
        )

    if not isinstance(
        n_pontos,
        (int, np.integer)
    ) or n_pontos < 5:

        raise ValueError(
            "Informe pelo menos 5 pontos."
        )

    if margem * 2 >= min(
        largura,
        comprimento
    ):

        raise ValueError(
            "Margem muito grande."
        )

    # ==================================
    # DOMINIO PLANO
    # ==================================

    plano = box(
        0,
        0,
        largura,
        comprimento
    )

    if estrutura_base is None:

        estrutura_base = plano

    if (
        estrutura_base.is_empty
        or not estrutura_base.is_valid
        or estrutura_base.geom_type != "Polygon"
        or not plano.covers(estrutura_base)
    ):
        raise ValueError(
            "Estrutura base invalida."
        )

    # ==================================
    # AREA PERMITIDA PARA ABERTURAS
    # ==================================

    area_permitida = plano.buffer(
        -margem
    )

    # Identifica aberturas existentes,
    # incluindo a abertura do polegar

    aberturas_existentes = plano.difference(
        estrutura_base
    )

    if not aberturas_existentes.is_empty:

        protecao = aberturas_existentes.buffer(
            protecao_polegar
        )

        area_permitida = (
            area_permitida.difference(
                protecao
            )
        )

    # ==================================
    # REGIOES RESERVADAS PARA FIXACAO
    # ==================================

    if reservar_fixacoes:

        regioes_fixacao = criar_regioes_fixacao(

            largura,

            comprimento,

            quantidade=quantidade_fixacoes,

            largura_regiao=largura_fixacao,

            altura_regiao=altura_fixacao
        )

        area_permitida = (
            area_permitida.difference(
                regioes_fixacao
            )
        )

    area_permitida = (
        area_permitida.intersection(
            estrutura_base
        )
    )

    if area_permitida.is_empty:
        raise ValueError(
            "Nao existe area disponivel "
            "para gerar o Voronoi."
        )

    # ==================================
    # PONTOS GERADORES
    # ==================================

    rng = np.random.default_rng(
        semente
    )

    pontos = rng.uniform(

        low=[0, 0],

        high=[largura, comprimento],

        size=(n_pontos, 2)
    )

    # ==================================
    # DIAGRAMA DE VORONOI
    # ==================================

    diagrama = voronoi_diagram(

        MultiPoint(pontos),

        envelope=plano
    )

    aberturas = []

    for celula in diagrama.geoms:

        celula = celula.intersection(
            plano
        )

        if celula.is_empty:
            continue

        # Reduz a celula para formar
        # as paredes estruturais

        abertura = celula.buffer(
            -parede / 2
        )

        abertura = abertura.intersection(
            area_permitida
        )

        if abertura.is_empty:
            continue

        # Uma abertura pode ser dividida
        # em varias partes pelas protecoes

        if abertura.geom_type == "Polygon":

            partes = [abertura]

        elif abertura.geom_type == "MultiPolygon":

            partes = list(
                abertura.geoms
            )

        else:

            partes = [
                g for g in getattr(
                    abertura,
                    "geoms",
                    []
                )
                if g.geom_type == "Polygon"
            ]

        for parte in partes:

            if parte.area >= area_minima_abertura:

                aberturas.append(
                    parte
                )

    # ==================================
    # OPERACAO BOOLEANA
    # ==================================

    if not aberturas:
        raise ValueError(
            "Nenhuma abertura de Voronoi gerada."
        )

    vazios = unary_union(
        aberturas
    )

    estrutura = estrutura_base.difference(
        vazios
    )

    # ==================================
    # VALIDACAO BIDIMENSIONAL
    # ==================================

    if estrutura.is_empty:
        raise ValueError(
            "Estrutura vazia."
        )

    if not estrutura.is_valid:
        raise ValueError(
            "Estrutura invalida."
        )

    if estrutura.geom_type != "Polygon":
        raise ValueError(
            "Estrutura possui partes desconectadas."
        )

    # ==================================
    # ESTATISTICAS
    # ==================================

    area_total = plano.area

    area_base = estrutura_base.area

    area_material = estrutura.area

    area_voronoi = (
        area_base - area_material
    )

    area_vazada_total = (
        area_total - area_material
    )

    dados = {

        "n_pontos": n_pontos,

        "n_aberturas": len(aberturas),

        "parede": parede,

        "margem": margem,

        "area_total": float(
            area_total
        ),

        "area_base": float(
            area_base
        ),

        "area_material": float(
            area_material
        ),

        "area_voronoi": float(
            area_voronoi
        ),

        "percentual_voronoi": float(

            100 * area_voronoi / area_base
        ),

        "percentual_vazado_total": float(

            100 * area_vazada_total / area_total
        )
    }

    return estrutura, dados