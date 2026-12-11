import numpy as np
import pytest

from geometria.validation import (
    qualidade_triangulos,
    analisar_arestas,
    contar_faces_degeneradas,
    contar_vertices_duplicados,
    analisar_malha
)


@pytest.mark.unit
def test_qualidade_triangulo_equilatero(
    triangulo_equilatero
):

    qualidade = qualidade_triangulos(
        triangulo_equilatero
    )

    assert len(qualidade) == 1

    assert qualidade[0] == pytest.approx(
        1.0,
        abs=1e-6
    )


@pytest.mark.unit
def test_qualidade_triangulo_degenerado(
    triangulo_degenerado
):

    qualidade = qualidade_triangulos(
        triangulo_degenerado
    )

    assert qualidade[0] == pytest.approx(
        0.0,
        abs=1e-6
    )


@pytest.mark.unit
def test_identificar_face_degenerada(
    triangulo_degenerado
):

    quantidade = contar_faces_degeneradas(
        triangulo_degenerado
    )

    assert quantidade == 1


@pytest.mark.unit
def test_vertices_duplicados(cubo_valido):

    quantidade = contar_vertices_duplicados(
        cubo_valido
    )

    assert quantidade == 0


@pytest.mark.unit
def test_arestas_cubo(cubo_valido):

    resultado = analisar_arestas(
        cubo_valido
    )

    assert resultado["arestas_abertas"] == 0

    assert resultado[
        "arestas_nao_manifold"
    ] == 0


@pytest.mark.unit
def test_arestas_malha_aberta(malha_aberta):

    resultado = analisar_arestas(
        malha_aberta
    )

    assert resultado["arestas_abertas"] > 0


@pytest.mark.unit
def test_volume_cubo(cubo_valido):

    assert cubo_valido.volume == pytest.approx(
        8000.0,
        abs=1e-6
    )


@pytest.mark.unit
def test_validacao_cubo(cubo_valido):

    resultado = analisar_malha(
        cubo_valido
    )

    assert resultado["malha_fechada"]
    assert resultado["volume_valido"]
    assert resultado["orientacao_consistente"]
    assert resultado["componentes"] == 1
    assert resultado["faces_degeneradas"] == 0
    assert resultado["aprovada"]


@pytest.mark.unit
def test_reprovar_malha_aberta(malha_aberta):

    resultado = analisar_malha(
        malha_aberta
    )

    assert not resultado["malha_fechada"]
    assert not resultado["aprovada"]


@pytest.mark.unit
def test_limites_qualidade(cubo_valido):

    qualidade = qualidade_triangulos(
        cubo_valido
    )

    assert np.all(np.isfinite(qualidade))
    assert np.all(qualidade >= 0)
    assert np.all(qualidade <= 1)


@pytest.mark.unit
def test_normais_cubo(cubo_valido):

    normais = cubo_valido.face_normals

    comprimentos = np.linalg.norm(
        normais,
        axis=1
    )

    assert np.allclose(
        comprimentos,
        1.0
    )


@pytest.mark.unit
def test_orientacao_invertida(cubo_valido):

    malha = cubo_valido.copy()

    malha.invert()

    resultado = analisar_malha(malha)

    assert not resultado["volume_valido"]
    assert not resultado["aprovada"]