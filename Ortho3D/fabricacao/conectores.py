"""Conectores macho/femea para uniao de segmentos de malhas 3D.

Este modulo e intencionalmente independente de modelos.fechamento: os
conectores aqui unem pecas produzidas pela segmentacao, nao as duas metades
anatomicas da ortese.

As operacoes booleanas exigem um backend compativel com Trimesh (recomenda-se
manifold3d). A funcao nao altera as malhas recebidas: trabalha em copias e
so retorna o resultado depois de validar os solidos.
"""

from __future__ import annotations

import numpy as np
import trimesh


def _vetor_3d(valor, nome):
    vetor = np.asarray(valor, dtype=float)
    if vetor.shape != (3,) or not np.all(np.isfinite(vetor)):
        raise ValueError(f"{nome} deve conter tres valores finitos.")
    return vetor


def _transformacao_eixo(normal):
    """Matriz que alinha o eixo Z local ao vetor normal informado."""
    direcao = normal / np.linalg.norm(normal)
    matriz = trimesh.geometry.align_vectors([0.0, 0.0, 1.0], direcao)
    if matriz is None:
        matriz = np.eye(4)
    return matriz


def _cilindro_em(posicao, normal, raio, comprimento, resolucao):
    cilindro = trimesh.creation.cylinder(
        radius=float(raio), height=float(comprimento), sections=int(resolucao)
    )
    matriz = _transformacao_eixo(normal)
    matriz[:3, 3] = np.asarray(posicao, dtype=float)
    cilindro.apply_transform(matriz)
    return cilindro


def _boolean(operation, meshes, engine):
    try:
        if operation == "union":
            return trimesh.boolean.union(meshes, engine=engine)
        return trimesh.boolean.difference(meshes, engine=engine)
    except Exception as exc:
        raise RuntimeError(
            "Nao foi possivel executar a operacao booleana. "
            "Instale/configure um backend, por exemplo manifold3d, e tente novamente."
        ) from exc


def _validar_solido(malha, nome):
    if not isinstance(malha, trimesh.Trimesh) or len(malha.faces) == 0:
        raise ValueError(f"{nome} nao e uma malha valida.")
    if not np.isfinite(malha.vertices).all():
        raise ValueError(f"{nome} possui coordenadas nao finitas.")
    if not malha.is_watertight or not malha.is_winding_consistent or not malha.is_volume:
        raise ValueError(f"{nome} deixou de ser um solido fechado e orientado.")


def calcular_variacao_volume(volume_antes, volume_depois):
    """Retorna variacao absoluta e percentual do volume (unidades da malha)."""
    antes = float(volume_antes)
    depois = float(volume_depois)
    if not np.isfinite([antes, depois]).all() or antes <= 0:
        raise ValueError("Volumes devem ser finitos e o volume inicial positivo.")
    diferenca = depois - antes
    return {
        "volume_antes_mm3": antes,
        "volume_depois_mm3": depois,
        "variacao_mm3": float(diferenca),
        "variacao_percentual": float(100.0 * diferenca / antes),
    }


def gerar_conectores_macho_femea(
    segmento_macho,
    segmento_femea,
    origem_corte,
    normal_corte,
    posicoes,
    diametro=6.0,
    comprimento=8.0,
    tolerancia=0.25,
    embutimento=1.0,
    resolucao=32,
    engine="manifold",
):
    """Aplica pinos no segmento macho e cavidades correspondentes no femea.

    Parameters are in millimetres. ``posicoes`` is a sequence of 3D points on
    the cut plane. The normal points from the male part toward the female part.
    Positions must be selected on a sufficiently thick, unobstructed region;
    the final boolean solids are validated, but anatomy/Voronoi/legacy-fastener
    keep-out zones must be checked by the caller before accepting the result.
    """
    macho = segmento_macho.copy()
    femea = segmento_femea.copy()
    _validar_solido(macho, "Segmento macho original")
    _validar_solido(femea, "Segmento femea original")

    origem = _vetor_3d(origem_corte, "origem_corte")
    normal = _vetor_3d(normal_corte, "normal_corte")
    norma = np.linalg.norm(normal)
    if norma <= 1e-12:
        raise ValueError("normal_corte nao pode ser nula.")
    normal /= norma

    valores = np.asarray([diametro, comprimento, tolerancia, embutimento], dtype=float)
    if not np.isfinite(valores).all() or diametro <= 0 or comprimento <= 0 or tolerancia < 0 or embutimento <= 0:
        raise ValueError("Dimensoes do conector ou tolerancia invalidas.")
    if int(resolucao) < 12:
        raise ValueError("A resolucao do cilindro deve ser de pelo menos 12 secoes.")
    pontos = np.asarray(posicoes, dtype=float)
    if pontos.ndim != 2 or pontos.shape[1] != 3 or len(pontos) == 0 or not np.isfinite(pontos).all():
        raise ValueError("Informe uma ou mais posicoes 3D finitas no plano de corte.")
    distancias = np.abs((pontos - origem) @ normal)
    if np.any(distancias > max(0.1, tolerancia)):
        raise ValueError("Todas as posicoes dos conectores devem estar no plano de corte.")

    raio_macho = float(diametro) / 2.0
    raio_femea = raio_macho + float(tolerancia)
    pinos = []
    cavidades = []
    for ponto in pontos:
        # O pino comeca dentro do macho e avanca para o lado femea.
        centro_pino = ponto + normal * ((float(comprimento) - float(embutimento)) / 2.0)
        pinos.append(_cilindro_em(centro_pino, normal, raio_macho, comprimento + embutimento, resolucao))
        # A cavidade recebe a folga dimensional e parte exatamente do plano.
        centro_cavidade = ponto + normal * (float(comprimento) / 2.0)
        cavidades.append(_cilindro_em(centro_cavidade, normal, raio_femea, comprimento, resolucao))

    volume_antes = float(macho.volume + femea.volume)
    macho_final = _boolean("union", [macho] + pinos, engine)
    femea_final = _boolean("difference", [femea] + cavidades, engine)
    if isinstance(macho_final, (list, tuple)):
        macho_final = trimesh.util.concatenate(macho_final)
    if isinstance(femea_final, (list, tuple)):
        femea_final = trimesh.util.concatenate(femea_final)
    _validar_solido(macho_final, "Segmento macho com conectores")
    _validar_solido(femea_final, "Segmento femea com alojamentos")

    volume_depois = float(macho_final.volume + femea_final.volume)
    variacao = calcular_variacao_volume(volume_antes, volume_depois)
    relatorio = {
        "tipo": "macho_femea_cilindrico",
        "quantidade_conectores": int(len(pontos)),
        "diametro_macho_mm": float(diametro),
        "diametro_femea_mm": float(diametro + 2 * tolerancia),
        "comprimento_mm": float(comprimento),
        "tolerancia_radial_mm": float(tolerancia),
        "observacao": (
            "Verifique as zonas de Voronoi, fixacoes originais e superficie interna "
            "anatômica antes de aprovar a geometria para fabricacao."
        ),
        **variacao,
    }
    return macho_final, femea_final, relatorio
