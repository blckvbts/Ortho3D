
import json
import numpy as np
import pandas as pd
import pyvista as pv

from pathlib import Path

from geometry import gerar_ortese

from fabricacao import (
    preparar_impressao,
    analisar_suportes,
    exportar_para_impressao
)


# ======================================
# CONFIGURACAO DA IMPRESSORA
# ======================================

MESA = (220, 220, 250)

ANGULO_LIMITE = 45

DENSIDADE = 1.24

DIAMETRO_FILAMENTO = 1.75

PRECO_KG = 100


# ======================================
# CONVERTER PARA PYVISTA
# ======================================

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

    suportes = analisar_suportes(

        malha,

        ANGULO_LIMITE
    )

    modelo.cell_data["Suportes"] = (

        suportes["mascara"].astype(int)
    )

    return modelo


# ======================================
# EXIBIR RESULTADOS
# ======================================

def imprimir_resultados(nome, dados):

    print("\n" + "=" * 45)

    print(nome)

    print("=" * 45)

    print("\nVALIDACAO")

    for chave, valor in dados[
        "validacao"
    ].items():

        print(f"{chave}: {valor}")

    print("\nMELHOR ORIENTACAO")

    for chave, valor in dados[
        "melhor_orientacao"
    ].items():

        if isinstance(valor, float):

            print(f"{chave}: {valor:.4f}")

        else:

            print(f"{chave}: {valor}")

    print("\nFILAMENTO")

    for chave, valor in dados[
        "filamento"
    ].items():

        print(f"{chave}: {valor:.4f}")


# ======================================
# VISUALIZAR MESA E PECA
# ======================================

def visualizar_impressao(
    modelo_1,
    modelo_2
):

    plotter = pv.Plotter(
        shape=(1, 2),
        window_size=(1400, 700)
    )

    for i, malha in enumerate(
        [modelo_1, modelo_2]
    ):

        plotter.subplot(0, i)

        plotter.set_background(
            "#19232d"
        )

        # Mesa da impressora

        mesa = pv.Plane(

            center=(
                MESA[0] / 2,
                MESA[1] / 2,
                -0.1
            ),

            direction=(0, 0, 1),

            i_size=MESA[0],

            j_size=MESA[1],

            i_resolution=22,

            j_resolution=22
        )

        plotter.add_mesh(

            mesa,

            color="#50616d",

            show_edges=True,

            edge_color="#89949e",

            opacity=0.5
        )

        # Centralizar somente para
        # a visualizacao da mesa

        copia = malha.copy()

        dx = (
            MESA[0] - copia.extents[0]
        ) / 2

        dy = (
            MESA[1] - copia.extents[1]
        ) / 2

        copia.apply_translation(
            [dx, dy, 0]
        )

        modelo = converter_malha(
            copia
        )

        plotter.add_mesh(

            modelo,

            scalars="Suportes",

            preference="cell",

            cmap=[
                "#38bfc4",
                "#e65c42"
            ],

            clim=[0, 1],

            show_scalar_bar=False
        )

        plotter.add_text(

            f"Metade {i + 1}",

            font_size=14
        )

        plotter.add_legend([

            [
                "Superficie regular",
                "#38bfc4"
            ],

            [
                "Possivel suporte",
                "#e65c42"
            ]
        ])

        plotter.add_axes()

        plotter.view_isometric()

        plotter.reset_camera()

    plotter.show()


# ======================================
# PROGRAMA PRINCIPAL
# ======================================

def main():

    print("Gerando ortese...")

    metade_1, metade_2, dados = (
        gerar_ortese()
    )

    pasta = Path("impressao")

    pasta.mkdir(
        exist_ok=True
    )

    modelos = []

    relatorios = []

    for i, malha in enumerate(
        [metade_1, metade_2],
        start=1
    ):

        print(
            f"\nAnalisando metade {i}..."
        )

        modelo, resultado = (
            preparar_impressao(

                malha,

                mesa=MESA,

                angulo_limite=ANGULO_LIMITE,

                densidade=DENSIDADE,

                diametro_filamento=DIAMETRO_FILAMENTO,

                preco_kg=PRECO_KG
            )
        )

        imprimir_resultados(

            f"METADE {i}",

            resultado
        )

        modelos.append(modelo)

        relatorios.append(resultado)

        tabela = pd.DataFrame(

            resultado[
                "orientacoes_testadas"
            ]
        )

        tabela.to_csv(

            pasta / f"orientacoes_{i}.csv",

            index=False,

            sep=";",

            decimal=",",

            encoding="utf-8-sig"
        )

        if resultado["validacao"]["aprovada"]:

            arquivo = exportar_para_impressao(

                modelo,

                resultado,

                f"metade_{i}_impressao.stl",

                pasta
            )

            print(
                f"\nSTL exportado: {arquivo}"
            )

        else:

            print(
                "\nMalha nao exportada."
            )

    massa_total = sum(

        r["filamento"]["massa_g"]

        for r in relatorios
    )

    filamento_total = sum(

        r["filamento"][
            "comprimento_filamento_m"
        ]

        for r in relatorios
    )

    custo_total = sum(

        r["filamento"][
            "custo_estimado"
        ]

        for r in relatorios
    )

    relatorio = {

        "metade_1": relatorios[0],

        "metade_2": relatorios[1],

        "massa_total_g": massa_total,

        "filamento_total_m":
            filamento_total,

        "custo_total_estimado":
            custo_total,

        "observacao":
            "Estimativa geometrica sem suportes, "
            "purga, brim ou perdas de impressao."
    }

    with open(

        pasta / "relatorio_fabricacao.json",

        "w",

        encoding="utf-8"

    ) as arquivo:

        json.dump(

            relatorio,

            arquivo,

            indent=4,

            ensure_ascii=False
        )

    print("\n========== RESUMO ==========")

    print(
        f"Massa total: {massa_total:.2f} g"
    )

    print(
        f"Filamento: {filamento_total:.2f} m"
    )

    print(
        f"Custo estimado: R$ {custo_total:.2f}"
    )

    visualizar_impressao(

        modelos[0],

        modelos[1]
    )


if __name__ == "__main__":

    main()
