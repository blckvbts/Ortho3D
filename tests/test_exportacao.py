import json

import numpy as np
import pytest
import trimesh

from fabricacao.preparacao import (
    exportar_para_impressao,
    preparar_impressao
)

from geometria.geometry import gerar_ortese

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)


@pytest.mark.integration
def test_exportar_stl(
    cubo_valido,
    tmp_path
):

    arquivo = tmp_path / "cubo.stl"

    cubo_valido.export(
        str(arquivo)
    )

    assert arquivo.exists()

    assert arquivo.stat().st_size > 0


@pytest.mark.integration
def test_importar_stl(
    cubo_valido,
    tmp_path
):

    arquivo = tmp_path / "cubo.stl"

    cubo_valido.export(
        str(arquivo)
    )

    recuperada = trimesh.load(
        str(arquivo),
        force="mesh"
    )

    assert isinstance(
        recuperada,
        trimesh.Trimesh
    )

    assert recuperada.is_watertight

    assert recuperada.is_winding_consistent


@pytest.mark.integration
def test_volume_stl(
    cubo_valido,
    tmp_path
):

    arquivo = tmp_path / "volume.stl"

    cubo_valido.export(
        str(arquivo)
    )

    recuperada = trimesh.load(
        str(arquivo),
        force="mesh"
    )

    assert recuperada.volume == (
        pytest.approx(
            cubo_valido.volume,
            rel=1e-5
        )
    )


@pytest.mark.integration
def test_dimensoes_stl(
    cubo_valido,
    tmp_path
):

    arquivo = tmp_path / "dimensoes.stl"

    cubo_valido.export(
        str(arquivo)
    )

    recuperada = trimesh.load(
        str(arquivo),
        force="mesh"
    )

    assert np.allclose(
        recuperada.extents,
        cubo_valido.extents,
        atol=1e-5
    )


@pytest.mark.integration
def test_quantidade_faces_stl(
    cubo_valido,
    tmp_path
):

    arquivo = tmp_path / "faces.stl"

    cubo_valido.export(
        str(arquivo)
    )

    recuperada = trimesh.load(
        str(arquivo),
        force="mesh"
    )

    assert len(recuperada.faces) == len(
        cubo_valido.faces
    )


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.parametrize(
    "tipo",
    ["tubular", "radio", "cotovelo"]
)
def test_exportacao_modelos(
    tipo,
    parametros_tubular,
    parametros_radio,
    parametros_cotovelo,
    tmp_path
):

    if tipo == "tubular":

        m1, m2, dados = gerar_ortese(
            **parametros_tubular
        )

    elif tipo == "radio":

        m1, m2, dados = gerar_modelo_voronoi(
            **parametros_radio
        )

    else:

        m1, m2, dados = gerar_modelo_voronoi(
            **parametros_cotovelo
        )

    assert dados["valida"], dados

    for indice, malha in enumerate(
        [m1, m2],
        start=1
    ):

        arquivo = tmp_path / (
            f"{tipo}_metade_{indice}.stl"
        )

        malha.export(
            str(arquivo)
        )

        recuperada = trimesh.load(
            str(arquivo),
            force="mesh"
        )

        assert arquivo.exists()

        assert recuperada.is_watertight

        assert recuperada.volume == (
            pytest.approx(
                malha.volume,
                rel=1e-5
            )
        )

        assert np.allclose(
            recuperada.extents,
            malha.extents,
            atol=1e-4
        )


@pytest.mark.integration
def test_exportacao_impressao(
    cubo_valido,
    tmp_path
):

    modelo, dados = preparar_impressao(
        cubo_valido
    )

    assert dados["validacao"]["aprovada"]

    exportar_para_impressao(
        modelo,
        dados,
        nome="cubo_impressao",
        pasta=str(tmp_path)
    )

    arquivos = list(
        tmp_path.rglob("*.stl")
    )

    assert len(arquivos) > 0

    for arquivo in arquivos:

        recuperada = trimesh.load(
            str(arquivo),
            force="mesh"
        )

        assert recuperada.is_watertight


@pytest.mark.integration
def test_bloquear_exportacao_reprovada(
    malha_aberta,
    tmp_path
):

    dados = {
        "validacao": {
            "aprovada": False
        },
        "aprovada": False
    }

    with pytest.raises(
        (ValueError, RuntimeError)
    ):

        exportar_para_impressao(
            malha_aberta,
            dados,
            nome="modelo_invalido",
            pasta=str(tmp_path)
        )

    assert not list(
        tmp_path.rglob("*.stl")
    )