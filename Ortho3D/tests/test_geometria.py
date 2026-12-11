import pytest
import numpy as np
import trimesh

from geometria.geometry import gerar_ortese
from geometria.validation import analisar_malha


@pytest.fixture(scope="module")
def modelo_tubular():

    return gerar_ortese()


@pytest.mark.integration
def test_geracao_tubular(modelo_tubular):

    metade_1, metade_2, dados = modelo_tubular

    assert isinstance(metade_1, trimesh.Trimesh)
    assert isinstance(metade_2, trimesh.Trimesh)

    assert len(metade_1.vertices) > 0
    assert len(metade_2.vertices) > 0

    assert dados["valida"], dados


@pytest.mark.integration
def test_malhas_fechadas(modelo_tubular):

    metade_1, metade_2, _ = modelo_tubular

    assert metade_1.is_watertight
    assert metade_2.is_watertight


@pytest.mark.integration
def test_volume_positivo(modelo_tubular):

    metade_1, metade_2, _ = modelo_tubular

    assert metade_1.volume > 0
    assert metade_2.volume > 0


@pytest.mark.integration
def test_vertices_finitos(modelo_tubular):

    metade_1, metade_2, _ = modelo_tubular

    assert np.all(np.isfinite(metade_1.vertices))
    assert np.all(np.isfinite(metade_2.vertices))


@pytest.mark.integration
def test_economia_material(modelo_tubular):

    _, _, dados = modelo_tubular

    assert dados["volume"] > 0

    assert dados["volume_solido"] > dados["volume"]

    assert 0 < dados["economia"] < 100


@pytest.mark.integration
def test_calculo_massa(modelo_tubular):

    _, _, dados = modelo_tubular

    massa_esperada = (
        dados["volume"] * dados["densidade"]
    )

    assert dados["massa_vazada"] == pytest.approx(
        massa_esperada,
        rel=1e-6
    )


@pytest.mark.integration
def test_integridade_topologica(modelo_tubular):

    metade_1, metade_2, _ = modelo_tubular

    for malha in [metade_1, metade_2]:

        resultado = analisar_malha(malha)

        assert resultado["aprovada"], resultado


@pytest.mark.integration
def test_comprimento_tubular(modelo_tubular):

    metade_1, metade_2, _ = modelo_tubular

    assert metade_1.extents[2] == pytest.approx(
        230,
        abs=0.1
    )

    assert metade_2.extents[2] == pytest.approx(
        230,
        abs=0.1
    )


@pytest.mark.unit
def test_comprimento_invalido():

    with pytest.raises(ValueError):

        gerar_ortese(comprimento=-10)


@pytest.mark.unit
def test_espessura_invalida():

    with pytest.raises(ValueError):

        gerar_ortese(espessura=0)