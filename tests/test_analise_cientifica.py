import numpy as np
import pandas as pd
import pytest

from cientifico.analise_cientifica import (
    calcular_estatisticas,
    validar_resultados,
    calcular_taxas,
    gerar_resumo_estatistico,
    comparar_referencia,
    exportar_analise
)


@pytest.fixture
def tabela_experimental():

    return pd.DataFrame({
        "tipo": [
            "radio",
            "radio",
            "radio",
            "radio"
        ],
        "configuracao": [
            "base",
            "base",
            "base",
            "base"
        ],
        "semente": [
            42, 142, 242, 342
        ],
        "status": [
            "APROVADA",
            "APROVADA",
            "REPROVADA",
            "INCOMPLETA"
        ],
        "economia": [
            60, 70, 95, np.nan
        ],
        "massa": [
            30, 25, 10, np.nan
        ],
        "qualidade_media": [
            0.75, 0.80, 0.40, np.nan
        ],
        "tempo_total": [
            1.0, 1.2, 0.8, 1.1
        ]
    })


@pytest.mark.unit
def test_media():

    dados = calcular_estatisticas(
        [10, 20, 30]
    )

    assert dados["media"] == pytest.approx(
        20
    )


@pytest.mark.unit
def test_variancia():

    dados = calcular_estatisticas(
        [10, 20, 30]
    )

    assert dados["variancia"] == pytest.approx(
        100
    )


@pytest.mark.unit
def test_desvio_padrao():

    dados = calcular_estatisticas(
        [10, 20, 30]
    )

    assert dados["desvio_padrao"] == (
        pytest.approx(10)
    )


@pytest.mark.unit
def test_coeficiente_variacao():

    dados = calcular_estatisticas(
        [10, 20, 30]
    )

    assert dados["cv_percentual"] == (
        pytest.approx(50)
    )


@pytest.mark.unit
def test_amostra_unitaria():

    dados = calcular_estatisticas(
        [10]
    )

    assert dados["media"] == 10

    assert np.isnan(
        dados["desvio_padrao"]
    )


@pytest.mark.unit
def test_amostra_vazia():

    dados = calcular_estatisticas(
        []
    )

    assert dados["n"] == 0

    assert np.isnan(
        dados["media"]
    )


@pytest.mark.unit
def test_validar_tabela(
    tabela_experimental
):

    resultado = validar_resultados(
        tabela_experimental
    )

    assert len(resultado) == 4


@pytest.mark.unit
def test_taxa_aprovacao(
    tabela_experimental
):

    taxas = calcular_taxas(
        tabela_experimental
    )

    assert taxas.iloc[0][
        "taxa_aprovacao"
    ] == pytest.approx(50)


@pytest.mark.unit
def test_excluir_reprovadas(
    tabela_experimental
):

    resumo = gerar_resumo_estatistico(
        tabela_experimental
    )

    economia = resumo[
        resumo["metrica"] == "economia"
    ].iloc[0]

    assert economia["n"] == 2

    assert economia["media"] == (
        pytest.approx(65)
    )


@pytest.mark.unit
def test_detectar_duplicatas(
    tabela_experimental
):

    tabela = pd.concat([
        tabela_experimental,
        tabela_experimental
    ])

    with pytest.raises(ValueError):

        validar_resultados(
            tabela
        )


@pytest.mark.unit
def test_status_invalido(
    tabela_experimental
):

    tabela_experimental.loc[
        0, "status"
    ] = "DESCONHECIDO"

    with pytest.raises(ValueError):

        validar_resultados(
            tabela_experimental
        )


@pytest.mark.unit
def test_economia_invalida(
    tabela_experimental
):

    tabela_experimental.loc[
        0, "economia"
    ] = 150

    with pytest.raises(ValueError):

        validar_resultados(
            tabela_experimental
        )


@pytest.mark.unit
def test_comparacao_referencia(
    tabela_experimental
):

    alternativa = tabela_experimental.copy()

    alternativa["configuracao"] = "alternativa"

    alternativa["economia"] = (
        alternativa["economia"] + 5
    )

    tabela = pd.concat([
        tabela_experimental,
        alternativa
    ])

    comparacoes = comparar_referencia(
        tabela,
        {"radio": "base"}
    )

    economia = comparacoes[
        comparacoes["metrica"] == "economia"
    ].iloc[0]

    assert economia["n_pares"] == 2

    assert economia[
        "diferenca_absoluta"
    ] == pytest.approx(5)


@pytest.mark.integration
def test_exportacao_cientifica(
    tabela_experimental,
    tmp_path
):

    exportar_analise(
        tabela_experimental,
        tmp_path
    )

    assert (
        tmp_path / "resumo_estatistico.csv"
    ).exists()

    assert (
        tmp_path / "taxas_aprovacao.csv"
    ).exists()

    assert (
        tmp_path / "resultados_validados.csv"
    ).exists()