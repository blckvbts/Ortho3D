import pytest

from gerenciamento.projeto_unificado import (
    criar_projeto,
    salvar_projeto,
    carregar_projeto,
    validar_projeto
)


@pytest.fixture
def projeto_radio(parametros_radio):

    parametros = parametros_radio.copy()

    parametros.pop("tipo", None)

    return criar_projeto(
        tipo="radio",
        parametros=parametros
    )


@pytest.mark.unit
def test_criacao_projeto(projeto_radio):

    assert projeto_radio["tipo"] == "radio"

    assert "parametros" in projeto_radio

    assert "versao" in projeto_radio


@pytest.mark.integration
def test_salvar_projeto(
    projeto_radio,
    tmp_path
):

    arquivo = tmp_path / "radio.ortho3d"

    salvar_projeto(
        arquivo,
        projeto_radio
    )

    assert arquivo.exists()

    assert arquivo.stat().st_size > 0


@pytest.mark.integration
def test_recuperar_projeto(
    projeto_radio,
    tmp_path
):

    arquivo = tmp_path / "radio.ortho3d"

    salvar_projeto(
        arquivo,
        projeto_radio
    )

    recuperado = carregar_projeto(
        arquivo
    )

    assert recuperado["tipo"] == (
        projeto_radio["tipo"]
    )

    assert recuperado["parametros"] == (
        projeto_radio["parametros"]
    )


@pytest.mark.unit
def test_projeto_invalido():

    with pytest.raises(
        (ValueError, TypeError)
    ):

        validar_projeto({
            "tipo": "inexistente"
        })


@pytest.mark.integration
def test_arquivo_corrompido(tmp_path):

    arquivo = tmp_path / "corrompido.ortho3d"

    arquivo.write_text(
        "arquivo invalido",
        encoding="utf-8"
    )

    with pytest.raises(
        (ValueError, RuntimeError)
    ):

        carregar_projeto(arquivo)