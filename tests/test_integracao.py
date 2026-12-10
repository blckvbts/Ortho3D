import pytest
import trimesh

from gerenciamento.gerenciador_modelo import (
    GerenciadorModelo
)

from gerenciamento.gerenciador_configuracoes import (
    GerenciadorConfiguracoes
)

from gerenciamento.controle_revisao import (
    ControleRevisao
)


@pytest.fixture
def gerenciador():

    return GerenciadorModelo()


@pytest.fixture
def gerenciador_com_modelo(gerenciador):

    metade_1 = trimesh.creation.box(
        extents=[20, 20, 20]
    )

    metade_2 = metade_1.copy()

    metade_2.apply_translation(
        [0, 30, 0]
    )

    parametros = {
        "espessura": 3
    }

    dados = {
        "valida": True,
        "volume": 16.0,
        "densidade": 1.24
    }

    validacao = {
        "aprovada": True,
        "verificacao_completa": True
    }

    # Dados simulados exclusivamente para
    # testar o gerenciamento de estado.

    gerenciador.definir_modelo(
        "radio",
        metade_1,
        metade_2,
        parametros,
        dados,
        validacao
    )

    return gerenciador


@pytest.mark.integration
def test_estado_inicial(gerenciador):

    assert not gerenciador.disponivel()

    assert not gerenciador.aprovado()


@pytest.mark.integration
def test_modelo_disponivel(
    gerenciador_com_modelo
):

    assert (
        gerenciador_com_modelo.disponivel()
    )

    assert (
        gerenciador_com_modelo.aprovado()
    )


@pytest.mark.integration
def test_invalidar_modelo(
    gerenciador_com_modelo
):

    gerenciador_com_modelo.invalidar()

    assert not (
        gerenciador_com_modelo.disponivel()
    )

    assert not (
        gerenciador_com_modelo.aprovado()
    )


@pytest.mark.integration
def test_revisao_modelo(
    gerenciador_com_modelo
):

    revisao = (
        gerenciador_com_modelo.revisao
    )

    gerenciador_com_modelo.invalidar()

    assert (
        gerenciador_com_modelo.revisao
        > revisao
    )


@pytest.mark.integration
def test_resultado_atual(
    gerenciador_com_modelo
):

    configuracoes = (
        GerenciadorConfiguracoes()
    )

    controle = ControleRevisao(
        gerenciador_com_modelo,
        configuracoes
    )

    revisao = controle.capturar()

    assert controle.resultado_atual(
        revisao
    )


@pytest.mark.integration
def test_resultado_modelo_desatualizado(
    gerenciador_com_modelo
):

    configuracoes = (
        GerenciadorConfiguracoes()
    )

    controle = ControleRevisao(
        gerenciador_com_modelo,
        configuracoes
    )

    revisao = controle.capturar()

    gerenciador_com_modelo.invalidar()

    assert not controle.resultado_atual(
        revisao
    )


@pytest.mark.integration
def test_resultado_mesa_desatualizada(
    gerenciador_com_modelo
):

    configuracoes = (
        GerenciadorConfiguracoes()
    )

    controle = ControleRevisao(
        gerenciador_com_modelo,
        configuracoes
    )

    revisao = controle.capturar()

    configuracoes.atualizar(
        mesa_x=300
    )

    assert not controle.resultado_atual(
        revisao
    )


@pytest.mark.integration
def test_resultado_metodo_desatualizado(
    gerenciador_com_modelo
):

    configuracoes = (
        GerenciadorConfiguracoes()
    )

    controle = ControleRevisao(
        gerenciador_com_modelo,
        configuracoes
    )

    revisao = controle.capturar()

    configuracoes.atualizar(
        metodo="rapido"
    )

    assert not controle.resultado_atual(
        revisao
    )


@pytest.mark.integration
def test_fabricacao_revisao_antiga(
    gerenciador_com_modelo
):

    revisao = (
        gerenciador_com_modelo.revisao
    )

    gerenciador_com_modelo.invalidar()

    resultado = {
        "aprovada": True
    }

    try:

        gerenciador_com_modelo.definir_fabricacao(
            resultado,
            revisao
        )

    except (ValueError, RuntimeError):

        pass

    assert (
        gerenciador_com_modelo.fabricacao
        is None
    )


@pytest.mark.integration
def test_modelo_reprovado_bloqueado(
    gerenciador
):

    metade_1 = trimesh.creation.box()

    metade_2 = metade_1.copy()

    gerenciador.definir_modelo(
        "radio",
        metade_1,
        metade_2,
        {},
        {"valida": False},
        {
            "aprovada": False,
            "verificacao_completa": True
        }
    )

    assert not gerenciador.aprovado()


@pytest.mark.integration
def test_validacao_incompleta_bloqueada(
    gerenciador
):

    metade_1 = trimesh.creation.box()

    metade_2 = metade_1.copy()

    gerenciador.definir_modelo(
        "radio",
        metade_1,
        metade_2,
        {},
        {"valida": True},
        {
            "aprovada": False,
            "verificacao_completa": False
        }
    )

    assert not gerenciador.aprovado()