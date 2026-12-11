"""Planejamento conservador de conectores entre duas pecas segmentadas.

As sugestoes geometricas nao substituem a revisao das zonas de Voronoi,
fixacoes existentes e superficie anatomica interna. Quando essas malhas sao
fornecidas, os pontos proximos delas sao descartados. A aplicacao booleana
continua em fabricacao.conectores.
"""
from __future__ import annotations

import numpy as np
import trimesh

from geometria.validation import analisar_malha, verificar_dimensoes_impressora
from fabricacao.conectores import gerar_conectores_macho_femea


def _vetor3(valor, nome):
    vetor = np.asarray(valor, dtype=float)
    if vetor.shape != (3,) or not np.isfinite(vetor).all():
        raise ValueError(f"{nome} deve conter tres coordenadas finitas.")
    return vetor


def analisar_segmentos(segmentos, dimensoes_impressora=None, margem=0.0):
    """Executa a validacao geometrica completa de cada segmento de fabricacao."""
    resultados = []
    for item in segmentos:
        malha = item.get("impressao", item.get("original"))
        if not isinstance(malha, trimesh.Trimesh):
            raise TypeError(f"Segmento {item.get('id', '?')} sem malha Trimesh.")
        geometria = analisar_malha(malha)
        dimensoes = None
        if dimensoes_impressora is not None:
            dimensoes = verificar_dimensoes_impressora(
                malha, dimensoes_impressora, margem
            )
        # Uma verificacao opcional que nao foi executada (None) nao pode
        # ser tratada como aprovada para liberacao de fabricacao.
        aprovado = bool(
            geometria.get("aprovada", False)
            and geometria.get("autointersecoes") is False
        )
        if dimensoes is not None:
            aprovado = aprovado and dimensoes["compativel"]
        resultados.append({
            "id": item.get("id", ""),
            "geometria": geometria,
            "impressora": dimensoes,
            "aprovado": aprovado,
        })
    return {
        "segmentos": resultados,
        "quantidade": len(resultados),
        "aprovados": sum(r["aprovado"] for r in resultados),
        "aprovacao_global": bool(resultados) and all(r["aprovado"] for r in resultados),
    }


def _base_plano(normal):
    eixo = np.array([1.0, 0.0, 0.0])
    if abs(float(np.dot(eixo, normal))) > 0.9:
        eixo = np.array([0.0, 1.0, 0.0])
    u = np.cross(normal, eixo)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    return u, v


def _distancia_minima(ponto, malha):
    try:
        _, distancia, _ = trimesh.proximity.closest_point(malha, [ponto])
        return float(distancia[0])
    except Exception as exc:
        raise RuntimeError(
            "A verificacao de zonas de exclusao requer rtree e suporte de proximidade."
        ) from exc


