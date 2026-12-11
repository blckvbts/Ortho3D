import json
import math
from pathlib import Path

import numpy as np
import trimesh

try:
    import open3d as o3d
except ImportError:
    o3d = None


# ============================================================
# CONVERSAO PARA OPEN3D
# ============================================================

def converter_open3d(malha):

    if o3d is None:
        raise ImportError(
            "Open3D nao esta instalado."
        )

    modelo = o3d.geometry.TriangleMesh()

    modelo.vertices = o3d.utility.Vector3dVector(
        np.asarray(malha.vertices)
    )

    modelo.triangles = o3d.utility.Vector3iVector(
        np.asarray(malha.faces)
    )

    modelo.compute_vertex_normals()

    return modelo


# ============================================================
# VALIDACAO PARA FABRICACAO
# ============================================================

def verificar_fabricacao(malha):

    resultado = {
        "malha_fechada": False,
        "orientacao_consistente": False,
        "volume_valido": False,
        "autointersecoes": None,
        "arestas_manifold": None,
        "vertices_manifold": None,
        "orientavel": None,
        "verificacao_completa": False,
        "aprovada": False,
        "erro": None
    }

    if not isinstance(malha, trimesh.Trimesh):

        resultado["erro"] = (
            "Objeto nao e uma malha Trimesh."
        )

        return resultado

    if len(malha.vertices) == 0 or len(malha.faces) == 0:

        resultado["erro"] = "Malha vazia."

        return resultado

    if not np.all(np.isfinite(malha.vertices)):

        resultado["erro"] = (
            "A malha possui vertices invalidos."
        )

        return resultado

    resultado["malha_fechada"] = bool(
        malha.is_watertight
    )

    resultado["orientacao_consistente"] = bool(
        malha.is_winding_consistent
    )

    resultado["volume_valido"] = bool(
        malha.is_volume
        and np.isfinite(malha.volume)
        and malha.volume > 0
    )

    if o3d is None:

        resultado["erro"] = (
            "Open3D indisponivel. "
            "Validacao avancada incompleta."
        )

        return resultado

    try:

        modelo = converter_open3d(malha)

        resultado["autointersecoes"] = bool(
            modelo.is_self_intersecting()
        )

        resultado["arestas_manifold"] = bool(
            modelo.is_edge_manifold(
                allow_boundary_edges=False
            )
        )

        resultado["vertices_manifold"] = bool(
            modelo.is_vertex_manifold()
        )

        resultado["orientavel"] = bool(
            modelo.is_orientable()
        )

        resultado["verificacao_completa"] = True

        resultado["aprovada"] = bool(
            resultado["malha_fechada"]
            and resultado["orientacao_consistente"]
            and resultado["volume_valido"]
            and not resultado["autointersecoes"]
            and resultado["arestas_manifold"]
            and resultado["vertices_manifold"]
            and resultado["orientavel"]
        )

    except Exception as erro:

        resultado["erro"] = str(erro)

        resultado["verificacao_completa"] = False

        resultado["aprovada"] = False

    return resultado


# ============================================================
# DIMENSOES DA MALHA
# ============================================================

def calcular_dimensoes(malha):

    dimensoes = np.asarray(
        malha.extents,
        dtype=float
    )

    return {
        "x": float(dimensoes[0]),
        "y": float(dimensoes[1]),
        "z": float(dimensoes[2]),
        "largura_mm": float(dimensoes[0]),
        "profundidade_mm": float(dimensoes[1]),
        "altura_mm": float(dimensoes[2]),
        "dimensoes_mm": dimensoes.tolist()
    }


# ============================================================
# POSICIONAMENTO NA MESA
# ============================================================

def posicionar_na_mesa(malha):

    modelo = malha.copy()

    minimo = modelo.bounds[0]

    deslocamento = -np.asarray(
        minimo,
        dtype=float
    )

    modelo.apply_translation(
        deslocamento
    )

    return modelo


# ============================================================
# ANALISE DE SUPORTES
# ============================================================

