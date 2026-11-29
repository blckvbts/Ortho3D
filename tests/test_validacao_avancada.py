import pytest
import trimesh

from modelos.validacao_anatomica import (
    verificar_autointersecoes,
    verificar_interferencia,
    validar_ortese
)


@pytest.mark.integration
def test_autointersecoes_cubo(cubo_valido):

    resultado = verificar_autointersecoes(
        cubo_valido
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert not resultado["autointersecoes"]

    assert resultado["arestas_manifold"]

    assert resultado["vertices_manifold"]

    assert resultado["orientavel"]


@pytest.mark.integration
def test_malhas_sem_colisao():

    metade_1 = trimesh.creation.box(
        extents=[20, 20, 20]
    )

    metade_2 = metade_1.copy()

    metade_2.apply_translation(
        [0, 30, 0]
    )

    resultado = verificar_interferencia(
        metade_1,
        metade_2
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert not resultado["interferencia"]


@pytest.mark.integration
def test_malhas_com_colisao():

    metade_1 = trimesh.creation.box(
        extents=[20, 20, 20]
    )

    metade_2 = metade_1.copy()

    metade_2.apply_translation(
        [0, 10, 0]
    )

    resultado = verificar_interferencia(
        metade_1,
        metade_2
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert resultado["interferencia"]


@pytest.mark.integration
def test_contencao():

    externa = trimesh.creation.box(
        extents=[40, 40, 40]
    )

    interna = trimesh.creation.box(
        extents=[10, 10, 10]
    )

    resultado = verificar_interferencia(
        externa,
        interna
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert resultado["interferencia"]


@pytest.mark.integration
def test_aprovacao_duas_malhas():

    metade_1 = trimesh.creation.box(
        extents=[20, 20, 20]
    )

    metade_2 = metade_1.copy()

    metade_2.apply_translation(
        [0, 30, 0]
    )

    resultado = validar_ortese(
        metade_1,
        metade_2
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert resultado["aprovada"], resultado


@pytest.mark.integration
def test_reprovacao_por_colisao():

    metade_1 = trimesh.creation.box(
        extents=[20, 20, 20]
    )

    metade_2 = metade_1.copy()

    metade_2.apply_translation(
        [0, 10, 0]
    )

    resultado = validar_ortese(
        metade_1,
        metade_2
    )

    assert resultado[
        "verificacao_completa"
    ], resultado

    assert not resultado["aprovada"]