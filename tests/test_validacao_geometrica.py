import numpy as np
import pytest
import trimesh

from geometria.validation import (
    analisar_malha,
    verificar_dimensoes_impressora,
)


def test_relatorio_identifica_malha_fechada():
    malha = trimesh.creation.box(extents=[10, 20, 30])
    dados = analisar_malha(malha)
    assert dados["arestas_abertas"] == 0
    assert dados["arestas_nao_manifold"] == 0
    assert dados["faces_degeneradas"] == 0
    assert dados["malha_fechada"] is True
    assert "autointersecoes" in dados
    assert "verificacao_autointersecoes_disponivel" in dados


def test_dimensoes_compativeis():
    malha = trimesh.creation.box(extents=[10, 20, 30])
    dados = verificar_dimensoes_impressora(malha, [100, 100, 100], margem=2)
    assert dados["compativel"] is True


def test_dimensoes_incompativeis():
    malha = trimesh.creation.box(extents=[100, 20, 30])
    dados = verificar_dimensoes_impressora(malha, [100, 100, 100], margem=1)
    assert dados["compativel"] is False


def test_dimensoes_invalidas():
    malha = trimesh.creation.box()
    with pytest.raises(ValueError):
        verificar_dimensoes_impressora(malha, [100, 0, 100])