def analisar_suportes(
    malha,
    angulo_limite=45,
    tolerancia=0.05
):

    if not 0 < angulo_limite < 90:

        raise ValueError(
            "O angulo limite deve estar entre 0 e 90 graus."
        )

    if tolerancia < 0:

        raise ValueError(
            "A tolerancia nao pode ser negativa."
        )

    normais = np.asarray(
        malha.face_normals
    )

    areas = np.asarray(
        malha.area_faces
    )

    triangulos = np.asarray(
        malha.triangles
    )

    angulo_rad = np.radians(
        angulo_limite
    )

    limite_normal = -np.sin(
        angulo_rad
    )

    # Faces orientadas para baixo.

    faces_inclinadas = (
        normais[:, 2] < limite_normal
    )

    # Identifica as faces apoiadas diretamente
    # sobre a mesa de impressao.

    altura_base = float(
        malha.bounds[0][2]
    )

    alturas_vertices = triangulos[:, :, 2]

    faces_na_mesa = np.all(
        np.abs(
            alturas_vertices - altura_base
        ) <= tolerancia,
        axis=1
    )

    # Faces apoiadas na mesa nao precisam
    # ser contabilizadas como regioes criticas.

    mascara = (
        faces_inclinadas
        & ~faces_na_mesa
    )

    area_total = float(
        np.sum(areas)
    )

    area_critica = float(
        np.sum(areas[mascara])
    )

    if area_total > 0:

        percentual = (
            area_critica
            / area_total
            * 100
        )

    else:

        percentual = 0.0

    return {
        "mascara": mascara,
        "faces_criticas": int(
            np.count_nonzero(mascara)
        ),
        "area_critica_mm2": area_critica,
        "area_total_mm2": area_total,
        "percentual_critico": float(percentual),
        "angulo_limite": float(angulo_limite)
    }


# ============================================================
# VERIFICACAO DAS DIMENSOES DA IMPRESSORA
# ============================================================

def cabe_na_impressora(
    malha,
    mesa=(220, 220, 250),
    margem=0
):

    mesa = np.asarray(
        mesa,
        dtype=float
    )

    if mesa.shape != (3,):

        raise ValueError(
            "A mesa deve possuir tres dimensoes."
        )

    if not np.all(np.isfinite(mesa)):

        raise ValueError(
            "Dimensoes invalidas."
        )

    if not np.isfinite(margem) or margem < 0:

        raise ValueError(
            "Margem invalida."
        )

    disponivel = mesa - 2 * margem

    if np.any(disponivel <= 0):

        raise ValueError(
            "Volume util da impressora invalido."
        )

    dimensoes = np.asarray(
        malha.extents
    )

    return bool(
        np.all(
            dimensoes <= disponivel + 1e-6
        )
    )


# ============================================================
# AVALIACAO DE UMA ORIENTACAO
# ============================================================

def avaliar_orientacao(
    malha,
    mesa=(220, 220, 250),
    angulo_limite=45
):

    dimensoes = np.asarray(
        malha.extents,
        dtype=float
    )

    suportes = analisar_suportes(
        malha,
        angulo_limite
    )

    altura = float(
        dimensoes[2]
    )

    percentual = suportes[
        "percentual_critico"
    ]

    custo_suporte = percentual / 100

    custo_altura = altura / mesa[2]

    # Funcao objetivo:
    # 80% regioes criticas de suporte
    # 20% altura de impressao.

    custo = (
        0.8 * custo_suporte
        + 0.2 * custo_altura
    )

    cabe = cabe_na_impressora(
        malha,
        mesa
    )

    return {
        "dimensoes_mm": dimensoes.tolist(),
        "largura_mm": float(dimensoes[0]),
        "profundidade_mm": float(dimensoes[1]),
        "altura_mm": altura,
        "faces_criticas": suportes[
            "faces_criticas"
        ],
        "area_critica_mm2": suportes[
            "area_critica_mm2"
        ],
        "percentual_critico": percentual,
        "cabe_na_impressora": cabe,
        "custo": float(custo)
    }


# ============================================================
# OTIMIZACAO BASICA DA ORIENTACAO
# ============================================================

