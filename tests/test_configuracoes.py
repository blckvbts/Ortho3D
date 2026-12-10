import pytest

from fabricacao.configuracoes_fabricacao import (
    ConfiguracoesFabricacao
)

from gerenciamento.gerenciador_configuracoes import (
    GerenciadorConfiguracoes
)


@pytest.mark.unit
def test_configuracao_padrao():

    config = ConfiguracoesFabricacao()

    assert config.mesa == (
        220, 220, 250
    )

    assert config.margem == 2

    assert config.metodo == "avancado"


@pytest.mark.unit
def test_volume_util():

    config = ConfiguracoesFabricacao()

    assert config.volume_util == (
        216, 216, 246
    )


@pytest.mark.unit
def test_pesos():

    config = ConfiguracoesFabricacao(
        peso_suporte=0.8
    )

    assert config.peso_altura == pytest.approx(
        0.2
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "alteracoes",
    [
        {"mesa_x": -1},
        {"margem": -2},
        {"peso_suporte": 1.5},
        {"angulo_limite": 100},
        {"densidade": 0},
        {"diametro_filamento": -1},
        {"preco_kg": -10},
        {"metodo": "invalido"},
        {"passo_global": 0},
        {"mesa_z": float("nan")}
    ]
)
def test_configuracoes_invalidas(
    alteracoes
):

    with pytest.raises(ValueError):

        ConfiguracoesFabricacao(
            **alteracoes
        )


@pytest.mark.unit
def test_serializacao():

    original = ConfiguracoesFabricacao()

    dados = original.para_dict()

    recuperada = (
        ConfiguracoesFabricacao.de_dict(
            dados
        )
    )

    assert original == recuperada


@pytest.mark.unit
def test_atualizacao_preserva_original():

    original = ConfiguracoesFabricacao()

    nova = original.atualizar(
        mesa_x=300
    )

    assert original.mesa_x == 220

    assert nova.mesa_x == 300


@pytest.mark.unit
def test_revisao_configuracao():

    gerenciador = GerenciadorConfiguracoes()

    revisao = gerenciador.revisao

    gerenciador.atualizar(
        mesa_x=300
    )

    assert gerenciador.revisao == (
        revisao + 1
    )


@pytest.mark.unit
def test_sem_alteracao():

    gerenciador = GerenciadorConfiguracoes()

    revisao = gerenciador.revisao

    mudou = gerenciador.atualizar(
        mesa_x=220
    )

    assert not mudou

    assert gerenciador.revisao == revisao


@pytest.mark.unit
def test_restaurar_configuracao():

    gerenciador = GerenciadorConfiguracoes()

    gerenciador.atualizar(
        mesa_x=300,
        margem=5
    )

    gerenciador.restaurar()

    assert gerenciador.obter() == (
        ConfiguracoesFabricacao()
    )


@pytest.mark.unit
def test_sinal_alteracao_mesa():

    gerenciador = GerenciadorConfiguracoes()

    eventos = []

    gerenciador.geometria_impressao_alterada.connect(
        lambda: eventos.append(True)
    )

    gerenciador.atualizar(
        mesa_x=300
    )

    assert len(eventos) == 1


@pytest.mark.unit
def test_sinal_alteracao_material():

    gerenciador = GerenciadorConfiguracoes()

    eventos = []

    gerenciador.material_alterado.connect(
        lambda: eventos.append(True)
    )

    gerenciador.atualizar(
        preco_kg=120
    )

    assert len(eventos) == 1


@pytest.mark.unit
def test_sinal_alteracao_otimizacao():

    gerenciador = GerenciadorConfiguracoes()

    eventos = []

    gerenciador.otimizacao_alterada.connect(
        lambda: eventos.append(True)
    )

    gerenciador.atualizar(
        metodo="rapido"
    )

    assert len(eventos) == 1


@pytest.mark.unit
def test_atualizacao_invalida_atomica():

    gerenciador = GerenciadorConfiguracoes()

    anterior = gerenciador.obter()

    revisao = gerenciador.revisao

    with pytest.raises(ValueError):

        gerenciador.atualizar(
            mesa_x=-100
        )

    assert gerenciador.obter() == anterior

    assert gerenciador.revisao == revisao