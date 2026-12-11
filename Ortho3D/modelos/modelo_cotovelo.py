import numpy as np

from anatomia.cotovelo import GeometriaCotovelo

from .modelo_radio import (
    calcular_perimetro,
    criar_estrutura_plana,
    extrudar,
    mapear_malha,
    validar_modelo
)


def gerar_modelo_cotovelo(

    # Dimensoes longitudinais

    comprimento_braco=100,
    comprimento_antebraco=180,
    comprimento_palmar=50,

    # Braco

    largura_braco=90,
    profundidade_braco=80,

    # Cotovelo

    largura_cotovelo=80,
    profundidade_cotovelo=70,

    # Antebraco

    largura_antebraco=75,
    profundidade_antebraco=60,

    # Punho

    largura_punho=50,
    profundidade_punho=35,

    # Palma

    largura_palma=75,
    profundidade_palma=28,

    # Trajetoria

    raio_curvatura=60,
    angulo_flexao=90,

    # Anatomia

    lateralidade="direito",
    assimetria=0.20,
    deslocamento_palmar=5,

    # Estrutura

    folga=2,
    espessura=3,
    separacao=4,

    # Polegar

    altura_polegar=30,
    abertura_angular_polegar=60,
    centro_angular_polegar=45,
    posicao_polegar=0.5,

    # Fabricacao

    area_maxima=4,
    densidade=1.24
):

    # ==================================
    # 1. VALIDACAO DOS PARAMETROS
    # ==================================

    positivos = [

        comprimento_braco,
        comprimento_antebraco,
        comprimento_palmar,

        largura_braco,
        profundidade_braco,

        largura_cotovelo,
        profundidade_cotovelo,

        largura_antebraco,
        profundidade_antebraco,

        largura_punho,
        profundidade_punho,

        largura_palma,
        profundidade_palma,

        raio_curvatura,
        espessura,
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
            "As dimensoes devem ser positivas."
        )

    if not np.isfinite(folga) or folga < 0:
        raise ValueError(
            "Folga invalida."
        )

    if not 0 < separacao <= 20:
        raise ValueError(
            "Separacao deve estar entre 0 e 20 graus."
        )

    if not 0 <= angulo_flexao <= 120:
        raise ValueError(
            "Angulo de flexao invalido."
        )

    if not 0 < posicao_polegar < 1:
        raise ValueError(
            "Posicao do polegar invalida."
        )

    if not np.isfinite(centro_angular_polegar):
        raise ValueError(
            "Centro angular invalido."
        )

    # ==================================
    # 2. GEOMETRIA ANATOMICA
    # ==================================

    geometria = GeometriaCotovelo(

        comprimento_braco=comprimento_braco,

        comprimento_antebraco=(
            comprimento_antebraco
        ),

        comprimento_palmar=(
            comprimento_palmar
        ),

        largura_braco=largura_braco,

        profundidade_braco=(
            profundidade_braco
        ),

        largura_cotovelo=largura_cotovelo,

        profundidade_cotovelo=(
            profundidade_cotovelo
        ),

        largura_antebraco=largura_antebraco,

        profundidade_antebraco=(
            profundidade_antebraco
        ),

        largura_punho=largura_punho,

        profundidade_punho=(
            profundidade_punho
        ),

        largura_palma=largura_palma,

        profundidade_palma=(
            profundidade_palma
        ),

        raio_curvatura=raio_curvatura,

        angulo_flexao=angulo_flexao,

        lateralidade=lateralidade,

        assimetria=assimetria,

        deslocamento_palmar=(
            deslocamento_palmar
        )
    )

    comprimento = geometria.comprimento

    # ==================================
    # 3. VERIFICACAO DA CURVATURA
    # ==================================

    geometria.verificar_curvatura(

        folga=folga,

        camada=espessura
    )

    # ==================================
    # 4. PERIMETRO MEDIO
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

    perimetros = calcular_perimetro(
        a,
        b
    )

    perimetro_medio = np.mean(
        perimetros
    )

    # ==================================
    # 5. DIVISAO EM DUAS METADES
    # ==================================

    abertura = np.deg2rad(
        separacao
    )

    amplitude = (

        np.pi

        - abertura / 2
    )

    largura = (

        perimetro_medio

        * amplitude

        / (2 * np.pi)
    )

    inicio_1 = abertura / 4

    inicio_2 = (

        np.pi

        + abertura / 4
    )

    # ==================================
    # 6. ABERTURA DO POLEGAR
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

    # Posicao longitudinal ao longo
    # da trajetoria curva

    centro_s = (

        geometria.trajetoria.inicio_palmar

        + posicao_polegar

        * comprimento_palmar
    )

    largura_polegar = (

        2 * raio_theta

        / amplitude

    ) * largura

    # ==================================
    # 7. ESTRUTURAS PLANAS
    # ==================================

    estrutura_1 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=True,

        centro_u=centro_u,

        centro_z=centro_s,

        largura_polegar=largura_polegar,

        altura_polegar=altura_polegar
    )

    estrutura_2 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=False
    )

    # ==================================
    # 8. EXTRUSAO
    # ==================================

    plana_1 = extrudar(

        estrutura_1,

        espessura,

        area_maxima
    )

    plana_2 = extrudar(

        estrutura_2,

        espessura,

        area_maxima
    )

    # ==================================
    # 9. MAPEAMENTO TRIDIMENSIONAL
    # ==================================

    metade_1 = mapear_malha(

        plana_1,

        geometria,

        largura,

        folga,

        inicio_1,

        amplitude
    )

    metade_2 = mapear_malha(

        plana_2,

        geometria,

        largura,

        folga,

        inicio_2,

        amplitude
    )

    # ==================================
    # 10. VALIDACAO DAS MALHAS
    # ==================================

    validacao_1 = validar_modelo(
        metade_1
    )

    validacao_2 = validar_modelo(
        metade_2
    )

    # ==================================
    # 11. VOLUME E MASSA
    # ==================================

    volume = (

        metade_1.volume

        + metade_2.volume

    ) / 1000

    massa = volume * densidade

    # ==================================
    # 12. RESULTADOS
    # ==================================

    dados = {

        "tipo": "cotovelo",

        "lateralidade": lateralidade,

        "comprimento": float(
            comprimento
        ),

        "comprimento_braco": (
            comprimento_braco
        ),

        "comprimento_antebraco": (
            comprimento_antebraco
        ),

        "comprimento_palmar": (
            comprimento_palmar
        ),

        "comprimento_arco": float(

            geometria.trajetoria.comprimento_arco
        ),

        "angulo_flexao": angulo_flexao,

        "raio_curvatura": raio_curvatura,

        "largura_plano": float(
            largura
        ),

        "folga": folga,

        "espessura": espessura,

        "separacao": separacao,

        "vertices": (

            len(metade_1.vertices)

            + len(metade_2.vertices)
        ),

        "faces": (

            len(metade_1.faces)

            + len(metade_2.faces)
        ),

        "volume": float(volume),

        "massa": float(massa),

        "densidade": densidade,

        "validacao_metade_1": (
            validacao_1
        ),

        "validacao_metade_2": (
            validacao_2
        ),

        "valida": bool(

            validacao_1["valida"]

            and validacao_2["valida"]
        )
    }

    return (

        metade_1,

        metade_2,

        dados
    )