import pytest

from shapely.geometry import box

from modelos.voronoi_anatomico import (
    gerar_voronoi_anatomico,
    criar_regioes_fixacao
)


@pytest.fixture
def parametros_voronoi():

    return {
        "largura": 110,
        "comprimento": 230,
        "n_pontos": 35,
        "parede": 3,
        "margem": 6,
        "semente": 42,
        "reservar_fixacoes": True,
        "quantidade_fixacoes": 3
    }


@pytest.mark.unit
def test_estrutura_valida(parametros_voronoi):

    estrutura, dados = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    assert estrutura.is_valid
    assert not estrutura.is_empty
    assert estrutura.geom_type == "Polygon"

    assert dados["n_aberturas"] > 0


@pytest.mark.unit
def test_reducao_area(parametros_voronoi):

    estrutura, dados = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    assert estrutura.area > 0

    assert estrutura.area < 110 * 230

    assert dados["area_material"] < dados["area_base"]


@pytest.mark.unit
def test_preservacao_bordas(parametros_voronoi):

    estrutura, _ = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    externo = box(0, 0, 110, 230)

    interno = box(6, 6, 104, 224)

    borda = externo.difference(interno)

    area_perdida = borda.difference(
        estrutura
    ).area

    assert area_perdida < 1e-6


@pytest.mark.unit
def test_preservacao_fixacoes(parametros_voronoi):

    estrutura, _ = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    regioes = criar_regioes_fixacao(
        largura=110,
        comprimento=230,
        quantidade=3,
        largura_regiao=12,
        altura_regiao=24
    )

    area_perdida = regioes.difference(
        estrutura
    ).area

    assert area_perdida < 1e-6


@pytest.mark.regression
def test_mesma_semente(parametros_voronoi):

    estrutura_1, dados_1 = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    estrutura_2, dados_2 = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    diferenca = estrutura_1.symmetric_difference(
        estrutura_2
    ).area

    assert diferenca < 1e-6

    assert (
        dados_1["n_aberturas"]
        == dados_2["n_aberturas"]
    )


@pytest.mark.unit
def test_sementes_diferentes(parametros_voronoi):

    estrutura_1, _ = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    parametros_voronoi["semente"] = 142

    estrutura_2, _ = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    diferenca = estrutura_1.symmetric_difference(
        estrutura_2
    ).area

    assert diferenca > 1e-6


@pytest.mark.unit
@pytest.mark.parametrize(
    "pontos",
    [20, 35, 50, 70]
)
def test_quantidade_pontos(
    parametros_voronoi,
    pontos
):

    parametros_voronoi["n_pontos"] = pontos

    estrutura, dados = gerar_voronoi_anatomico(
        **parametros_voronoi
    )

    assert estrutura.is_valid
    assert dados["n_aberturas"] > 0