def otimizar_orientacao(
    malha,
    mesa=(220, 220, 250),
    angulo_limite=45
):

    mesa = np.asarray(
        mesa,
        dtype=float
    )

    if (
        mesa.shape != (3,)
        or not np.all(np.isfinite(mesa))
        or np.any(mesa <= 0)
    ):

        raise ValueError(
            "Dimensoes da impressora invalidas."
        )

    if not 0 < angulo_limite < 90:

        raise ValueError(
            "Angulo limite invalido."
        )

    orientacoes = [
        ("Original", 0, [1, 0, 0]),

        ("X +90", 90, [1, 0, 0]),

        ("X -90", -90, [1, 0, 0]),

        ("X 180", 180, [1, 0, 0]),

        ("Y +90", 90, [0, 1, 0]),

        ("Y -90", -90, [0, 1, 0])
    ]

    melhor_modelo = None

    melhor_resultado = None

    melhor_custo = float("inf")

    resultados = []

    for nome, angulo, eixo in orientacoes:

        modelo = malha.copy()

        matriz = trimesh.transformations.rotation_matrix(
            np.radians(angulo),
            eixo
        )

        modelo.apply_transform(
            matriz
        )

        modelo = posicionar_na_mesa(
            modelo
        )

        resultado = avaliar_orientacao(
            modelo,
            mesa=mesa,
            angulo_limite=angulo_limite
        )

        resultado["orientacao"] = nome

        resultado["nome"] = nome

        resultado["angulo"] = float(angulo)

        resultado["eixo"] = list(eixo)

        resultado["volume_preservado"] = bool(
            np.isclose(
                modelo.volume,
                malha.volume,
                rtol=1e-6,
                atol=1e-6
            )
        )

        resultados.append(
            resultado
        )

        if not resultado["cabe_na_impressora"]:

            continue

        if not resultado["volume_preservado"]:

            continue

        if resultado["custo"] < melhor_custo:

            melhor_custo = resultado["custo"]

            melhor_modelo = modelo

            melhor_resultado = resultado.copy()

    return (
        melhor_modelo,
        melhor_resultado,
        resultados
    )


# ============================================================
# ESTIMATIVA DE FILAMENTO
# ============================================================

def estimar_filamento(
    malha,
    densidade=1.24,
    diametro_filamento=1.75,
    preco_kg=100
):

    valores = [
        densidade,
        diametro_filamento,
        preco_kg
    ]

    if not all(
        math.isfinite(v)
        for v in valores
    ):

        raise ValueError(
            "Parametros de material invalidos."
        )

    if densidade <= 0:

        raise ValueError(
            "A densidade deve ser positiva."
        )

    if diametro_filamento <= 0:

        raise ValueError(
            "O diametro deve ser positivo."
        )

    if preco_kg < 0:

        raise ValueError(
            "O preco nao pode ser negativo."
        )

    volume_mm3 = float(
        malha.volume
    )

    if (
        not np.isfinite(volume_mm3)
        or volume_mm3 <= 0
        or not malha.is_volume
    ):

        raise ValueError(
            "A malha nao possui volume valido."
        )

    # Conversao de mm3 para cm3.

    volume_cm3 = volume_mm3 / 1000

    # Massa em gramas.

    massa_g = volume_cm3 * densidade

    # Area transversal do filamento.

    raio = diametro_filamento / 2

    area_filamento = (
        np.pi * raio ** 2
    )

    # Comprimento em milimetros.

    comprimento_mm = (
        volume_mm3
        / area_filamento
    )

    # Conversao para metros.

    comprimento_m = (
        comprimento_mm / 1000
    )

    # Custo estimado do material.

    custo = (
        massa_g / 1000
    ) * preco_kg

    return {
        "volume_mm3": float(volume_mm3),
        "volume_cm3": float(volume_cm3),
        "massa_g": float(massa_g),
        "densidade": float(densidade),
        "comprimento_filamento_m": float(
            comprimento_m
        ),
        "diametro_filamento_mm": float(
            diametro_filamento
        ),
        "preco_kg": float(preco_kg),
        "custo_estimado": float(custo)
    }


# ============================================================
# PREPARACAO COMPLETA PARA IMPRESSAO
# ============================================================

