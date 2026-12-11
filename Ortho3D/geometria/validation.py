
import numpy as np
import trimesh


# ==========================================
# QUALIDADE DOS TRIANGULOS
# ==========================================

def qualidade_triangulos(malha):

    triangulos = np.asarray(
        malha.triangles,
        dtype=float
    )

    if len(triangulos) == 0:
        return np.array([], dtype=float)

    # Vertices de cada triangulo

    A = triangulos[:, 0]
    B = triangulos[:, 1]
    C = triangulos[:, 2]

    # Vetores das arestas

    AB = B - A
    BC = C - B
    CA = A - C
    AC = C - A

    # Comprimentos das arestas ao quadrado

    l1 = np.sum(AB ** 2, axis=1)
    l2 = np.sum(BC ** 2, axis=1)
    l3 = np.sum(CA ** 2, axis=1)

    # Area pelo produto vetorial

    produto_vetorial = np.cross(
        AB,
        AC
    )

    areas = 0.5 * np.linalg.norm(
        produto_vetorial,
        axis=1
    )

    denominador = l1 + l2 + l3

    qualidade = np.zeros(
        len(triangulos),
        dtype=float
    )

    validos = (
        (denominador > 0)
        & np.isfinite(denominador)
        & np.isfinite(areas)
    )

    qualidade[validos] = (

        4 * np.sqrt(3)
        * areas[validos]

        / denominador[validos]
    )

    qualidade = np.clip(
        qualidade,
        0,
        1
    )

    return qualidade


# ==========================================
# ANALISE DAS ARESTAS
# ==========================================

def analisar_arestas(malha):

    ocorrencias = np.bincount(
        malha.edges_unique_inverse,
        minlength=len(malha.edges_unique)
    )

    # Uma face: aresta aberta

    abertas = np.count_nonzero(
        ocorrencias == 1
    )

    # Duas faces: aresta regular

    regulares = np.count_nonzero(
        ocorrencias == 2
    )

    # Mais de duas faces: nao manifold

    nao_manifold = np.count_nonzero(
        ocorrencias > 2
    )

    return {

        "arestas_totais": int(
            len(malha.edges_unique)
        ),

        "arestas_abertas": int(
            abertas
        ),

        "arestas_regulares": int(
            regulares
        ),

        "arestas_nao_manifold": int(
            nao_manifold
        )
    }


# ==========================================
# VERTICES DUPLICADOS
# ==========================================

def contar_vertices_duplicados(
    malha,
    casas_decimais=8
):

    vertices = np.asarray(
        malha.vertices
    )

    vertices_arredondados = np.round(
        vertices,
        decimals=casas_decimais
    )

    vertices_unicos = np.unique(
        vertices_arredondados,
        axis=0
    )

    quantidade = (

        len(vertices)

        - len(vertices_unicos)
    )

    return int(quantidade)


# ==========================================
# FACES DEGENERADAS
# ==========================================

def contar_faces_degeneradas(
    malha,
    tolerancia_area=1e-8
):

    areas = np.asarray(
        malha.area_faces
    )

    faces = np.asarray(
        malha.faces
    )

    # Faces com area muito pequena
    # ou valores nao finitos

    areas_invalidas = (

        (areas <= tolerancia_area)

        | ~np.isfinite(areas)
    )

    # Faces com vertices repetidos

    vertices_repetidos = (

        (faces[:, 0] == faces[:, 1])

        | (faces[:, 1] == faces[:, 2])

        | (faces[:, 0] == faces[:, 2])
    )

    degeneradas = (

        areas_invalidas

        | vertices_repetidos
    )

    return int(
        np.count_nonzero(degeneradas)
    )


# ==========================================
# ANALISE DAS NORMAIS
# ==========================================

def verificar_normais(malha):

    normais = np.asarray(
        malha.face_normals
    )

    if len(normais) == 0:
        return False

    if not np.isfinite(normais).all():
        return False

    comprimentos = np.linalg.norm(
        normais,
        axis=1
    )

    return bool(

        np.allclose(

            comprimentos,

            1.0,

            atol=1e-6,

            rtol=0
        )
    )



