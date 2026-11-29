
import numpy as np
import pyvista as pv

from geometry import gerar_ortese

from validation import qualidade_triangulos


def converter_malha(malha):

    faces = np.column_stack([

        np.full(
            len(malha.faces),
            3,
            dtype=np.int64
        ),

        malha.faces

    ]).ravel()

    modelo = pv.PolyData(
        malha.vertices,
        faces
    )

    modelo.cell_data["Qualidade"] = (
        qualidade_triangulos(malha)
    )

    return modelo


metade_1, metade_2, dados = gerar_ortese()

modelo_1 = converter_malha(metade_1)

modelo_2 = converter_malha(metade_2)

plotter = pv.Plotter()

plotter.set_background("#19232d")

for modelo in [modelo_1, modelo_2]:

    plotter.add_mesh(

        modelo,

        scalars="Qualidade",

        cmap="RdYlGn",

        clim=[0, 1],

        show_edges=True,

        edge_color="#303030",

        scalar_bar_args={
            "title": "Qualidade triangular"
        }
    )

plotter.add_axes()

plotter.view_isometric()

plotter.show()
