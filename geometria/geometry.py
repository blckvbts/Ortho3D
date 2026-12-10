
import numpy as np
import trimesh

from shapely.geometry import MultiPoint, box
from shapely.ops import voronoi_diagram, unary_union

from geometria.fixacao import adicionar_fixacoes


# ======================================
# 1. GERACAO DO PADRAO VORONOI
# ======================================

def gerar_padrao(
    largura,
    comprimento,
    n_pontos,
    parede,
    margem
):

    rng = np.random.default_rng(42)

    pontos = rng.uniform(
        low=[0, 0],
        high=[largura, comprimento],
        size=(n_pontos, 2)
    )

    plano = box(
        0, 0,
        largura, comprimento
    )

    area_interna = box(
        margem,
        margem,
        largura - margem,
        comprimento - margem
    )

    diagrama = voronoi_diagram(
        MultiPoint(pontos),
        envelope=plano
    )

    aberturas = []

    for celula in diagrama.geoms:

        # Limita a celula ao plano
        celula = celula.intersection(plano)

        # Reduz a celula para formar as paredes
        abertura = celula.buffer(
            -parede / 2
        )

        # Preserva as margens externas
        abertura = abertura.intersection(
            area_interna
        )

        if not abertura.is_empty:
            aberturas.append(abertura)

    # Uniao das aberturas
    vazios = unary_union(aberturas)

    # Diferenca booleana
    estrutura = plano.difference(vazios)

    percentual = (
        vazios.area / plano.area
    ) * 100

    return estrutura, percentual


# ======================================
# 2. MAPEAMENTO PARAMETRICO 3D
# ======================================

def curvar_malha(
    malha_plana,
    largura,
    comprimento,
    a0,
    b0,
    a1,
    b1,
    folga,
    angulo_inicial,
    separacao=4
):

    malha = malha_plana.copy()

    # Coordenadas do modelo plano
    u, v, r = malha.vertices.T

    # Separacao angular entre as metades
    abertura = np.deg2rad(separacao)

    amplitude = np.pi - abertura / 2

    theta = (
        angulo_inicial
        + abertura / 4
        + (u / largura) * amplitude
    )

    # Interpolacao dos semieixos
    t = v / comprimento

    A = a0 + (a1 - a0) * t
    B = b0 + (b1 - b0) * t

    # Transformacao para coordenadas 3D
    X = (A + folga + r) * np.cos(theta)

    Y = (B + folga + r) * np.sin(theta)

    Z = v

    # Atualizacao dos vertices
    malha.vertices = np.column_stack([
        X,
        Y,
        Z
    ])

    # Corrige a orientacao das normais
    malha.fix_normals()

    return malha


# ======================================
# 3. EXTRUSAO E TRIANGULACAO
# ======================================

def extrudar_estrutura(
    estrutura,
    espessura,
    area_maxima
):

    if estrutura.is_empty:
        raise ValueError(
            "A estrutura geometrica esta vazia."
        )

    if not estrutura.is_valid:
        raise ValueError(
            "A estrutura bidimensional e invalida."
        )

    if estrutura.geom_type != "Polygon":
        raise ValueError(
            "A estrutura possui partes desconectadas."
        )

    malha = trimesh.creation.extrude_polygon(
        estrutura,
        height=espessura,
        engine="triangle",
        triangle_args=f"pq25a{area_maxima}"
    )

    return malha


# ======================================
# 4. VALIDACAO BASICA DA MALHA
# ======================================

def validar_malha(malha):

    componentes = len(
        malha.split(only_watertight=False)
    )

    dados = {
        "fechada": bool(
            malha.is_watertight
        ),

        "orientacao_consistente": bool(
            malha.is_winding_consistent
        ),

        "volume_valido": bool(
            malha.is_volume
        ),

        "componentes": componentes
    }

    dados["valida"] = (
        dados["fechada"]
        and dados["orientacao_consistente"]
        and dados["volume_valido"]
        and componentes == 1
    )

    return dados


# ======================================
# 5. GERACAO COMPLETA DA ORTESE
# ======================================