def verificar_autointersecoes(malha):
    """Verifica autointersecoes com Open3D, quando disponivel.

    Retorna None quando a dependencia nao esta instalada, evitando
    classificar uma verificacao nao executada como aprovada.
    """
    try:
        import open3d as o3d
    except ImportError:
        return None

    modelo = o3d.geometry.TriangleMesh()
    modelo.vertices = o3d.utility.Vector3dVector(
        np.asarray(malha.vertices, dtype=float)
    )
    modelo.triangles = o3d.utility.Vector3iVector(
        np.asarray(malha.faces, dtype=np.int32)
    )
    return bool(modelo.is_self_intersecting())


def verificar_dimensoes_impressora(malha, dimensoes_mesa, margem=0.0):
    """Compara as dimensoes alinhadas aos eixos com o volume util da mesa."""
    mesa = np.asarray(dimensoes_mesa, dtype=float)
    margem = float(margem)
    if mesa.shape != (3,) or not np.isfinite(mesa).all() or np.any(mesa <= 0):
        raise ValueError("Dimensoes da impressora invalidas.")
    if not np.isfinite(margem) or margem < 0:
        raise ValueError("Margem da impressora invalida.")
    disponivel = mesa - 2.0 * margem
    dimensoes = np.asarray(malha.extents, dtype=float)
    return {
        "dimensoes_mm": dimensoes.tolist(),
        "volume_util_mm": disponivel.tolist(),
        "compativel": bool(np.all(dimensoes <= disponivel + 1e-6)),
    }

# ==========================================
# ANALISE COMPLETA DA MALHA
# ==========================================

