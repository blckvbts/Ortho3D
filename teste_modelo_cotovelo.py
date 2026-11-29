from pathlib import Path
import time

import numpy as np
import pyvista as pv

from modelos.modelo_cotovelo import (
    gerar_modelo_cotovelo
)

from anatomia.cotovelo import (
    GeometriaCotovelo
)

from teste_modelo_radio import (
    converter_pyvista
)


def mostrar_dados(dados, tempo):

    print("\n" + "=" * 50)

    print("ORTESE BRAQUIPALMAR")

    print("=" * 50)

    print(
        "Lateralidade:",
        dados["lateralidade"]
    )

    print(
        "Comprimento total:",
        round(dados["comprimento"], 2),
        "mm"
    )

    print(
        "Comprimento do arco:",
        round(dados["comprimento_arco"], 2),
        "mm"
    )

    print(
        "Angulo de flexao:",
        dados["angulo_flexao"],
        "graus"
    )

    print(
        "Raio de curvatura:",
        dados["raio_curvatura"],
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

    print(
        "Tempo de geracao:",
        round(tempo, 3),
        "s"
    )

    for i in [1, 2]:

        validacao = dados[
            f"validacao_metade_{i}"
        ]

        print(f"\nMETADE {i}")

        for chave, valor in validacao.items():

            print(f"{chave}: {valor}")

    print(
        "\nValidacao geral:",
        dados["valida"]
    )


def exportar_modelos(
    metade_1,
    metade_2,
    dados
):

    if not dados["valida"]:

        print(
            "Malha invalida. "
            "Exportacao cancelada."
        )

        return

    pasta = Path("resultados_cotovelo")

    pasta.mkdir(

        parents=True,

        exist_ok=True
    )

    metade_1.export(

        str(
            pasta / "cotovelo_metade_1.stl"
        )
    )

    metade_2.export(

        str(
            pasta / "cotovelo_metade_2.stl"
        )
    )

    print(
        "\nArquivos STL exportados."
    )


def configurar_plotter(
    plotter,
    titulo
):

    plotter.add_text(

        titulo,

        font_size=11
    )

    plotter.add_axes()

    plotter.view_isometric()

    plotter.reset_camera()


def main():

    # Parametros compartilhados entre
    # a ortese e a superficie anatomica

    parametros = {

        "comprimento_braco": 100,

        "comprimento_antebraco": 180,

        "comprimento_palmar": 50,

        "largura_braco": 90,

        "profundidade_braco": 80,

        "largura_cotovelo": 80,

        "profundidade_cotovelo": 70,

        "largura_antebraco": 75,

        "profundidade_antebraco": 60,

        "largura_punho": 50,

        "profundidade_punho": 35,

        "largura_palma": 75,

        "profundidade_palma": 28,

        "raio_curvatura": 60,

        "angulo_flexao": 90,

        "lateralidade": "direito"
    }

    # ==================================
    # GERACAO DA ORTESE
    # ==================================

    inicio = time.perf_counter()

    metade_1, metade_2, dados = (

        gerar_modelo_cotovelo(

            **parametros,

            folga=2,

            espessura=3,

            separacao=4,

            area_maxima=4
        )
    )

    tempo = (

        time.perf_counter()

        - inicio
    )

    mostrar_dados(
        dados,
        tempo
    )

    exportar_modelos(

        metade_1,

        metade_2,

        dados
    )

    # ==================================
    # CONVERSAO PARA PYVISTA
    # ==================================

    p1 = converter_pyvista(
        metade_1
    )

    p2 = converter_pyvista(
        metade_2
    )

    # ==================================
    # GEOMETRIA ANATOMICA
    # ==================================

    geometria = GeometriaCotovelo(
        **parametros
    )

    X, Y, Z, _, _ = (

        geometria.superficie()
    )

    braco = pv.StructuredGrid(
        X,
        Y,
        Z
    )

    # ==================================
    # JANELA PRINCIPAL
    # ==================================

    plotter = pv.Plotter(

        shape=(1, 3),

        window_size=(1500, 750)
    )

    # ==================================
    # VISTA 1 - MODELO MONTADO
    # ==================================

    plotter.subplot(0, 0)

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

    configurar_plotter(

        plotter,

        "Orthese montada"
    )

    # ==================================
    # VISTA 2 - MODELO EXPLODIDO
    # ==================================

    e1 = metade_1.copy()

    e2 = metade_2.copy()

    deslocamento = 65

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

    configurar_plotter(

        plotter,

        "Vista explodida"
    )

    # ==================================
    # VISTA 3 - MEMBRO E ORTESE
    # ==================================

    plotter.subplot(0, 2)

    plotter.add_mesh(

        braco,

        color="#d5aa8c",

        smooth_shading=True
    )

    plotter.add_mesh(

        p1,

        color="#36a9ae",

        opacity=0.45,

        smooth_shading=True
    )

    plotter.add_mesh(

        p2,

        color="#4385be",

        opacity=0.45,

        smooth_shading=True
    )

    configurar_plotter(

        plotter,

        "Geometria anatomica e orthese"
    )

    plotter.show()


if __name__ == "__main__":
    main()