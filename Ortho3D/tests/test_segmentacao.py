import numpy as np
import pytest
import trimesh

from fabricacao.segmentacao import (
    cortar_por_plano,
    SegmentadorOrtese
)


@pytest.fixture
def bloco():

    return trimesh.creation.box(
        extents=[100, 50, 40]
    )


@pytest.fixture(scope="module")
def segmentos_bloco():

    malha = trimesh.creation.box(
        extents=[100, 50, 40]
    )

    segmentos = cortar_por_plano(
        malha,
        origem=[0, 0, 0],
        normal=[1, 0, 0]
    )

    return segmentos


@pytest.mark.integration
def test_quantidade_segmentos(
    segmentos_bloco
):

    assert len(segmentos_bloco) == 2


@pytest.mark.integration
def test_segmentos_fechados(
    segmentos_bloco
):

    for segmento in segmentos_bloco:

        assert segmento.is_watertight

        assert segmento.is_winding_consistent

        assert segmento.volume > 0


@pytest.mark.integration
def test_conservacao_volume(
    segmentos_bloco
):

    volume_original = 100 * 50 * 40

    volume_final = sum(
        segmento.volume
        for segmento in segmentos_bloco
    )

    assert volume_final == pytest.approx(
        volume_original,
        rel=1e-5
    )


@pytest.mark.integration
def test_corte_simetrico(
    segmentos_bloco
):

    volume_esperado = 100000

    for segmento in segmentos_bloco:

        assert segmento.volume == (
            pytest.approx(
                volume_esperado,
                rel=1e-5
            )
        )


@pytest.mark.integration
def test_vertices_finitos(
    segmentos_bloco
):

    for segmento in segmentos_bloco:

        assert np.all(
            np.isfinite(segmento.vertices)
        )


@pytest.mark.integration
def test_preservacao_original(bloco):

    vertices = bloco.vertices.copy()

    faces = bloco.faces.copy()

    cortar_por_plano(
        bloco,
        origem=[0, 0, 0],
        normal=[1, 0, 0]
    )

    assert np.array_equal(
        bloco.vertices,
        vertices
    )

    assert np.array_equal(
        bloco.faces,
        faces
    )


@pytest.mark.integration
@pytest.mark.slow

def test_peca_sem_necessidade_corte():

    malha = trimesh.creation.box(
        extents=[40, 40, 40]
    )

    segmentador = SegmentadorOrtese(
        mesa=(220, 220, 250),
        margem=2,
        max_segmentos=8,
        passo_angular=60
    )

    segmentos, dados = (
        segmentador.segmentar(malha)
    )

    assert len(segmentos) == 1

    assert not dados[
        "segmentacao_necessaria"
    ]

    assert dados["aprovada"], dados

@pytest.mark.integration
@pytest.mark.slow

def test_segmentacao_necessaria():

    malha = trimesh.creation.box(
        extents=[300, 40, 40]
    )

    segmentador = SegmentadorOrtese(
        mesa=(150, 150, 150),
        margem=2,
        max_segmentos=8,
        passo_angular=60
    )

    segmentos, dados = (
        segmentador.segmentar(malha)
    )

    assert len(segmentos) > 1

    assert dados[
        "segmentacao_necessaria"
    ]

    assert dados["volume_conservado"]

    assert dados["aprovada"], dados

    limite = np.array([
        146, 146, 146
    ])

    for segmento in segmentos:

        modelo = segmento["impressao"]

        assert modelo.is_watertight

        assert np.all(
            modelo.extents <= limite + 1e-6
        )

        @pytest.mark.integration
        @pytest.mark.slow
        
        def test_segmentacao_cotovelo(
    parametros_cotovelo
):
            from modelos.modelo_voronoi import (
        gerar_modelo_voronoi
    )
            
            from modelos.validacao_anatomica import (
        validar_ortese
    )
            
            metade_1, metade_2, dados = (
                gerar_modelo_voronoi(
                    **parametros_cotovelo
        )
    )
            
            assert dados["valida"], dados
            
            validacao = validar_ortese(
                metade_1,
                  metade_2
    )
            
            assert validacao["aprovada"], validacao
            
            segmentador = SegmentadorOrtese(
                mesa=(150, 150, 150),
                margem=2,
                max_segmentos=16,
                passo_angular=60
    )
            
            segmentos, relatorio = (
                segmentador.segmentar(metade_1)
    )
            
            assert len(segmentos) > 0
            assert relatorio["volume_conservado"]
            assert relatorio["aprovada"], relatorio
            
            volume_total = sum(
                segmento["original"].volume
                for segmento in segmentos
    )
            
            assert volume_total == pytest.approx(
                metade_1.volume,
                rel=1e-5
    )
            
            for segmento in segmentos:
                modelo = segmento["impressao"]
                assert modelo.is_watertight
                assert modelo.volume > 0
                assert np.all(
                    modelo.extents
                    <= np.array([146, 146, 146]) + 1e-6
        )