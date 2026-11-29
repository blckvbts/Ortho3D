from pathlib import Path

import json
import time

import numpy as np
import pyvista as pv

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from modelos.validacao_anatomica import (
    validar_ortese
)

from validation import qualidade_triangulos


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


def mostrar_validacao(resultado):

    for i in [1, 2]:

        metade = resultado[
            f"metade_{i}"
        ]

        analise = metade["analise"]

        avancada = metade[
            "validacao_avancada"
        ]

        print(f"\nMETADE {i}")

        print(
            "Malha fechada:",
            analise["malha_fechada"]
        )

        print(
            "Arestas abertas:",
            analise["arestas_abertas"]
        )

        print(
            "Arestas nao manifold:",
            analise["arestas_nao_manifold"]
        )

        print(
            "Faces degeneradas:",
            analise["faces_degeneradas"]
        )

        print(
            "Autointersecoes:",
            avancada["autointersecoes"]
        )

        print(
            "Pares intersectados:",
            avancada["pares_intersectados"]
        )

        print(
            "Qualidade minima:",
            round(
                analise["qualidade_minima"],
                4
            )
        )

        print(
            "Qualidade media:",
            round(
                analise["qualidade_media"],
                4
            )
        )

        print(
            "Aprovada:",
            metade["aprovada"]
        )

        if avancada["erro"]:

            print(
                "Erro:",
                avancada["erro"]
            )

    interferencia = resultado[
        "interferencia"
    ]

    print("\nMONTAGEM")

    print(
        "Colisao:",
        interferencia["colisao"]
    )

    print(
        "Contencao:",
        interferencia["contencao"]
    )

    print(
        "Interferencia:",
        interferencia["interferencia"]
    )

    print(
        "Distancia minima:",
        interferencia["distancia_minima_mm"],
        "mm"
    )

    if interferencia["erro"]:

        print(
            "Erro:",
            interferencia["erro"]
        )

    print(
        "\nVerificacao completa:",
        resultado["verificacao_completa"]
    )

    print(
        "Aprovacao geometrica:",
        resultado["aprovada"]
    )


def exportar_resultados(

    tipo,

    metade_1,

    metade_2,

    dados,

    validacao

):

    pasta = (

        Path("resultados_fechamento")

        / tipo
    )

    pasta.mkdir(

        parents=True,

        exist_ok=True
    )

    relatorio = {

        "modelo": dados,

        "validacao": validacao
    }

    with open(

        pasta / "relatorio.json",

        "w",

        encoding="utf-8"

    ) as arquivo:

        json.dump(

            relatorio,

            arquivo,

            indent=4,

            ensure_ascii=False,

            default=lambda x: (
                x.item()
                if isinstance(x, np.generic)
                else str(x)
            )
        )

    if not (

        dados["valida"]

        and validacao["aprovada"]

    ):

        print(

            "\nExportacao STL cancelada: "

            "validacao reprovada "

            "ou incompleta."
        )

        return

    metade_1.export(

        str(
            pasta / "metade_1.stl"
        )
    )

    metade_2.export(

        str(
            pasta / "metade_2.stl"
        )
    )

    print(
        "\nArquivos exportados em:",
        pasta
    )


