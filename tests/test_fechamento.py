import pytest

from shapely.geometry import box

from modelos.fechamento import (
    adicionar_fechamento,
    calcular_posicoes
)


@pytest.fixture
def estrutura_base():

    return box(
        0,
        0,
        110,
        230
    )


@pytest.fixture
def parametros_fechamento():

    return {
        "largura": 110,
        "comprimento": 230,
        "quantidade": 3,
        "largura_regiao": 12,
        "altura_regiao": 24,
        "largura_fenda": 4,
        "altura_fenda": 16,
        "raio": 1,
        "reforco_minimo": 2
    }


@pytest.mark.unit
def test_posicoes_fixacoes():

    posicoes = calcular_posicoes(
        comprimento=230,
        quantidade=3
    )

    assert len(posicoes) == 3

    assert posicoes[0] == pytest.approx(46)
    assert posicoes[1] == pytest.approx(115)
    assert posicoes[2] == pytest.approx(184)


@pytest.mark.unit
def test_quantidade_fendas(
    estrutura_base,
    parametros_fechamento
):

    estrutura, dados = adicionar_fechamento(
        estrutura_base,
        **parametros_fechamento
    )

    assert dados["quantidade_fendas"] == 6

    assert estrutura.is_valid


@pytest.mark.unit
def test_reducao_area(
    estrutura_base,
    parametros_fechamento
):

    estrutura, dados = adicionar_fechamento(
        estrutura_base,
        **parametros_fechamento
    )

    assert estrutura.area < estrutura_base.area

    assert dados["area_removida"] > 0

    assert (
        estrutura_base.area - estrutura.area
    ) == pytest.approx(
        dados["area_removida"],
        abs=1e-6
    )


@pytest.mark.unit
def test_fenda_maior_que_regiao(
    estrutura_base,
    parametros_fechamento
):

    parametros_fechamento["largura_fenda"] = 20

    with pytest.raises(ValueError):

        adicionar_fechamento(
            estrutura_base,
            **parametros_fechamento
        )


@pytest.mark.unit
def test_reforco_insuficiente(
    estrutura_base,
    parametros_fechamento
):

    parametros_fechamento["largura_regiao"] = 5

    with pytest.raises(ValueError):

        adicionar_fechamento(
            estrutura_base,
            **parametros_fechamento
        )


@pytest.mark.unit
@pytest.mark.parametrize(
    "quantidade",
    [1, 2, 3, 4]
)
def test_variacao_quantidade(
    estrutura_base,
    parametros_fechamento,
    quantidade
):

    parametros_fechamento["quantidade"] = quantidade

    estrutura, dados = adicionar_fechamento(
        estrutura_base,
        **parametros_fechamento
    )

    assert estrutura.is_valid

    assert dados["quantidade_fendas"] == (
        quantidade * 2
    )