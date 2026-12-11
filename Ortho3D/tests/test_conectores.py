import pytest

from fabricacao.conectores import (
    calcular_variacao_volume,
    gerar_conectores_macho_femea,
)


def test_variacao_volume():
    dados = calcular_variacao_volume(1000, 1010)
    assert dados["variacao_mm3"] == pytest.approx(10)
    assert dados["variacao_percentual"] == pytest.approx(1)


def test_variacao_volume_invalido():
    with pytest.raises(ValueError):
        calcular_variacao_volume(0, 10)


def test_conector_rejeita_posicao_fora_do_plano():
    import trimesh
    bloco_a = trimesh.creation.box(extents=[10, 10, 10])
    bloco_b = trimesh.creation.box(extents=[10, 10, 10])
    bloco_b.apply_translation([10, 0, 0])
    with pytest.raises(ValueError, match="plano de corte"):
        gerar_conectores_macho_femea(
            bloco_a, bloco_b,
            origem_corte=[5, 0, 0],
            normal_corte=[1, 0, 0],
            posicoes=[[6, 0, 2]],
            engine="manifold",
        )
