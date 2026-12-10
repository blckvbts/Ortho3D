import numpy as np
import trimesh

from geometria.validation import analisar_malha

try:

    import open3d as o3d

except ImportError:

    o3d = None


def converter_open3d(malha):

    if o3d is None:

        raise RuntimeError(
            "Open3D indisponivel."
        )

    modelo = o3d.geometry.TriangleMesh()

    modelo.vertices = (
        o3d.utility.Vector3dVector(
            np.asarray(
                malha.vertices,
                dtype=np.float64
            )
        )
    )

    modelo.triangles = (
        o3d.utility.Vector3iVector(
            np.asarray(
                malha.faces,
                dtype=np.int32
            )
        )
    )

    return modelo


def verificar_autointersecoes(malha):

    dados = {

        "verificacao_completa": False,

        "autointersecoes": None,

        "pares_intersectados": None,

        "arestas_manifold": None,

        "vertices_manifold": None,

        "orientavel": None,

        "erro": None
    }

    try:

        modelo = converter_open3d(
            malha
        )

        intersecoes = np.asarray(

            modelo.get_self_intersecting_triangles()
        )

        dados.update({

            "verificacao_completa": True,

            "autointersecoes": bool(
                len(intersecoes) > 0
            ),

            "pares_intersectados": int(
                len(intersecoes)
            ),

            "arestas_manifold": bool(

                modelo.is_edge_manifold(
                    allow_boundary_edges=False
                )
            ),

            "vertices_manifold": bool(

                modelo.is_vertex_manifold()
            ),

            "orientavel": bool(

                modelo.is_orientable()
            )
        })

    except Exception as erro:

        dados["erro"] = str(erro)

    return dados


def verificar_interferencia(
    metade_1,
    metade_2,
    testar_contencao=True
):

    dados = {

        "verificacao_completa": False,

        "colisao": None,

        "contencao": None,

        "interferencia": None,

        "distancia_minima_mm": None,

        "erro": None
    }

    try:

        gerenciador = (
            trimesh.collision.CollisionManager()
        )

        gerenciador.add_object(
            "metade_1",
            metade_1
        )

        colisao = bool(

            gerenciador.in_collision_single(
                metade_2
            )
        )

        dados["colisao"] = colisao

        if colisao:

            dados["interferencia"] = True

            dados["distancia_minima_mm"] = 0.0

            dados["verificacao_completa"] = True

            return dados

        distancia = float(

            gerenciador.min_distance_single(
                metade_2
            )
        )

        dados["distancia_minima_mm"] = (
            distancia
        )

        # Verifica tambem se uma metade
        # esta completamente dentro da outra

        if testar_contencao:

            if not (
                metade_1.is_volume
                and metade_2.is_volume
            ):

                raise ValueError(
                    "Volumes invalidos para "
                    "teste de contencao."
                )

            dentro_1 = metade_1.contains(

                metade_2.vertices[:1]
            )

            dentro_2 = metade_2.contains(

                metade_1.vertices[:1]
            )

            contencao = bool(

                np.any(dentro_1)

                or np.any(dentro_2)
            )

            dados["contencao"] = contencao

            dados["interferencia"] = contencao

            dados["verificacao_completa"] = True

        else:

            dados["interferencia"] = False

            dados["verificacao_completa"] = False

    except Exception as erro:

        dados["erro"] = str(erro)

    return dados


def validar_metade(malha):

    analise = analisar_malha(
        malha
    )

    avancada = verificar_autointersecoes(
        malha
    )

    aprovada = bool(

        analise["aprovada"]

        and avancada["verificacao_completa"]

        and avancada["autointersecoes"] is False

        and avancada["arestas_manifold"]

        and avancada["vertices_manifold"]

        and avancada["orientavel"]
    )

    return {

        "analise": analise,

        "validacao_avancada": avancada,

        "aprovada": aprovada
    }


def validar_ortese(
    metade_1,
    metade_2
):

    resultado_1 = validar_metade(
        metade_1
    )

    resultado_2 = validar_metade(
        metade_2
    )

    interferencia = verificar_interferencia(

        metade_1,

        metade_2
    )

    completa = bool(

        resultado_1[
            "validacao_avancada"
        ]["verificacao_completa"]

        and resultado_2[
            "validacao_avancada"
        ]["verificacao_completa"]

        and interferencia[
            "verificacao_completa"
        ]
    )

    aprovada = bool(

        completa

        and resultado_1["aprovada"]

        and resultado_2["aprovada"]

        and interferencia["interferencia"]
        is False
    )

    # Media ponderada da qualidade

    n1 = len(metade_1.faces)
    n2 = len(metade_2.faces)

    q1 = resultado_1[
        "analise"
    ]["qualidade_media"]

    q2 = resultado_2[
        "analise"
    ]["qualidade_media"]

    qualidade_media = (

        q1 * n1 + q2 * n2

    ) / (n1 + n2)

    return {

        "metade_1": resultado_1,

        "metade_2": resultado_2,

        "interferencia": interferencia,

        "qualidade_media": float(
            qualidade_media
        ),

        "verificacao_completa": completa,

        "aprovada": aprovada
    }