def executar_modelo(
    tipo,
    n_pontos,
    quantidade_fixacoes
):

    print("\n" + "=" * 55)

    print(
        "MODELO:",
        tipo.upper()
    )

    print("=" * 55)

    inicio = time.perf_counter()

    metade_1, metade_2, dados = (

        gerar_modelo_voronoi(

            tipo=tipo,

            n_pontos=n_pontos,

            parede=3,

            margem=6,

            espessura=3,

            folga=2,

            reservar_fixacoes=True,

            com_fechamento=True,

            quantidade_fixacoes=(
                quantidade_fixacoes
            ),

            largura_fixacao=12,

            altura_fixacao=24,

            largura_fenda=4,

            altura_fenda=16,

            raio_fenda=1,

            reforco_minimo=2,

            area_maxima=4
        )
    )

    dados["tempo_geracao"] = (

        time.perf_counter() - inicio
    )

    inicio_validacao = time.perf_counter()

    validacao = validar_ortese(

        metade_1,

        metade_2
    )

    dados["tempo_validacao"] = (

        time.perf_counter()

        - inicio_validacao
    )

    print(
        "Quantidade de fendas:",
        dados["quantidade_fendas"]
    )

    print(
        "Volume:",
        round(dados["volume"], 2),
        "cm3"
    )

    print(
        "Massa estimada:",
        round(dados["massa_vazada"], 2),
        "g"
    )

    print(
        "Economia de material:",
        round(dados["economia"], 2),
        "%"
    )

    print(
        "Tempo de geracao:",
        round(dados["tempo_geracao"], 3),
        "s"
    )

    print(
        "Tempo de validacao:",
        round(dados["tempo_validacao"], 3),
        "s"
    )

    mostrar_validacao(
        validacao
    )

    exportar_resultados(

        tipo,

        metade_1,

        metade_2,

        dados,

        validacao
    )

    return metade_1, metade_2


def visualizar_modelo(

    plotter,

    metade_1,

    metade_2,

    titulo,

    qualidade=False,

    explodido=False,

    deslocamento=60

):

    m1 = metade_1.copy()
    m2 = metade_2.copy()

    if explodido:

        m1.apply_translation([
            0,
            deslocamento,
            0
        ])

        m2.apply_translation([
            0,
            -deslocamento,
            0
        ])

    p1 = converter_pyvista(m1)
    p2 = converter_pyvista(m2)

    if qualidade:

        p1.cell_data["Qualidade"] = (

            qualidade_triangulos(m1)
        )

        p2.cell_data["Qualidade"] = (

            qualidade_triangulos(m2)
        )

        plotter.add_mesh(

            p1,

            scalars="Qualidade",

            preference="cell",

            cmap="RdYlGn",

            clim=[0, 1],

            show_edges=True,

            show_scalar_bar=False
        )

        plotter.add_mesh(

            p2,

            scalars="Qualidade",

            preference="cell",

            cmap="RdYlGn",

            clim=[0, 1],

            show_edges=True,

            scalar_bar_args={

                "title": "Qualidade",

                "n_labels": 5
            }
        )

    else:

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

    plotter.add_text(

        titulo,

        font_size=11
    )

    plotter.add_axes()

    plotter.view_isometric()

    plotter.reset_camera()


def main():

    modelos = {}

    configuracoes = [

        ("radio", 35, 3),

        ("cotovelo", 70, 4)
    ]

    for tipo, pontos, fixacoes in configuracoes:

        try:

            modelos[tipo] = executar_modelo(

                tipo=tipo,

                n_pontos=pontos,

                quantidade_fixacoes=fixacoes
            )

        except Exception as erro:

            print(

                f"\nErro no modelo {tipo}: ",

                erro
            )

    if not modelos:

        print(
            "Nenhum modelo foi gerado."
        )

        return

    plotter = pv.Plotter(

        shape=(len(modelos), 3),

        window_size=(1600, 950)
    )

    for linha, (tipo, malhas) in enumerate(

        modelos.items()
    ):

        m1, m2 = malhas

        nome = tipo.capitalize()

        # Modelo montado

        plotter.subplot(linha, 0)

        visualizar_modelo(

            plotter,

            m1,

            m2,

            f"{nome} - Montado"
        )

        # Modelo explodido

        plotter.subplot(linha, 1)

        visualizar_modelo(

            plotter,

            m1,

            m2,

            f"{nome} - Explodido",

            explodido=True
        )

        # Qualidade dos triangulos

        plotter.subplot(linha, 2)

        visualizar_modelo(

            plotter,

            m1,

            m2,

            f"{nome} - Qualidade",

            qualidade=True
        )

    plotter.show()


if __name__ == "__main__":

    main()