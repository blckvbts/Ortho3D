import pytest
import numpy as np

from geometria.geometry import gerar_ortese

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from modelos.validacao_anatomica import (
    validar_ortese
)


@pytest.fixture
def gerar_modelo(
    parametros_tubular,
    parametros_radio,
    parametros_cotovelo
):

    def gerar(tipo):

        if tipo == "tubular":

            return gerar_ortese(
                **parametros_tubular
            )

        if tipo == "radio":

            return gerar_modelo_voronoi(
                **parametros_radio
            )

        if tipo == "cotovelo":

            return gerar_modelo_voronoi(
                **parametros_cotovelo
            )

        raise ValueError(
            f"Modelo desconhecido: {tipo}"
        )

    return gerar


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.parametrize(
    "tipo",
    ["tubular", "radio", "cotovelo"]
)
def test_modelo_completo(tipo, gerar_modelo):

    metade_1, metade_2, dados = gerar_modelo(
        tipo
    )

    assert dados["valida"], dados

    for malha in [metade_1, metade_2]:

        assert malha.is_watertight

        assert malha.is_winding_consistent

        assert malha.volume > 0

        assert np.all(
            np.isfinite(malha.vertices)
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
@pytest.mark.slow
@pytest.mark.parametrize(
    "tipo",
    ["radio", "cotovelo"]
)
def test_modelo_anatomico_fechamento(
    tipo,
    gerar_modelo
):

    metade_1, metade_2, dados = gerar_modelo(
        tipo
    )

    esperado = {
        "radio": 12,
        "cotovelo": 16
    }

    assert dados["quantidade_fendas"] == (
        esperado[tipo]
    )

    assert metade_1.is_watertight
    assert metade_2.is_watertight


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.parametrize(
    "tipo",
    ["tubular", "radio", "cotovelo"]
)
def test_volume_referencia(
    tipo,
    gerar_modelo
):

    _, _, dados = gerar_modelo(tipo)

    assert dados["volume"] > 0

    assert (
        dados["volume_solido"]
        > dados["volume"]
    )

    economia_esperada = 100 * (
        1 - dados["volume"]
        / dados["volume_solido"]
    )

    assert dados["economia"] == pytest.approx(
        economia_esperada,
        abs=0.01
    )