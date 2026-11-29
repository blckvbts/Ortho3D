from pathlib import Path

import numpy as np
import pyvista as pv

from modelos.modelo_radio import gerar_modelo_radio


def converter_pyvista(malha):

    faces = np.column_stack([

        np.full(
            len(malha.faces),
            3,
            dtype=np.int64
        ),

        malha.faces

    ]).ravel()

    return pv.PolyData(
        malha.vertices,
        faces
    )


def mostrar_dados(dados):

    print("\n" + "=" * 45)

    print("ORTHESE DISTAL DO RADIO")

    print("=" * 45)

    print(
        "Lateralidade:",
        dados["lateralidade"]
    )

    print(
        "Comprimento:",
        dados["comprimento"],
        "mm"
    )

    print(
        "Espessura nominal:",
        dados["espessura"],
        "mm"
    )

    print(
        "Vertices:",
        dados["vertices"]
    )

    print(
        "Faces:",
        dados["faces"]
    )

    print(
        "Volume:",
        round(dados["volume"], 2),
        "cm3"
    )

    print(
        "Massa estimada:",
        round(dados["massa"], 2),
        "g"
    )

    for i in [1, 2]:

        validacao = dados[
            f"validacao_metade_{i}"
        ]

        print(
            f"\nMETADE {i}"
        )

        for chave, valor in validacao.items():

            print(
                f"{chave}: {valor}"
            )

    print(
        "\nValidacao geral:",
        dados["valida"]
    )


def main():

    metade_1, metade_2, dados = (
        gerar_modelo_radio(

            lateralidade="direito",

            comprimento_antebraco=180,

            comprimento_palmar=50,

            folga=2,

            espessura=3,

            separacao=4,

            altura_polegar=30,

            abertura_angular_polegar=60,

            centro_angular_polegar=45,

            area_maxima=4
        )
    )

    mostrar_dados(dados)

    # -------------------------------
    # Exportacao STL
    # -------------------------------

    if dados["valida"]:

        pasta = Path("resultados_radio")

        pasta.mkdir(
            parents=True,
            exist_ok=True
        )

        metade_1.export(
            str(
                pasta
                / "radio_metade_1.stl"
            )
        )

        metade_2.export(
            str(
                pasta
                / "radio_metade_2.stl"
            )
        )

        print(
            "\nArquivos STL exportados."
        )

    else:

        print(
            "\nMalha invalida. "
            "Exportacao cancelada."
        )

    # -------------------------------
    # Visualizacao montada
    # -------------------------------

    p1 = converter_pyvista(
        metade_1
    )

    p2 = converter_pyvista(
        metade_2
    )

    plotter = pv.Plotter(
        shape=(1, 2),
        window_size=(1300, 750)
    )

    plotter.subplot(0, 0)

    plotter.add_text(
        "Orthese montada",
        font_size=12
    )

    plotter.add_mesh(

        p1,

        color="#36a9ae",

        smooth_shading=True
    )

    plotter.add_mesh(

        p2,

        color="#4385be",

        smooth_shading=True
    )

    plotter.add_axes()

    plotter.view_isometric()

    # -------------------------------
    # Visualizacao explodida
    # -------------------------------

    e1 = metade_1.copy()
    e2 = metade_2.copy()

    deslocamento = 45

    e1.apply_translation([
        0,
        deslocamento,
        0
    ])

    e2.apply_translation([
        0,
        -deslocamento,
        0
    ])

    plotter.subplot(0, 1)

    plotter.add_text(
        "Vista explodida",
        font_size=12
    )

    plotter.add_mesh(

        converter_pyvista(e1),

        color="#36a9ae",

        smooth_shading=True
    )

    plotter.add_mesh(

        converter_pyvista(e2),

        color="#4385be",

        smooth_shading=True
    )

    plotter.add_axes()

    plotter.view_isometric()

    plotter.show()


if __name__ == "__main__":
    main()