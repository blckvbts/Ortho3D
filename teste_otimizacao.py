
import json

from pathlib import Path

import numpy as np

import pyvista as pv

import matplotlib.pyplot as plt

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from otimizacao_orientacao import (

    OtimizadorOrientacao,

    matriz_rotacao,

    identificar_faces_criticas
)


PASTA = Path(
    "resultados_otimizacao"
)

PASTA.mkdir(
    exist_ok=True
)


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


def testar_matrizes():

    R = matriz_rotacao(
        30, 45, 60
    )

    assert np.allclose(

        R.T @ R,

        np.eye(3),

        atol=1e-8
    )

    assert np.isclose(

        np.linalg.det(R),

        1
    )

    ponto = np.array([
        0, 1, 0
    ])

    resultado = (

        matriz_rotacao(90, 0, 0)

        @ ponto
    )

    assert np.allclose(

        resultado,

        [0, 0, 1],

        atol=1e-8
    )

    print(
        "Matrizes de rotacao: OK"
    )


def progresso(percentual, mensagem):

    print(

        f"{percentual:3d}% - {mensagem}",

        flush=True
    )


def mostrar_resultados(relatorio):

    print("\n" + "=" * 60)

    print("COMPARACAO DAS ORIENTACOES")

    print("=" * 60)

    for chave in [

        "original",

        "basica",

        "avancada"
    ]:

        dados = relatorio[chave]

        print(
            f"\n{chave.upper()}"
        )

        print(

            "Angulos:",

            dados["angulos"]
        )

        print(

            "Dimensoes:",

            np.round(
                dados["dimensoes_mm"],
                2
            )
        )

        print(

            "Cabe na impressora:",

            dados["cabe_na_mesa"]
        )

        print(

            "Altura:",

            f'{dados["altura_mm"]:.2f} mm'
        )

        print(

            "Area critica:",

            f'{dados["percentual_critico"]:.2f}%'
        )

        print(

            "Custo:",

            f'{dados["custo"]:.6f}'
        )

    print(

        "\nOrientacoes avaliadas:",

        relatorio["orientacoes_avaliadas"]
    )

    print(

        "Tempo:",

        f'{relatorio["tempo_s"]:.2f} s'
    )


def gerar_graficos(relatorio):

    nomes = [

        "Original",

        "Basica",

        "Avancada"
    ]

    resultados = [

        relatorio["original"],

        relatorio["basica"],

        relatorio["avancada"]
    ]

    indicadores = [

        (
            "percentual_critico",
            "Area critica (%)",
            "area_critica.png"
        ),

        (
            "altura_mm",
            "Altura (mm)",
            "altura.png"
        ),

        (
            "custo",
            "Funcao de custo",
            "custo.png"
        )
    ]

    for chave, titulo, arquivo in indicadores:

        valores = [

            r[chave]

            for r in resultados
        ]

        fig, ax = plt.subplots(

            figsize=(7, 4)
        )

        barras = ax.bar(

            nomes,

            valores,

            color=[

                "#a5afb6",

                "#547c91",

                "#218e98"
            ]
        )

        for barra, resultado in zip(

            barras,

            resultados
        ):

            if not resultado["cabe_na_mesa"]:

                barra.set_hatch("//")

                barra.set_alpha(0.5)

        ax.bar_label(

            barras,

            fmt="%.3f"
        )

        ax.set_title(titulo)

        ax.set_ylim(

            0,

            max(valores) * 1.2
            if max(valores) > 0 else 1
        )

        ax.grid(

            axis="y",

            alpha=0.2
        )

        fig.tight_layout()

        fig.savefig(

            PASTA / arquivo,

            dpi=180
        )

        plt.close(fig)


def visualizar(
    original,
    basica,
    avancada,
    mesa
):

    plotter = pv.Plotter(

        shape=(1, 3),

        window_size=(1500, 650)
    )

    modelos = [

        original,

        basica,

        avancada
    ]

    nomes = [

        "Original",

        "Busca basica",

        "Busca avancada"
    ]

    for i, modelo in enumerate(modelos):

        plotter.subplot(0, i)

        plotter.add_text(
            nomes[i],
            font_size=12
        )

        if modelo is None:

            plotter.add_text(

                "Nao cabe na impressora",

                position="lower_edge",

                font_size=10
            )

            continue

        superficie = converter_pyvista(
            modelo
        )

        superficie.cell_data["Critica"] = (

            identificar_faces_criticas(
                modelo
            ).astype(int)
        )

        plotter.add_mesh(

            superficie,

            scalars="Critica",

            cmap=[

                "#218e98",

                "#d95340"
            ],

            clim=[0, 1],

            show_scalar_bar=False
        )

        caixa = pv.Box(

            bounds=(

                0, mesa[0],

                0, mesa[1],

                0, mesa[2]
            )
        )

        plotter.add_mesh(

            caixa,

            style="wireframe",

            color="gray",

            opacity=0.4
        )

        plotter.add_axes()

        plotter.view_isometric()

        plotter.reset_camera()

    plotter.show()


def main():

    testar_matrizes()

    metade_1, metade_2, dados = (

        gerar_modelo_voronoi(

            tipo="radio",

            n_pontos=35
        )
    )

    mesa = (
        220, 220, 250
    )

    otimizador = OtimizadorOrientacao(

        metade_1,

        mesa=mesa,

        angulo_limite=45,

        peso_suporte=0.8,

        margem=2
    )

    modelo, relatorio = (

        otimizador.otimizar(

            passo_global=30,

            candidatos=3,

            callback=progresso
        )
    )

    mostrar_resultados(relatorio)

    with open(

        PASTA / "relatorio.json",

        "w",

        encoding="utf-8"
    ) as f:

        json.dump(

            relatorio,

            f,

            indent=4,

            ensure_ascii=False
        )

    gerar_graficos(relatorio)

    original = otimizador.construir_malha(

        relatorio["original"]
    )

    basica = otimizador.construir_malha(

        relatorio["basica"]
    )

    if modelo is not None:

        assert np.isclose(

            modelo.volume,

            metade_1.volume,

            rtol=1e-6
        )

        assert modelo.is_volume

        assert np.all(

            modelo.extents

            <= otimizador.volume_disponivel + 1e-6
        )

        assert np.isclose(

            modelo.bounds[0, 2],

            0
        )

        print(

            "\nVolume preservado: OK"
        )

        print(

            "Dimensoes verificadas: OK"
        )

        print(

            "Posicionamento na mesa: OK"
        )

        modelo.export(

            PASTA / "teste_geometrico.stl"
        )

    else:

        print(

            "\nNenhuma orientacao compativel "
            "foi encontrada."
        )

    visualizar(

        original,

        basica,

        modelo,

        mesa
    )


if __name__ == "__main__":

    main()