def gerar_ortese(
    comprimento=230,
    largura_pulso=50,
    profundidade_pulso=35,
    largura_superior=80,
    profundidade_superior=60,
    folga=2,
    espessura=3,
    n_pontos=25,
    parede=3,
    margem=6,
    area_maxima=4,
    com_fixacao=True,
    quantidade_fixacoes=3,
    separacao=4,
    densidade=1.24
):

    # ==================================
    # VALIDACAO DOS PARAMETROS
    # ==================================

    dimensoes = [
        comprimento,
        largura_pulso,
        profundidade_pulso,
        largura_superior,
        profundidade_superior,
        espessura,
        parede,
        area_maxima,
        densidade
    ]

    if any(
        not np.isfinite(valor) or valor <= 0
        for valor in dimensoes
    ):
        raise ValueError(
            "As dimensoes devem ser positivas e finitas."
        )

    if not np.isfinite(folga) or folga < 0:
        raise ValueError(
            "A folga nao pode ser negativa."
        )

    if not np.isfinite(margem) or margem < 0:
        raise ValueError(
            "A margem nao pode ser negativa."
        )

    if not isinstance(n_pontos, (int, np.integer)):
        raise ValueError(
            "A quantidade de pontos deve ser inteira."
        )

    if n_pontos < 5:
        raise ValueError(
            "Utilize pelo menos 5 pontos geradores."
        )

    if not 0 <= separacao <= 20:
        raise ValueError(
            "A separacao deve estar entre 0 e 20 graus."
        )

    if com_fixacao and quantidade_fixacoes not in [1, 2, 3]:
        raise ValueError(
            "Utilize entre 1 e 3 fixacoes."
        )

    # ==================================
    # SEMIEIXOS DAS ELIPSES
    # ==================================

    a0 = largura_pulso / 2
    b0 = profundidade_pulso / 2

    a1 = largura_superior / 2
    b1 = profundidade_superior / 2

    # Semieixos medios da ortese
    a = (
        (a0 + a1) / 2
        + folga
        + espessura / 2
    )

    b = (
        (b0 + b1) / 2
        + folga
        + espessura / 2
    )

    # ==================================
    # PERIMETRO DA ELIPSE
    # Aproximacao de Ramanujan
    # ==================================

    perimetro = np.pi * (
        3 * (a + b)
        - np.sqrt(
            (3 * a + b) * (a + 3 * b)
        )
    )

    # Largura aproximada de cada metade
    largura = (
        perimetro / 2
    ) * (
        1 - separacao / 360
    )

    if 2 * margem >= min(
        largura,
        comprimento
    ):
        raise ValueError(
            "Margem muito grande para a ortese."
        )

    # ==================================
    # GERACAO DO VORONOI
    # ==================================

    estrutura, percentual = gerar_padrao(
        largura,
        comprimento,
        n_pontos,
        parede,
        margem
    )

    # ==================================
    # SISTEMA DE FIXACAO
    # ==================================

    if com_fixacao:

        if largura <= 24:
            raise ValueError(
                "Largura insuficiente para as fixacoes."
            )

        if comprimento < 60:
            raise ValueError(
                "Comprimento insuficiente para as fixacoes."
            )

        estrutura = adicionar_fixacoes(
            estrutura,
            largura,
            comprimento,
            quantidade=quantidade_fixacoes
        )

    # ==================================
    # RECALCULO DA AREA VAZADA
    # ==================================

    area_total = largura * comprimento

    percentual = (
        1 - estrutura.area / area_total
    ) * 100

    # ==================================
    # EXTRUSAO DA ORTESE VAZADA
    # ==================================

    malha_plana = extrudar_estrutura(
        estrutura,
        espessura,
        area_maxima
    )

    # ==================================
    # PRIMEIRA METADE
    # ==================================

    metade_1 = curvar_malha(
        malha_plana,
        largura,
        comprimento,
        a0,
        b0,
        a1,
        b1,
        folga,
        angulo_inicial=0,
        separacao=separacao
    )

    # ==================================
    # SEGUNDA METADE
    # ==================================

    metade_2 = curvar_malha(
        malha_plana,
        largura,
        comprimento,
        a0,
        b0,
        a1,
        b1,
        folga,
        angulo_inicial=np.pi,
        separacao=separacao
    )

    # ==================================
    # VOLUME DA ORTESE VAZADA
    # Conversao de mm3 para cm3
    # ==================================

    volume = (
        metade_1.volume
        + metade_2.volume
    ) / 1000

    # ==================================
    # GERACAO DA ORTESE SOLIDA
    # ==================================

    plano_solido = box(
        0,
        0,
        largura,
        comprimento
    )

    malha_solida = extrudar_estrutura(
        plano_solido,
        espessura,
        area_maxima
    )

    solida_curvada = curvar_malha(
        malha_solida,
        largura,
        comprimento,
        a0,
        b0,
        a1,
        b1,
        folga,
        angulo_inicial=0,
        separacao=separacao
    )

    # Volume das duas metades solidas
    volume_solido = (
        2 * solida_curvada.volume
    ) / 1000

    if volume_solido <= 0:
        raise ValueError(
            "Volume da ortese solida invalido."
        )

    # ==================================
    # ECONOMIA DE MATERIAL
    # ==================================

    economia = (
        (volume_solido - volume)
        / volume_solido
    ) * 100

    # ==================================
    # ESTIMATIVA DE MASSA
    # Densidade padrao: PLA = 1.24 g/cm3
    # ==================================

    massa_vazada = volume * densidade

    massa_solida = volume_solido * densidade

    reducao_massa = (
        massa_solida - massa_vazada
    )

    # ==================================
    # VALIDACAO DAS DUAS METADES
    # ==================================

    validacao_1 = validar_malha(metade_1)

    validacao_2 = validar_malha(metade_2)

    validacao_solida = validar_malha(
        solida_curvada
    )

    malha_valida = (
        validacao_1["valida"]
        and validacao_2["valida"]
        and validacao_solida["valida"]
    )

    # ==================================
    # INFORMACOES GEOMETRICAS
    # ==================================

    dados = {

        "vertices": (
            len(metade_1.vertices)
            + len(metade_2.vertices)
        ),

        "faces": (
            len(metade_1.faces)
            + len(metade_2.faces)
        ),

        "volume": volume,

        "volume_solido": volume_solido,

        "area_vazada": percentual,

        "area_total_2d": area_total * 2,

        "area_material_2d": estrutura.area * 2,

        "economia": economia,

        "massa_vazada": massa_vazada,

        "massa_solida": massa_solida,

        "reducao_massa": reducao_massa,

        "densidade": densidade,

        "separacao": separacao,

        "largura_plano": largura,

        "com_fixacao": com_fixacao,

        "quantidade_fixacoes": (
            quantidade_fixacoes
            if com_fixacao
            else 0
        ),

        "validacao_metade_1": validacao_1,

        "validacao_metade_2": validacao_2,

        "validacao_solida": validacao_solida,

        "valida": malha_valida
    }

    return metade_1, metade_2, dados