def analisar_malha(
    malha,
    tolerancia_area=1e-8
):

    # ======================================
    # 1. VALIDACAO DA ENTRADA
    # ======================================

    if not isinstance(
        malha,
        trimesh.Trimesh
    ):

        raise TypeError(
            "O objeto deve ser uma "
            "malha Trimesh."
        )

    if len(malha.vertices) == 0:

        raise ValueError(
            "A malha nao possui vertices."
        )

    if len(malha.faces) == 0:

        raise ValueError(
            "A malha nao possui faces."
        )

    if not np.isfinite(
        malha.vertices
    ).all():

        raise ValueError(
            "A malha possui coordenadas "
            "invalidas."
        )

    if (
        not np.isfinite(tolerancia_area)
        or tolerancia_area < 0
    ):

        raise ValueError(
            "Tolerancia de area invalida."
        )

    if (
        np.min(malha.faces) < 0
        or np.max(malha.faces)
        >= len(malha.vertices)
    ):

        raise ValueError(
            "Indices de faces invalidos."
        )

    # ======================================
    # 2. INFORMACOES BASICAS
    # ======================================

    vertices = len(
        malha.vertices
    )

    faces = len(
        malha.faces
    )

    volume = float(
        malha.volume / 1000
    )

    area_superficie = float(
        malha.area
    )

    # ======================================
    # 3. ANALISE TOPOLOGICA
    # ======================================

    dados_arestas = analisar_arestas(
        malha
    )

    vertices_duplicados = (
        contar_vertices_duplicados(
            malha
        )
    )

    faces_degeneradas = (
        contar_faces_degeneradas(
            malha,
            tolerancia_area
        )
    )

    componentes = len(

        malha.split(
            only_watertight=False
        )
    )

    euler = int(
        malha.euler_number
    )

    # ======================================
    # 4. VALIDACAO GEOMETRICA BASICA
    # ======================================

    malha_fechada = bool(
        malha.is_watertight
    )

    orientacao_consistente = bool(
        malha.is_winding_consistent
    )

    volume_valido = bool(

        malha.is_volume

        and np.isfinite(volume)

        and volume > 0
    )

    normais_finitas = (
        verificar_normais(malha)
    )

    # ======================================
    # 5. QUALIDADE DOS TRIANGULOS
    # ======================================

    qualidade = qualidade_triangulos(
        malha
    )

    qualidade_minima = float(
        np.min(qualidade)
    )

    qualidade_media = float(
        np.mean(qualidade)
    )

    qualidade_maxima = float(
        np.max(qualidade)
    )

    desvio_qualidade = float(
        np.std(qualidade)
    )

    # ======================================
    # 6. CLASSIFICACAO DOS TRIANGULOS
    # ======================================

    # Ruins: Q < 0.3

    triangulos_ruins = int(

        np.count_nonzero(
            qualidade < 0.3
        )
    )

    # Regulares: 0.3 <= Q < 0.7

    triangulos_regulares = int(

        np.count_nonzero(

            (qualidade >= 0.3)

            & (qualidade < 0.7)
        )
    )

    # Bons: Q >= 0.7

    triangulos_bons = int(

        np.count_nonzero(
            qualidade >= 0.7
        )
    )

    percentual_triangulos_bons = float(

        100 * triangulos_bons / faces
    )

    # ======================================
    # 7. CRITERIOS DE APROVACAO
    # ======================================

    aprovada = bool(

        malha_fechada

        and orientacao_consistente

        and volume_valido

        and normais_finitas

        and componentes == 1

        and vertices_duplicados == 0

        and faces_degeneradas == 0

        and dados_arestas[
            "arestas_abertas"
        ] == 0

        and dados_arestas[
            "arestas_nao_manifold"
        ] == 0
    )

    # ======================================
    # 8. DICIONARIO DE RESULTADOS
    # ======================================

    autointersecoes = verificar_autointersecoes(malha)

    dados = {

        "autointersecoes": autointersecoes,

        "verificacao_autointersecoes_disponivel": (
            autointersecoes is not None
        ),

        "vertices": int(vertices),

        "faces": int(faces),

        "vertices_duplicados": (
            vertices_duplicados
        ),

        "faces_degeneradas": (
            faces_degeneradas
        ),

        "arestas_totais": (
            dados_arestas[
                "arestas_totais"
            ]
        ),

        "arestas_abertas": (
            dados_arestas[
                "arestas_abertas"
            ]
        ),

        "arestas_regulares": (
            dados_arestas[
                "arestas_regulares"
            ]
        ),

        "arestas_nao_manifold": (
            dados_arestas[
                "arestas_nao_manifold"
            ]
        ),

        "componentes": int(
            componentes
        ),

        "euler": euler,

        "malha_fechada": (
            malha_fechada
        ),

        "orientacao_consistente": (
            orientacao_consistente
        ),

        "normais_finitas": (
            normais_finitas
        ),

        "volume_valido": (
            volume_valido
        ),

        "volume_cm3": volume,

        "area_superficie_mm2": (
            area_superficie
        ),

        "qualidade_minima": (
            qualidade_minima
        ),

        "qualidade_media": (
            qualidade_media
        ),

        "qualidade_maxima": (
            qualidade_maxima
        ),

        "desvio_qualidade": (
            desvio_qualidade
        ),

        "triangulos_ruins": (
            triangulos_ruins
        ),

        "triangulos_regulares": (
            triangulos_regulares
        ),

        "triangulos_bons": (
            triangulos_bons
        ),

        "percentual_triangulos_bons": (
            percentual_triangulos_bons
        ),

        "aprovada": aprovada
    }

    return dados


# ==========================================
# EXIBICAO DOS RESULTADOS
# ==========================================