def preparar_impressao(
    malha,
    mesa=(220, 220, 250),
    angulo_limite=45,
    densidade=1.24,
    diametro_filamento=1.75,
    preco_kg=100
):

    validacao_original = verificar_fabricacao(
        malha
    )

    if not validacao_original["aprovada"]:

        return None, {
            "validacao": validacao_original,
            "melhor_orientacao": None,
            "orientacoes_testadas": [],
            "filamento": None,
            "mesa_mm": list(mesa),
            "angulo_limite": angulo_limite,
            "aprovada": False,
            "erro": "Malha original nao aprovada."
        }

    modelo, melhor, resultados = (
        otimizar_orientacao(
            malha,
            mesa=mesa,
            angulo_limite=angulo_limite
        )
    )

    if modelo is None:

        return None, {
            "validacao": validacao_original,
            "melhor_orientacao": None,
            "orientacoes_testadas": resultados,
            "filamento": None,
            "mesa_mm": list(mesa),
            "angulo_limite": angulo_limite,
            "aprovada": False,
            "erro": (
                "Nenhuma orientacao cabe "
                "na impressora. "
                "Considere a segmentacao."
            )
        }

    validacao_final = verificar_fabricacao(
        modelo
    )

    filamento = estimar_filamento(
        modelo,
        densidade=densidade,
        diametro_filamento=diametro_filamento,
        preco_kg=preco_kg
    )

    volume_preservado = bool(
        np.isclose(
            modelo.volume,
            malha.volume,
            rtol=1e-6,
            atol=1e-6
        )
    )

    aprovada = bool(
        validacao_final["aprovada"]
        and melhor["cabe_na_impressora"]
        and volume_preservado
    )

    dados = {
        "validacao": validacao_final,

        "validacao_original": validacao_original,

        "melhor_orientacao": melhor,

        "orientacoes_testadas": resultados,

        "filamento": filamento,

        "mesa_mm": list(mesa),

        "angulo_limite": float(
            angulo_limite
        ),

        "volume_preservado": volume_preservado,

        "aprovada": aprovada,

        "finalidade": (
            "Prototipo academico experimental. "
            "Sem certificacao mecanica ou clinica."
        )
    }

    return modelo, dados


# ============================================================
# CONVERSAO DE OBJETOS NUMPY PARA JSON
# ============================================================

def converter_json(objeto):

    if isinstance(objeto, np.ndarray):

        return objeto.tolist()

    if isinstance(objeto, np.bool_):

        return bool(objeto)

    if isinstance(objeto, np.integer):

        return int(objeto)

    if isinstance(objeto, np.floating):

        return float(objeto)

    if isinstance(objeto, Path):

        return str(objeto)

    raise TypeError(
        "Objeto nao serializavel: "
        + str(type(objeto))
    )


# ============================================================
# EXPORTACAO PARA IMPRESSAO
# ============================================================

def exportar_para_impressao(
    malha,
    dados,
    nome="ortese",
    pasta="impressao"
):

    # Verifica o resultado da validacao.

    if not dados.get(
        "validacao", {}
    ).get("aprovada", False):

        raise ValueError(
            "Exportacao bloqueada: "
            "malha nao aprovada."
        )

    if not dados.get("aprovada", True):

        raise ValueError(
            "Exportacao bloqueada: "
            "preparacao nao aprovada."
        )

    if malha is None:

        raise ValueError(
            "Nenhuma malha disponivel."
        )

    # Verifica novamente a malha recebida.

    validacao_atual = verificar_fabricacao(
        malha
    )

    if not validacao_atual["aprovada"]:

        raise ValueError(
            "Exportacao bloqueada: "
            "a malha atual nao e valida."
        )

    mesa = dados.get("mesa_mm")

    if mesa is not None:

        if not cabe_na_impressora(
            malha,
            mesa=mesa,
            margem=dados.get("margem_mm", 0)
        ):

            raise ValueError(
                "A malha excede as dimensoes "
                "uteis da impressora."
            )

    # Cria a pasta de destino.

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    # Remove uma eventual extensao do nome.

    nome = Path(str(nome)).stem

    if not nome or nome in (".", ".."):

        raise ValueError(
            "Nome de arquivo invalido."
        )

    # Define explicitamente os arquivos.

    arquivo_stl = pasta / f"{nome}.stl"

    arquivo_json = pasta / f"{nome}_fabricacao.json"

    # Exporta a malha em formato STL.
    #
    # O formato e informado explicitamente
    # para evitar incompatibilidades do Trimesh
    # com caminhos do Windows e objetos Path.

    with open(arquivo_stl, "wb") as arquivo:

        malha.export(
            file_obj=arquivo,
            file_type="stl"
        )

    # Exporta os dados de fabricacao.

    with open(
        arquivo_json,
        "w",
        encoding="utf-8"
    ) as arquivo:

        json.dump(
            dados,
            arquivo,
            indent=4,
            ensure_ascii=False,
            default=converter_json
        )

    return (
        str(arquivo_stl),
        str(arquivo_json)
    )