def sugerir_posicoes_conectores(
    segmento_macho,
    segmento_femea,
    origem_corte,
    normal_corte,
    diametro=6.0,
    comprimento=8.0,
    embutimento=1.0,
    quantidade=2,
    margem_borda=2.0,
    zonas_exclusao=None,
    folga_exclusao=2.0,
    amostras_anel=12,
):
    """Sugere pontos no plano de corte e rejeita pontos sem apoio ou em exclusoes.

    A ordem esperada e: segmento_macho no lado negativo da normal e
    segmento_femea no lado positivo. O teste de apoio usa pontos internos nos
    dois volumes; sem backend de consulta espacial a funcao falha de modo
    explicito, em vez de aceitar pontos sem verificacao.
    """
    origem = _vetor3(origem_corte, "origem_corte")
    normal = _vetor3(normal_corte, "normal_corte")
    norma = np.linalg.norm(normal)
    if norma <= 1e-12:
        raise ValueError("normal_corte nao pode ser nula.")
    normal /= norma
    if diametro <= 0 or comprimento <= 0 or embutimento <= 0 or quantidade < 1:
        raise ValueError("Dimensoes ou quantidade de conectores invalidas.")
    if margem_borda < 0 or folga_exclusao < 0:
        raise ValueError("Margens nao podem ser negativas.")

    macho = segmento_macho
    femea = segmento_femea
    if not isinstance(macho, trimesh.Trimesh) or not isinstance(femea, trimesh.Trimesh):
        raise TypeError("Os segmentos devem ser malhas Trimesh.")
    u, v = _base_plano(normal)
    raio = diametro / 2.0

    # Projeta vertices de ambas as pecas no plano para delimitar a regiao comum.
    projetados = []
    for malha in (macho, femea):
        delta = np.asarray(malha.vertices) - origem
        projetados.append(np.column_stack((delta @ u, delta @ v)))
    minimo = np.maximum(projetados[0].min(axis=0), projetados[1].min(axis=0)) + raio + margem_borda
    maximo = np.minimum(projetados[0].max(axis=0), projetados[1].max(axis=0)) - raio - margem_borda
    if np.any(maximo <= minimo):
        return {"sugestoes": [], "motivo": "Nao ha area comum suficiente no plano de corte.", "verificacao_exclusoes": bool(zonas_exclusao)}

    # Grade ordenada do centro para as bordas; evita escolher pontos extremos primeiro.
    eixo_u = np.linspace(minimo[0], maximo[0], max(3, int(np.ceil(np.sqrt(quantidade) * 3))))
    eixo_v = np.linspace(minimo[1], maximo[1], max(3, int(np.ceil(np.sqrt(quantidade) * 3))))
    centro = (minimo + maximo) / 2.0
    candidatos = sorted(
        (np.array([a, b]) for a in eixo_u for b in eixo_v),
        key=lambda p: float(np.linalg.norm(p - centro)),
    )
    angulos = np.linspace(0, 2 * np.pi, int(amostras_anel), endpoint=False)
    aceitos = []
    profundidade = max(0.5, min(embutimento, comprimento / 3.0))

    for uv in candidatos:
        ponto = origem + u * uv[0] + v * uv[1]
        # O anel de apoio precisa estar dentro do corpo de cada metade.
        anel = [
            ponto - normal * profundidade + raio * (np.cos(a) * u + np.sin(a) * v)
            for a in angulos
        ]
        anel_f = [
            ponto + normal * profundidade + raio * (np.cos(a) * u + np.sin(a) * v)
            for a in angulos
        ]
        try:
            if not np.all(macho.contains(np.asarray(anel))):
                continue
            if not np.all(femea.contains(np.asarray(anel_f))):
                continue
        except Exception as exc:
            raise RuntimeError(
                "Nao foi possivel verificar o apoio interno dos conectores. "
                "Instale rtree e tente novamente."
            ) from exc

        bloqueado = False
        for zona in (zonas_exclusao or []):
            if not isinstance(zona, trimesh.Trimesh):
                raise TypeError("Cada zona de exclusao deve ser uma malha Trimesh.")
            if _distancia_minima(ponto, zona) < raio + folga_exclusao:
                bloqueado = True
                break
        if not bloqueado:
            aceitos.append(ponto.tolist())
        if len(aceitos) >= quantidade:
            break

    return {
        "sugestoes": aceitos,
        "motivo": None if aceitos else "Nenhum ponto passou pelos testes de apoio e exclusao.",
        "verificacao_exclusoes": bool(zonas_exclusao),
        "aviso": (
            "Sem malhas de Voronoi/superficie anatomica fornecidas, essas zonas nao foram verificadas."
            if not zonas_exclusao else "As malhas de exclusao fornecidas foram consideradas."
        ),
    }


def aplicar_conectores(segmento_macho, segmento_femea, origem_corte,
                        normal_corte, posicoes, **parametros):
    """Aplica conectores e valida os dois solidos resultantes."""
    macho, femea, relatorio = gerar_conectores_macho_femea(
        segmento_macho, segmento_femea, origem_corte, normal_corte,
        posicoes, **parametros
    )
    validacoes = {
        "macho": analisar_malha(macho),
        "femea": analisar_malha(femea),
    }
    relatorio["validacao_final"] = validacoes
    relatorio["aprovado_geometricamente"] = bool(
        validacoes["macho"].get("aprovada", False)
        and validacoes["femea"].get("aprovada", False)
        and validacoes["macho"].get("autointersecoes") is False
        and validacoes["femea"].get("autointersecoes") is False
    )
    return macho, femea, relatorio