# ======================================
# 6. MODELO TRIDIMENSIONAL DO ANTEBRACO
# ======================================

def gerar_antebraco(
    comprimento,
    largura_pulso,
    profundidade_pulso,
    largura_superior,
    profundidade_superior
):

    theta = np.linspace(
        0,
        2 * np.pi,
        100
    )

    z = np.linspace(
        0,
        comprimento,
        60
    )

    Theta, Z = np.meshgrid(
        theta,
        z
    )

    # Interpolacao linear
    t = Z / comprimento

    A = (
        largura_pulso
        + (
            largura_superior
            - largura_pulso
        ) * t
    ) / 2

    B = (
        profundidade_pulso
        + (
            profundidade_superior
            - profundidade_pulso
        ) * t
    ) / 2

    # Coordenadas parametricas
    X = A * np.cos(Theta)

    Y = B * np.sin(Theta)

    return X, Y, Z


# ======================================
# 7. TESTE INDEPENDENTE DO MODULO
# ======================================

if __name__ == "__main__":

    print("Gerando ortese...")
    print()

    try:

        metade_1, metade_2, dados = gerar_ortese()

        print("========== ORTHO3D ==========")

        print(
            f"Vertices: {dados['vertices']}"
        )

        print(
            f"Faces: {dados['faces']}"
        )

        print(
            f"Volume solido: "
            f"{dados['volume_solido']:.2f} cm3"
        )

        print(
            f"Volume vazado: "
            f"{dados['volume']:.2f} cm3"
        )

        print(
            f"Area vazada 2D: "
            f"{dados['area_vazada']:.2f}%"
        )

        print(
            f"Economia de material: "
            f"{dados['economia']:.2f}%"
        )

        print(
            f"Massa solida: "
            f"{dados['massa_solida']:.2f} g"
        )

        print(
            f"Massa vazada: "
            f"{dados['massa_vazada']:.2f} g"
        )

        print(
            f"Reducao de massa: "
            f"{dados['reducao_massa']:.2f} g"
        )

        print(
            f"Separacao angular: "
            f"{dados['separacao']} graus"
        )

        print(
            f"Quantidade de fixacoes: "
            f"{dados['quantidade_fixacoes']}"
        )

        print()

        print("VALIDACAO DA METADE 1")

        for chave, valor in dados[
            "validacao_metade_1"
        ].items():

            print(f"{chave}: {valor}")

        print()

        print("VALIDACAO DA METADE 2")

        for chave, valor in dados[
            "validacao_metade_2"
        ].items():

            print(f"{chave}: {valor}")

        print()

        print(
            f"Validacao geral: {dados['valida']}"
        )

        if dados["valida"]:

            metade_1.export(
                "ortese_metade_1.stl"
            )

            metade_2.export(
                "ortese_metade_2.stl"
            )

            print()
            print("Arquivos STL exportados!")

        else:

            print()
            print("A malha apresentou problemas.")

    except Exception as erro:

        print(f"ERRO: {erro}")
