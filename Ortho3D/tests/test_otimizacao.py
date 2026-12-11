import numpy as np
import pytest
import trimesh

from fabricacao.otimizacao_unificada import (
    otimizar_modelo,
    otimizar_rapido,
    posicionar_malha,
    validar_configuracao,
    gerar_rotacoes_rapidas
)


@pytest.fixture
def modelo_referencia():

    return trimesh.creation.box(
        extents=[40, 60, 180]
    )


@pytest.fixture(scope="module")
def comparacao():

    malha = trimesh.creation.box(
        extents=[40, 60, 180]
    )

    resultados = {}

    for metodo in (
        "original",
        "rapido",
        "avancado"
    ):

        resultados[metodo] = otimizar_modelo(
            malha,
            metodo=metodo,
            passo_global=30
        )

    return resultados


@pytest.mark.unit
def test_quantidade_rotacoes():

    rotacoes = gerar_rotacoes_rapidas()

    assert len(rotacoes) == 6


@pytest.mark.unit
def test_posicionamento(modelo_referencia):

    modelo = posicionar_malha(
        modelo_referencia
    )

    assert np.allclose(
        modelo.bounds[0],
        [0, 0, 0]
    )


@pytest.mark.unit
def test_preservar_modelo_original(
    modelo_referencia
):

    vertices = (
        modelo_referencia.vertices.copy()
    )

    posicionar_malha(
        modelo_referencia
    )

    assert np.array_equal(
        modelo_referencia.vertices,
        vertices
    )


@pytest.mark.unit
def test_mesa_invalida():

    with pytest.raises(ValueError):

        validar_configuracao(
            mesa=(0, 220, 250),
            margem=2,
            angulo_limite=45,
            peso_suporte=0.8
        )


@pytest.mark.unit
def test_margem_invalida():

    with pytest.raises(ValueError):

        validar_configuracao(
            mesa=(220, 220, 250),
            margem=-1,
            angulo_limite=45,
            peso_suporte=0.8
        )


@pytest.mark.unit
def test_peso_invalido():

    with pytest.raises(ValueError):

        validar_configuracao(
            mesa=(220, 220, 250),
            margem=2,
            angulo_limite=45,
            peso_suporte=1.5
        )


@pytest.mark.unit
def test_metodo_invalido(
    modelo_referencia
):

    with pytest.raises(ValueError):

        otimizar_modelo(
            modelo_referencia,
            metodo="inexistente"
        )


@pytest.mark.integration
def test_mesa_insuficiente(
    modelo_referencia
):

    modelo, dados = otimizar_modelo(
        modelo_referencia,
        metodo="rapido",
        mesa=(10, 10, 10)
    )

    assert modelo is None

    assert not dados[
        "encontrou_orientacao"
    ]

    assert not dados["aprovada"]


@pytest.mark.integration
def test_rapido_seis_orientacoes(
    modelo_referencia
):

    modelo, dados, resultados = otimizar_rapido(
        modelo_referencia,
        mesa=(220, 220, 250),
        margem=2,
        angulo_limite=45,
        peso_suporte=0.8
    )

    assert len(resultados) == 6

    assert modelo is not None

    assert dados[
        "cabe_na_impressora"
    ]


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.parametrize(
    "metodo",
    ["original", "rapido", "avancado"]
)
def test_volume_preservado(
    comparacao,
    metodo
):

    modelo, dados = comparacao[metodo]

    assert modelo is not None

    assert dados["volume_preservado"]

    assert modelo.volume == pytest.approx(
        40 * 60 * 180,
        rel=1e-6
    )


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.parametrize(
    "metodo",
    ["original", "rapido", "avancado"]
)
def test_aprovacao_fabricacao(
    comparacao,
    metodo
):

    modelo, dados = comparacao[metodo]

    assert modelo is not None

    assert dados["aprovada"], dados


@pytest.mark.integration
@pytest.mark.slow
def test_rapido_nao_piora_original(
    comparacao
):

    _, original = comparacao["original"]

    _, rapido = comparacao["rapido"]

    custo_original = original[
        "melhor_orientacao"
    ]["custo"]

    custo_rapido = rapido[
        "melhor_orientacao"
    ]["custo"]

    assert custo_rapido <= (
        custo_original + 1e-8
    )


@pytest.mark.integration
@pytest.mark.slow
def test_avancado_nao_piora_rapido(
    comparacao
):

    _, rapido = comparacao["rapido"]

    _, avancado = comparacao["avancado"]

    custo_rapido = rapido[
        "melhor_orientacao"
    ]["custo"]

    custo_avancado = avancado[
        "melhor_orientacao"
    ]["custo"]

    assert custo_avancado <= (
        custo_rapido + 1e-8
    )