def mostrar_relatorio(
    dados,
    titulo="RELATORIO DE VALIDACAO"
):

    print("\n" + "=" * 55)

    print(titulo)

    print("=" * 55)

    print("\nINFORMACOES GEOMETRICAS")

    print(
        "Vertices:",
        dados["vertices"]
    )

    print(
        "Faces:",
        dados["faces"]
    )

    print(
        "Volume:",
        round(dados["volume_cm3"], 4),
        "cm3"
    )

    print(
        "Area superficial:",
        round(
            dados["area_superficie_mm2"],
            4
        ),
        "mm2"
    )

    print("\nANALISE TOPOLOGICA")

    print(
        "Arestas totais:",
        dados["arestas_totais"]
    )

    print(
        "Arestas abertas:",
        dados["arestas_abertas"]
    )

    print(
        "Arestas regulares:",
        dados["arestas_regulares"]
    )

    print(
        "Arestas nao manifold:",
        dados["arestas_nao_manifold"]
    )

    print(
        "Vertices duplicados:",
        dados["vertices_duplicados"]
    )

    print(
        "Faces degeneradas:",
        dados["faces_degeneradas"]
    )

    print(
        "Componentes:",
        dados["componentes"]
    )

    print(
        "Caracteristica de Euler:",
        dados["euler"]
    )

    print("\nVALIDACAO GEOMETRICA BASICA")

    print(
        "Malha fechada:",
        dados["malha_fechada"]
    )

    print(
        "Orientacao consistente:",
        dados["orientacao_consistente"]
    )

    print(
        "Normais finitas e unitarias:",
        dados["normais_finitas"]
    )

    print(
        "Volume valido:",
        dados["volume_valido"]
    )

    print("\nQUALIDADE DOS TRIANGULOS")

    print(
        "Qualidade minima:",
        round(dados["qualidade_minima"], 4)
    )

    print(
        "Qualidade media:",
        round(dados["qualidade_media"], 4)
    )

    print(
        "Qualidade maxima:",
        round(dados["qualidade_maxima"], 4)
    )

    print(
        "Desvio padrao:",
        round(dados["desvio_qualidade"], 4)
    )

    print(
        "Triangulos ruins:",
        dados["triangulos_ruins"]
    )

    print(
        "Triangulos regulares:",
        dados["triangulos_regulares"]
    )

    print(
        "Triangulos bons:",
        dados["triangulos_bons"]
    )

    print(

        "Percentual de triangulos bons:",

        round(
            dados["percentual_triangulos_bons"],
            2
        ),

        "%"
    )

    print("\nRESULTADO FINAL")

    if dados["aprovada"]:

        print(
            "MALHA APROVADA "
            "NA VALIDACAO BASICA"
        )

    else:

        print(
            "MALHA REPROVADA "
            "NA VALIDACAO BASICA"
        )

    print("=" * 55)


# ==========================================
# TESTE INDEPENDENTE DO MODULO
# ==========================================

def main():

    # Cria uma malha fechada para teste

    cubo = trimesh.creation.box(
        extents=[50, 50, 50]
    )

    dados = analisar_malha(cubo)

    mostrar_relatorio(
        dados,
        "TESTE 1 - CUBO FECHADO"
    )

    assert dados["aprovada"]

    # Cria uma copia com uma face removida

    cubo_aberto = cubo.copy()

    mascara = np.ones(
        len(cubo_aberto.faces),
        dtype=bool
    )

    mascara[0] = False

    cubo_aberto.update_faces(
        mascara
    )

    cubo_aberto.remove_unreferenced_vertices()

    dados_aberto = analisar_malha(
        cubo_aberto
    )

    mostrar_relatorio(
        dados_aberto,
        "TESTE 2 - CUBO ABERTO"
    )

    assert not dados_aberto["aprovada"]

    # Testa a qualidade de um
    # triangulo equilatero

    triangulo = trimesh.Trimesh(

        vertices=[

            [0, 0, 0],

            [1, 0, 0],

            [0.5, np.sqrt(3) / 2, 0]
        ],

        faces=[
            [0, 1, 2]
        ],

        process=False
    )

    qualidade = qualidade_triangulos(
        triangulo
    )

    assert np.isclose(
        qualidade[0],
        1.0
    )

    print(
        "\nQualidade do triangulo equilatero:",
        qualidade[0]
    )

    print(
        "\nTodos os testes foram concluidos."
    )


if __name__ == "__main__":

    main()
