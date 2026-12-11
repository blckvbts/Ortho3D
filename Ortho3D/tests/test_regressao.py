import pytest

from geometria.geometry import gerar_ortese

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)


@pytest.mark.regression
@pytest.mark.slow
def test_reprodutibilidade_tubular(
    parametros_tubular
):

    m1a, m2a, dados_a = gerar_ortese(
        **parametros_tubular
    )

    m1b, m2b, dados_b = gerar_ortese(
        **parametros_tubular
    )

    assert dados_a["volume"] == pytest.approx(
        dados_b["volume"],
        rel=1e-6
    )

    assert dados_a["economia"] == pytest.approx(
        dados_b["economia"],
        abs=1e-6
    )

    assert len(m1a.faces) == len(m1b.faces)
    assert len(m2a.faces) == len(m2b.faces)


@pytest.mark.regression
@pytest.mark.slow
def test_reprodutibilidade_radio(
    parametros_radio
):

    _, _, dados_a = gerar_modelo_voronoi(
        **parametros_radio
    )

    _, _, dados_b = gerar_modelo_voronoi(
        **parametros_radio
    )

    assert dados_a["volume"] == pytest.approx(
        dados_b["volume"],
        rel=1e-6
    )

    assert dados_a["economia"] == pytest.approx(
        dados_b["economia"],
        abs=1e-6
    )


@pytest.mark.regression
@pytest.mark.slow
def test_reprodutibilidade_cotovelo(
    parametros_cotovelo
):

    _, _, dados_a = gerar_modelo_voronoi(
        **parametros_cotovelo
    )

    _, _, dados_b = gerar_modelo_voronoi(
        **parametros_cotovelo
    )

    assert dados_a["volume"] == pytest.approx(
        dados_b["volume"],
        rel=1e-6
    )

    assert dados_a["economia"] == pytest.approx(
        dados_b["economia"],
        abs=1e-6
    )


@pytest.mark.regression
@pytest.mark.slow
def test_referencia_economia_tubular(
    parametros_tubular
):

    _, _, dados = gerar_ortese(
        **parametros_tubular
    )

    # Resultado historico do experimento T1.
    economia_referencia = 67.80

    assert dados["economia"] == pytest.approx(
        economia_referencia,
        abs=0.5
    )