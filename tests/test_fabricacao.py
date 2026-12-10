import numpy as np
import pytest
import trimesh

from fabricacao.preparacao import (
    verificar_fabricacao,
    posicionar_na_mesa,
    analisar_suportes,
    estimar_filamento,
    otimizar_orientacao,
    preparar_impressao
)


@pytest.fixture
def modelo_fabricacao():

    return trimesh.creation.box(
        extents=[40, 60, 180]
    )


@pytest.mark.integration
def test_validacao_fabricacao(cubo_valido):

    resultado = verificar_fabricacao(
        cubo_valido
    )

    assert resultado["malha_fechada"]

    assert resultado["volume_valido"]

    assert resultado["verificacao_completa"]

    assert not resultado["autointersecoes"]

    assert resultado["aprovada"], resultado


@pytest.mark.integration
def test_reprovar_malha_aberta(malha_aberta):

    resultado = verificar_fabricacao(
        malha_aberta
    )

    assert not resultado["aprovada"]


@pytest.mark.unit
def test_posicionamento_mesa(
    modelo_fabricacao
):

    modelo = posicionar_na_mesa(
        modelo_fabricacao.copy()
    )

    assert modelo.bounds[0][2] == pytest.approx(
        0,
        abs=1e-6
    )


@pytest.mark.unit
def test_volume_apos_posicionamento(
    modelo_fabricacao
):

    volume_original = modelo_fabricacao.volume

    modelo = posicionar_na_mesa(
        modelo_fabricacao.copy()
    )

    assert modelo.volume == pytest.approx(
        volume_original,
        rel=1e-6
    )


@pytest.mark.unit
def test_analise_suportes(cubo_valido):

    modelo = posicionar_na_mesa(
        cubo_valido.copy()
    )

    resultado = analisar_suportes(
        modelo,
        angulo_limite=45
    )

    assert 0 <= resultado["percentual_critico"] <= 100

    assert resultado["area_critica_mm2"] >= 0

    assert len(resultado["mascara"]) == len(
        modelo.faces
    )


@pytest.mark.unit
def test_cubo_sem_suportes(cubo_valido):

    modelo = posicionar_na_mesa(
        cubo_valido.copy()
    )

    resultado = analisar_suportes(
        modelo,
        angulo_limite=45
    )

    assert resultado["percentual_critico"] == (
        pytest.approx(0, abs=1e-6)
    )


@pytest.mark.unit
def test_volume_filamento(cubo_valido):

    resultado = estimar_filamento(
        cubo_valido,
        densidade=1.24
    )

    assert resultado["volume_cm3"] == (
        pytest.approx(8.0)
    )


@pytest.mark.unit
def test_massa_filamento(cubo_valido):

    resultado = estimar_filamento(
        cubo_valido,
        densidade=1.24
    )

    assert resultado["massa_g"] == (
        pytest.approx(9.92)
    )


@pytest.mark.unit
def test_comprimento_filamento(cubo_valido):

    resultado = estimar_filamento(
        cubo_valido,
        diametro_filamento=1.75
    )

    area = np.pi * (1.75 / 2) ** 2

    comprimento_esperado = (
        8000 / area / 1000
    )

    assert resultado[
        "comprimento_filamento_m"
    ] == pytest.approx(
        comprimento_esperado,
        rel=1e-6
    )


@pytest.mark.unit
def test_custo_filamento(cubo_valido):

    resultado = estimar_filamento(
        cubo_valido,
        densidade=1.24,
        preco_kg=100
    )

    assert resultado["custo_estimado"] == (
        pytest.approx(0.992)
    )


@pytest.mark.integration
def test_otimizacao_basica(
    modelo_fabricacao
):

    modelo, melhor, resultados = (
        otimizar_orientacao(
            modelo_fabricacao,
            mesa=(220, 220, 250),
            angulo_limite=45
        )
    )

    assert modelo is not None

    assert len(resultados) == 6

    assert modelo.volume == pytest.approx(
        modelo_fabricacao.volume,
        rel=1e-6
    )

    assert np.all(
        modelo.extents
        <= np.array([220, 220, 250]) + 1e-6
    )


@pytest.mark.integration
@pytest.mark.slow
def test_preparacao_completa(
    modelo_fabricacao
):

    modelo, dados = preparar_impressao(
        modelo_fabricacao
    )

    assert modelo is not None

    assert dados["validacao"]["aprovada"]

    assert modelo.is_watertight

    assert modelo.volume == pytest.approx(
        modelo_fabricacao.volume,
        rel=1e-6
    )