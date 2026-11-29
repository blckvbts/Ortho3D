import os

os.environ.setdefault("QT_API", "pyside6")

import pytest
import numpy as np
import trimesh


@pytest.fixture
def cubo_valido():
    """
    Malha de referencia geometricamente valida.
    Dimensoes: 20 x 20 x 20 mm.
    """

    return trimesh.creation.box(
        extents=[20.0, 20.0, 20.0]
    )


@pytest.fixture
def malha_aberta(cubo_valido):
    """
    Cubo com uma face removida.
    Deve apresentar arestas abertas.
    """

    malha = cubo_valido.copy()

    mascara = np.ones(
        len(malha.faces),
        dtype=bool
    )

    mascara[0] = False

    malha.update_faces(mascara)
    malha.remove_unreferenced_vertices()

    return malha


@pytest.fixture
def triangulo_equilatero():
    """
    Triangulo com qualidade geometrica ideal.
    """

    vertices = np.array([
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.5, np.sqrt(3) / 2, 0.0]
    ])

    faces = np.array([
        [0, 1, 2]
    ])

    return trimesh.Trimesh(
        vertices=vertices,
        faces=faces,
        process=False
    )


@pytest.fixture
def triangulo_degenerado():
    """
    Triangulo com vertices colineares.
    Sua area deve ser zero.
    """

    vertices = np.array([
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [2.0, 0.0, 0.0]
    ])

    faces = np.array([
        [0, 1, 2]
    ])

    return trimesh.Trimesh(
        vertices=vertices,
        faces=faces,
        process=False
    )


@pytest.fixture
def parametros_tubular():

    return {
        "comprimento": 230,
        "largura_pulso": 50,
        "profundidade_pulso": 35,
        "largura_superior": 80,
        "profundidade_superior": 60,
        "folga": 2,
        "espessura": 3,
        "n_pontos": 25,
        "parede": 3,
        "margem": 6,
        "area_maxima": 4,
        "com_fixacao": True,
        "quantidade_fixacoes": 3,
        "separacao": 4,
        "densidade": 1.24
    }


@pytest.fixture
def parametros_radio():

    return {
        "tipo": "radio",

        "parametros_anatomicos": {
            "comprimento_antebraco": 180,
            "comprimento_palmar": 50,
            "largura_superior": 80,
            "profundidade_superior": 60,
            "largura_punho": 50,
            "profundidade_punho": 35,
            "largura_palma": 75,
            "profundidade_palma": 28,
            "lateralidade": "direito"
        },

        "folga": 2,
        "espessura": 3,
        "separacao": 4,
        "n_pontos": 35,
        "parede": 3,
        "margem": 6,
        "semente": 42,
        "reservar_fixacoes": True,
        "com_fechamento": True,
        "quantidade_fixacoes": 3,
        "largura_fixacao": 12,
        "altura_fixacao": 24,
        "largura_fenda": 4,
        "altura_fenda": 16,
        "reforco_minimo": 2,
        "area_maxima": 4,
        "densidade": 1.24
    }


@pytest.fixture
def parametros_cotovelo(parametros_radio):

    parametros = parametros_radio.copy()

    parametros["tipo"] = "cotovelo"

    parametros["parametros_anatomicos"] = {
        "comprimento_braco": 100,
        "comprimento_antebraco": 180,
        "comprimento_palmar": 50,
        "raio_curvatura": 60,
        "angulo_flexao": 90,
        "lateralidade": "direito"
    }

    parametros["n_pontos"] = 70
    parametros["quantidade_fixacoes"] = 4

    return parametros