import numpy as np
import trimesh

from shapely.geometry import Point, box
from shapely.affinity import scale, translate

from anatomia.mao import GeometriaMao


def calcular_perimetro(a, b):

    # Aproximacao de Ramanujan

    return np.pi * (
        3 * (a + b)
        - np.sqrt(
            (3 * a + b)
            * (a + 3 * b)
        )
    )


def criar_abertura_polegar(
    centro_u,
    centro_z,
    largura,
    altura
):

    # Circulo unitario

    abertura = Point(0, 0).buffer(
        1,
        resolution=32
    )

    # Transformacao em elipse

    abertura = scale(
        abertura,
        xfact=largura / 2,
        yfact=altura / 2,
        origin=(0, 0)
    )

    # Posicionamento da abertura

    abertura = translate(
        abertura,
        xoff=centro_u,
        yoff=centro_z
    )

    return abertura


def criar_estrutura_plana(
    largura,
    comprimento,
    com_polegar=False,
    centro_u=None,
    centro_z=None,
    largura_polegar=25,
    altura_polegar=30,
    margem_minima=3
):

    estrutura = box(
        0,
        0,
        largura,
        comprimento
    )

    if com_polegar:

        abertura = criar_abertura_polegar(
            centro_u,
            centro_z,
            largura_polegar,
            altura_polegar
        )

        # Verificacao da margem da abertura

        area_permitida = estrutura.buffer(
            -margem_minima
        )

        if not area_permitida.contains(
            abertura
        ):
            raise ValueError(
                "A abertura do polegar ultrapassa "
                "os limites permitidos."
            )

        # Operacao booleana

        estrutura = estrutura.difference(
            abertura
        )

    if estrutura.is_empty:
        raise ValueError(
            "Estrutura plana vazia."
        )

    if not estrutura.is_valid:
        raise ValueError(
            "Estrutura plana invalida."
        )

    if estrutura.geom_type != "Polygon":
        raise ValueError(
            "Estrutura possui partes desconectadas."
        )

    return estrutura


def extrudar(
    estrutura,
    espessura,
    area_maxima=4
):

    malha = trimesh.creation.extrude_polygon(
        estrutura,
        height=espessura,
        engine="triangle",
        triangle_args=f"pq25a{area_maxima}"
    )

    return malha


def mapear_malha(
    malha_plana,
    geometria,
    largura,
    folga,
    angulo_inicial,
    amplitude
):

    malha = malha_plana.copy()

    # Coordenadas da estrutura extrudada

    u, z, camada = malha.vertices.T

    # Evita pequenos erros numericos nos limites

    z = np.clip(
        z,
        0,
        geometria.comprimento
    )

    # Conversao da coordenada plana
    # em coordenada angular

    theta = (
        angulo_inicial
        + (u / largura) * amplitude
    )

    # Transformacao anatomica

    X, Y, Z = geometria.mapear(
        theta,
        z,
        folga=folga,
        camada=camada
    )

    malha.vertices = np.column_stack([
        X,
        Y,
        Z
    ])

    # Corrige a orientacao das faces
    # inclusive apos o espelhamento

    malha.fix_normals()

    return malha


def validar_modelo(malha):

    componentes = len(
        malha.split(
            only_watertight=False
        )
    )

    dados = {

        "vertices": len(malha.vertices),

        "faces": len(malha.faces),

        "fechada": bool(
            malha.is_watertight
        ),

        "orientacao_consistente": bool(
            malha.is_winding_consistent
        ),

        "volume_valido": bool(
            malha.is_volume
        ),

        "componentes": componentes,

        "volume_cm3": float(
            malha.volume / 1000
        ),

        "area_superficie_mm2": float(
            malha.area
        )
    }

    dados["valida"] = (

        dados["fechada"]

        and dados["orientacao_consistente"]

        and dados["volume_valido"]

        and componentes == 1

        and np.isfinite(
            malha.vertices
        ).all()
    )

    return dados


def gerar_modelo_radio(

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
    deslocamento_palmar=5,

    folga=2,
    espessura=3,

    altura_polegar=30,
    abertura_angular_polegar=60,
    centro_angular_polegar=45,
    posicao_polegar=0.5,

    separacao=4,
    area_maxima=4,
    densidade=1.24

):

    # -------------------------------
    # Validacao dos parametros
    # -------------------------------

    positivos = [

        comprimento_antebraco,
        comprimento_palmar,

        largura_superior,
        profundidade_superior,

        largura_punho,
        profundidade_punho,

        largura_palma,
        profundidade_palma,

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

    if not 0 <= separacao <= 20:
        raise ValueError(
            "Separacao invalida."
        )

    if not 0 < posicao_polegar < 1:
        raise ValueError(
            "Posicao do polegar invalida."
        )

    # -------------------------------
    # Geometria anatomica
    # -------------------------------

    geometria = GeometriaMao(

        comprimento_antebraco=(
            comprimento_antebraco
        ),

        comprimento_palmar=(
            comprimento_palmar
        ),

        largura_superior=largura_superior,

        profundidade_superior=(
            profundidade_superior
        ),

        largura_punho=largura_punho,

        profundidade_punho=(
            profundidade_punho
        ),

        largura_palma=largura_palma,

        profundidade_palma=(
            profundidade_palma
        ),

        lateralidade=lateralidade,

        assimetria=assimetria,

        deslocamento_palmar=(
            deslocamento_palmar
        )
    )

    comprimento = geometria.comprimento

    # -------------------------------
    # Largura do dominio plano
    # -------------------------------

    z_amostras = np.linspace(
        0,
        comprimento,
        200
    )

    a = (
        geometria.perfil.a(z_amostras)
        + folga
        + espessura / 2
    )

    b = (
        geometria.perfil.b(z_amostras)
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

    # -------------------------------
    # Divisao angular
    # -------------------------------

    abertura = np.deg2rad(
        separacao
    )

    amplitude = (
        np.pi - abertura / 2
    )

    largura = (
        perimetro_medio
        * amplitude
        / (2 * np.pi)
    )

    # Primeira metade

    inicio_1 = abertura / 4

    # Segunda metade

    inicio_2 = (
        np.pi + abertura / 4
    )

    # -------------------------------
    # Posicao da abertura do polegar
    # -------------------------------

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

    centro_z = (

        comprimento_antebraco

        + posicao_polegar
        * comprimento_palmar
    )

    largura_polegar = (

        2 * raio_theta
        / amplitude

    ) * largura

    # -------------------------------
    # Estruturas planas
    # -------------------------------

    estrutura_1 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=True,

        centro_u=centro_u,

        centro_z=centro_z,

        largura_polegar=largura_polegar,

        altura_polegar=altura_polegar
    )

    estrutura_2 = criar_estrutura_plana(

        largura=largura,

        comprimento=comprimento,

        com_polegar=False
    )

    # -------------------------------
    # Extrusao
    # -------------------------------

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

    # -------------------------------
    # Transformacao tridimensional
    # -------------------------------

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

    # -------------------------------
    # Validacao
    # -------------------------------

    validacao_1 = validar_modelo(
        metade_1
    )

    validacao_2 = validar_modelo(
        metade_2
    )

    volume = (

        metade_1.volume

        + metade_2.volume

    ) / 1000

    massa = volume * densidade

    dados = {

        "tipo": "radio_distal",

        "lateralidade": lateralidade,

        "comprimento": float(
            comprimento
        ),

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