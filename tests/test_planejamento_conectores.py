import trimesh

from fabricacao.planejamento_conectores import analisar_segmentos


def test_analisar_segmentos_retorna_validacao_e_identificador():
    cubo = trimesh.creation.box(extents=[10, 10, 10])
    resultado = analisar_segmentos([
        {"id": "S1", "original": cubo}
    ], dimensoes_impressora=[100, 100, 100], margem=2)

    assert resultado["quantidade"] == 1
    assert resultado["segmentos"][0]["id"] == "S1"
    assert resultado["segmentos"][0]["geometria"]["aprovada"] is True
    assert resultado["segmentos"][0]["impressora"]["compativel"] is True
    # Sem Open3D, autointersecoes fica None e nao libera aprovacao integral.
    if resultado["segmentos"][0]["geometria"]["autointersecoes"] is None:
        assert resultado["segmentos"][0]["aprovado"] is False


def test_analisar_segmentos_nao_aprova_malha_fora_da_impressora():
    cubo = trimesh.creation.box(extents=[20, 10, 10])
    resultado = analisar_segmentos([
        {"id": "S2", "impressao": cubo}
    ], dimensoes_impressora=[10, 10, 10])

    assert resultado["aprovacao_global"] is False
    assert resultado["segmentos"][0]["aprovado"] is False
