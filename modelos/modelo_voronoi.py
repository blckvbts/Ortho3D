import numpy as np

from anatomia.mao import GeometriaMao

from anatomia.cotovelo import GeometriaCotovelo

from .modelo_radio import (
    calcular_perimetro,
    criar_estrutura_plana,
    extrudar,
    mapear_malha,
    validar_modelo
)

from .voronoi_anatomico import (
    gerar_voronoi_anatomico
)

from .fechamento import adicionar_fechamento


def criar_geometria(
    tipo,
    parametros
):

    if tipo == "radio":

        geometria = GeometriaMao(
            **parametros
        )

        inicio_palmar = (
            geometria.comprimento_antebraco
        )

    elif tipo == "cotovelo":

        geometria = GeometriaCotovelo(
            **parametros
        )

        inicio_palmar = (
            geometria.trajetoria.inicio_palmar
        )

    else:

        raise ValueError(
            "Tipo de ortese invalido."
        )

    return geometria, inicio_palmar


def gerar_modelo_voronoi(

    tipo="radio",

    parametros_anatomicos=None,

    # Estrutura

    folga=2,
    espessura=3,
    separacao=4,

    # Voronoi

    n_pontos=35,
    parede=3,
    margem=6,
    semente=42,

    # Polegar

    altura_polegar=30,
    abertura_angular_polegar=60,
    centro_angular_polegar=45,
    posicao_polegar=0.5,
    protecao_polegar=5,

    # Fixacao

    # Fixacao

    # Fixacao

    reservar_fixacoes=True,
    quantidade_fixacoes=3,
    largura_fixacao=12,
    altura_fixacao=24,
    com_fechamento=True,
    largura_fenda=4,
    altura_fenda=16,
    raio_fenda=1,
    reforco_minimo=2,

    # Triangulacao e material

    area_maxima=4,
    densidade=1.24

):

    # ==================================
    # VALIDACAO
    # ==================================

    positivos = [

        espessura,
        parede,
        altura_polegar,
        abertura_angular_polegar,
        area_maxima,
        densidade
    ]

    if not np.isfinite(positivos).all():
        raise ValueError(
            "Parametros nao finitos."
        )

    if any(v <= 0 for v in positivos):
        raise ValueError(
            "Parametros devem ser positivos."
        )

    if not np.isfinite(folga) or folga < 0:
        raise ValueError(
            "Folga invalida."
        )

    if not 0 < separacao <= 20:
        raise ValueError(
            "Separacao invalida."
        )

    if not 0 < posicao_polegar < 1:
        raise ValueError(
            "Posicao do polegar invalida."
        )

    if not np.isfinite(centro_angular_polegar):
        raise ValueError(
            "Centro angular invalido."
        )

    if parametros_anatomicos is None:

        parametros_anatomicos = {}

    if com_fechamento and not reservar_fixacoes:
        
        raise ValueError(
            "Ative a reserva das regioes "
              "para utilizar o fechamento."
              )

    # ==================================
    # GEOMETRIA ANATOMICA
    # ==================================

    geometria, inicio_palmar = criar_geometria(

        tipo,

        parametros_anatomicos
    )

    comprimento = geometria.comprimento

    if tipo == "cotovelo":

        geometria.verificar_curvatura(

            folga,

            espessura
        )

    # ==================================
    # PERIMETRO MEDIO
    # ==================================

    s = np.linspace(

        0,

        comprimento,

        300
    )

    a = (

        geometria.perfil.a(s)

        + folga

        + espessura / 2
    )

    b = (

        geometria.perfil.b(s)

        + folga

        + espessura / 2
    )

    perimetro = np.mean(

        calcular_perimetro(a, b)
    )

    # ==================================
    # DIVISAO DAS METADES
    # ==================================

    abertura = np.deg2rad(
        separacao
    )

    amplitude = (

        np.pi

        - abertura / 2
    )

    largura = (

        perimetro

        * amplitude

        / (2 * np.pi)
    )

    inicio_1 = abertura / 4

    inicio_2 = (

        np.pi

        + abertura / 4
    )

    # ==================================
    # ABERTURA DO POLEGAR
    # ==================================

    centro_theta = np.deg2rad(
        centro_angular_polegar
    )

    raio_theta = np.deg2rad(

        abertura_angular_polegar / 2
    )

    if (

        centro_theta - raio_theta <= inicio_1

        or centro_theta + raio_theta
        >= inicio_1 + amplitude

    ):

        raise ValueError(
            "A abertura do polegar cruza "
            "a divisao entre as metades."
        )

    centro_u = (

        (centro_theta - inicio_1)

        / amplitude

    ) * largura

    centro_s = (

        inicio_palmar

        + posicao_polegar

        * geometria.comprimento_palmar
    )

    largura_polegar = (

        2 * raio_theta

        / amplitude

    ) * largura

    # ==================================
    # ESTRUTURAS SOLIDAS DE REFERENCIA
    # ==================================

    base_1 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=True,

        centro_u=centro_u,

        centro_z=centro_s,

        largura_polegar=largura_polegar,

        altura_polegar=altura_polegar
    )

    base_2 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=False
    )

    # ==================================
    # PARAMETROS COMPARTILHADOS
    # ==================================

    configuracao = {

        "largura": largura,

        "comprimento": comprimento,

        "n_pontos": n_pontos,

        "parede": parede,

        "margem": margem,

        "protecao_polegar": (
            protecao_polegar
        ),

        "reservar_fixacoes": (
            reservar_fixacoes
        ),

        "quantidade_fixacoes": (
            quantidade_fixacoes
        ),

        "largura_fixacao": (
            largura_fixacao
        ),

        "altura_fixacao": (
            altura_fixacao
        )
    }

    # ==================================
    # VORONOI DA PRIMEIRA METADE
    # ==================================

    estrutura_1, dados_2d_1 = (

        gerar_voronoi_anatomico(

            **configuracao,

            estrutura_base=base_1,

            semente=semente
        )
    )

    # ==================================
    # VORONOI DA SEGUNDA METADE
    # ==================================

    estrutura_2, dados_2d_2 = (

        gerar_voronoi_anatomico(

            **configuracao,

            estrutura_base=base_2,

            semente=semente + 1
        )
    )

    # ==================================
    # SISTEMA DE FECHAMENTO
    # ==================================

    fechamento_1 = None
    fechamento_2 = None
    
    if com_fechamento:
        configuracao_fechamento = {
            "largura": largura,
            "comprimento": comprimento,
            "quantidade": quantidade_fixacoes,
            "largura_regiao": largura_fixacao,
            "altura_regiao": altura_fixacao,
            "largura_fenda": largura_fenda,
            "altura_fenda": altura_fenda,
            "raio": raio_fenda,
            "reforco_minimo": reforco_minimo
        }
        
        # Fechamento das estruturas Voronoi

        estrutura_1, fechamento_1 = (
            adicionar_fechamento(
                estrutura_1,
                **configuracao_fechamento
            )
        )
        
        estrutura_2, fechamento_2 = (
            adicionar_fechamento(
                estrutura_2,
                **configuracao_fechamento
            )
        )

        # Adiciona as mesmas fendas
        # # aos modelos solidos de referencia
        
        base_1, _ = adicionar_fechamento(
            base_1,
            **configuracao_fechamento
        )
        
        base_2, _ = adicionar_fechamento(
            base_2,
            **configuracao_fechamento
        )

        # Atualiza as estatisticas 2D

        for estrutura, base, dados_2d in [
            (
                estrutura_1,
                base_1,
                dados_2d_1
            ),

            (
                estrutura_2,
                base_2,
                dados_2d_2
            )
        ]:

            dados_2d["area_base"] = float(
                base.area
            )
            
            dados_2d["area_material"] = float(
                estrutura.area
            )
            
            dados_2d["area_voronoi"] = float(
                base.area - estrutura.area
            )
            
            dados_2d["percentual_voronoi"] = (
                100
                * dados_2d["area_voronoi"]
                / base.area
            )
            
            dados_2d["percentual_vazado_total"] = (
                100
                * (
                    1 - estrutura.area
                    / dados_2d["area_total"]
                )
            )
        
    # ==================================
    # FUNCAO AUXILIAR DE CONSTRUCAO
    # ==================================

    def construir(estrutura, inicio):

        plana = extrudar(

            estrutura,

            espessura,

            area_maxima
        )

        return mapear_malha(

            plana,

            geometria,

            largura,

            folga,

            inicio,

            amplitude
        )

    # ==================================
    # MODELOS VAZADOS
    # ==================================

    metade_1 = construir(

        estrutura_1,

        inicio_1
    )

    metade_2 = construir(

        estrutura_2,

        inicio_2
    )

    # ==================================
    # MODELOS SOLIDOS DE REFERENCIA
    # ==================================

    solida_1 = construir(

        base_1,

        inicio_1
    )

    solida_2 = construir(

        base_2,

        inicio_2
    )

    # ==================================
    # VALIDACAO
    # ==================================

    validacao_1 = validar_modelo(
        metade_1
    )

    validacao_2 = validar_modelo(
        metade_2
    )

    validacao_solida_1 = validar_modelo(
        solida_1
    )

    validacao_solida_2 = validar_modelo(
        solida_2
    )

    valida = bool(

        validacao_1["valida"]

        and validacao_2["valida"]

        and validacao_solida_1["valida"]

        and validacao_solida_2["valida"]
    )

    # ==================================
    # VOLUME
    # ==================================

    volume_vazado = (

        metade_1.volume

        + metade_2.volume

    ) / 1000

    volume_solido = (

        solida_1.volume

        + solida_2.volume

    ) / 1000

    if volume_solido <= 0:
        raise ValueError(
            "Volume de referencia invalido."
        )

    economia = (

        1 - volume_vazado / volume_solido

    ) * 100

    # ==================================
    # MASSA
    # ==================================

    massa_vazada = (

        volume_vazado * densidade
    )

    massa_solida = (

        volume_solido * densidade
    )

    reducao_massa = (

        massa_solida - massa_vazada
    )

    # ==================================
    # AREAS BIDIMENSIONAIS
    # ==================================

    area_total = (

        dados_2d_1["area_total"]

        + dados_2d_2["area_total"]
    )

    area_material = (

        dados_2d_1["area_material"]

        + dados_2d_2["area_material"]
    )

    area_vazada = (

        1 - area_material / area_total

    ) * 100

    # ==================================
    # RESULTADOS
    # ==================================

    dados = {

        "tipo": tipo,

        "lateralidade": (
            geometria.lateralidade
        ),

        "comprimento": float(
            comprimento
        ),

        "largura_plano": float(
            largura
        ),

        "folga": folga,

        "espessura": espessura,

        "separacao": separacao,

        "n_pontos": n_pontos,

        "parede": parede,

        "margem": margem,

        "vertices": (

            len(metade_1.vertices)

            + len(metade_2.vertices)
        ),

        "faces": (

            len(metade_1.faces)

            + len(metade_2.faces)
        ),

        "volume": float(
            volume_vazado
        ),

        "volume_solido": float(
            volume_solido
        ),

        "economia": float(
            economia
        ),

        "massa_vazada": float(
            massa_vazada
        ),

        "massa_solida": float(
            massa_solida
        ),

        "reducao_massa": float(
            reducao_massa
        ),

        "densidade": densidade,

        "area_total_2d": float(
            area_total
        ),

        "area_material_2d": float(
            area_material
        ),

        "area_vazada": float(
            area_vazada
        ),

        "n_aberturas": (

            dados_2d_1["n_aberturas"]

            + dados_2d_2["n_aberturas"]
        ),

        "reservar_fixacoes": (
            reservar_fixacoes
        ),

        "quantidade_fixacoes": (

            quantidade_fixacoes

            if reservar_fixacoes

            else 0
        ),

        "validacao_metade_1": (
            validacao_1
        ),

        "validacao_metade_2": (
            validacao_2
        ),

        "validacao_solida_1": (
            validacao_solida_1
        ),

        "validacao_solida_2": (
            validacao_solida_2
        ),

        "dados_2d_1": dados_2d_1,

        "dados_2d_2": dados_2d_2,

        "valida": valida,

        "com_fechamento": com_fechamento,

        "largura_fenda": largura_fenda,

        "altura_fenda": altura_fenda,
        
        "fechamento_metade_1": fechamento_1,
        
        "fechamento_metade_2": fechamento_2,
        
        "quantidade_fendas": (
            
            fechamento_1["quantidade_fendas"]
            + fechamento_2["quantidade_fendas"]
            
            if com_fechamento
            else 0
        ),
    }

    return metade_1, metade_2, dados