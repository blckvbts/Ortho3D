import importlib
import pytest


DEPENDENCIAS = [
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("shapely", "shapely"),
    ("trimesh", "trimesh"),
    ("triangle", "triangle"),
    ("open3d", "open3d"),
    ("fcl", "python-fcl"),
    ("rtree", "rtree"),
    ("networkx", "networkx"),
    ("mapbox_earcut", "mapbox-earcut"),
    ("pyvista", "pyvista"),
    ("pyvistaqt", "pyvistaqt"),
    ("PySide6", "PySide6"),
    ("vtk", "vtk"),
    ("matplotlib", "matplotlib"),
    ("pandas", "pandas"),
    ("reportlab", "reportlab"),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    "modulo,pacote",
    DEPENDENCIAS
)
def test_importacao_dependencia(modulo, pacote):

    try:

        importlib.import_module(modulo)

    except Exception as erro:

        pytest.fail(
            f"Falha na dependencia: {modulo}\n"
            f"Pacote: {pacote}\n"
            f"Erro: {erro}\n"
            f"Verifique: python -m pip install {pacote}"
        )


@pytest.mark.integration
def test_motor_colisao():

    import trimesh

    gerenciador = (
        trimesh.collision.CollisionManager()
    )

    assert gerenciador is not None


@pytest.mark.integration
def test_open3d():

    import open3d as o3d

    malha = (
        o3d.geometry.TriangleMesh.create_box()
    )

    assert len(malha.vertices) > 0
    assert len(malha.triangles) > 0
    assert malha.is_watertight()


@pytest.mark.integration
def test_indice_espacial():

    from rtree import index

    arvore = index.Index()

    arvore.insert(
        1,
        (0, 0, 10, 10)
    )

    resultado = list(
        arvore.intersection(
            (2, 2, 5, 5)
        )
    )

    assert resultado == [1]