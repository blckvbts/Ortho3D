
import numpy as np
import trimesh
import pyvista as pv

from pathlib import Path

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from segmentacao import (

    cortar_por_plano,

    SegmentadorOrtese,

    exportar_segmentos
)


PASTA = Path(
    "resultados_segmentacao"
)

PASTA.mkdir(
    exist_ok=True
)


CORES = [

    "#218e98",

    "#668dc5",

    "#e4a34d",

    "#9b72c5",

    "#d95340",

    "#68ad79"
]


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


# ==========================================
# TESTE DE CORTE SIMPLES
# ==========================================

def testar_corte():

    caixa = trimesh.creation.box(

        extents=[100, 50, 40]
    )

    partes = cortar_por_plano(

        caixa,

        origem=[0, 0, 0],

        normal=[1, 0, 0]
    )

    assert len(partes) == 2

    volume_original = caixa.volume

    volume_final = sum(

        parte.volume

        for parte in partes
    )

    assert np.isclose(

        volume_original,

        volume_final
    )

    for parte in partes:

        assert parte.is_watertight

        assert parte.is_volume

        assert np.isclose(

            parte.volume,

            volume_original / 2
        )

    print(
        "Teste de corte: OK"
    )

    print(

        "Volume original:",

        volume_original,

        "mm3"
    )

    print(

        "Volume final:",

        volume_final,

        "mm3"
    )


# ==========================================
# VISUALIZACAO
# ==========================================

def visualizar(
    original,
    segmentos
):

    plotter = pv.Plotter(

        shape=(1, 3),

        window_size=(1500, 650)
    )

    # ORIGINAL

    plotter.subplot(0, 0)

    plotter.add_text(
        "Modelo original",
        font_size=12
    )

    plotter.add_mesh(

        converter_pyvista(original),

        color="#218e98"
    )

    plotter.add_axes()

    plotter.view_isometric()

    # SEGMENTOS MONTADOS

    plotter.subplot(0, 1)

    plotter.add_text(

        "Segmentos montados",

        font_size=12
    )

    for i, segmento in enumerate(
        segmentos
    ):

        plotter.add_mesh(

            converter_pyvista(

                segmento["original"]
            ),

            color=CORES[
                i % len(CORES)
            ]
        )

    plotter.add_axes()

    plotter.view_isometric()

    # VISTA EXPLODIDA

    plotter.subplot(0, 2)

    plotter.add_text(

        "Vista explodida",

        font_size=12
    )

    centro = original.bounds.mean(
        axis=0
    )

    for i, segmento in enumerate(
        segmentos
    ):

        malha = segmento[
            "original"
        ].copy()

        centro_segmento = (

            malha.bounds.mean(
                axis=0
            )
        )

        direcao = (

            centro_segmento - centro
        )

        norma = np.linalg.norm(
            direcao
        )

        if norma > 1e-8:

            malha.apply_translation(

                40 * direcao / norma
            )

        plotter.add_mesh(

            converter_pyvista(malha),

            color=CORES[
                i % len(CORES)
            ]
        )

    plotter.add_axes()

    plotter.view_isometric()

    plotter.show()


# ==========================================
# TESTE PRINCIPAL
# ==========================================

def main():

    testar_corte()

    print(
        "\nGerando ortese de cotovelo..."
    )

    metade_1, metade_2, dados = (

        gerar_modelo_voronoi(

            tipo="cotovelo",

            parametros_anatomicos={

                "comprimento_braco": 100,

                "comprimento_antebraco": 180,

                "comprimento_palmar": 50,

                "raio_curvatura": 60,

                "angulo_flexao": 90,

                "lateralidade": "direito"
            },

            n_pontos=70,

            quantidade_fixacoes=4
        )
    )

    # Impressora pequena para
    # favorecer um teste de segmentacao.

    segmentador = SegmentadorOrtese(

        mesa=(150, 150, 150),

        margem=2,

        max_segmentos=12,

        passo_angular=60
    )

    segmentos, relatorio = (

        segmentador.segmentar(

            metade_1,

            callback=lambda mensagem:

                print(
                    mensagem,
                    flush=True
                )
        )
    )

    print("\n" + "=" * 50)

    print("RESULTADOS")

    print("=" * 50)

    print(

        "Quantidade de segmentos:",

        relatorio[
            "quantidade_segmentos"
        ]
    )

    print(

        "Quantidade de cortes:",

        relatorio[
            "quantidade_cortes"
        ]
    )

    print(

        "Volume original:",

        relatorio[
            "volume_original_cm3"
        ],

        "cm3"
    )

    print(

        "Volume segmentado:",

        relatorio[
            "volume_segmentado_cm3"
        ],

        "cm3"
    )

    print(

        "Erro percentual:",

        relatorio[
            "erro_volume_percentual"
        ]
    )

    print(

        "Aprovacao geometrica:",

        relatorio["aprovada"]
    )

    for segmento in segmentos:

        dados = segmento["dados"]

        print(

            "\nSegmento:",

            dados["id"]
        )

        print(

            "Dimensoes:",

            np.round(

                dados["dimensoes_mm"],

                2
            )
        )

        print(

            "Aprovado:",

            dados["aprovada"]
        )

    if relatorio["aprovada"]:

        destino = exportar_segmentos(

            segmentos,

            relatorio,

            PASTA,

            prefixo="cotovelo"
        )

        print(

            "\nArquivos salvos em:",

            destino
        )

    else:

        print(

            "\nExportacao bloqueada pela "
            "validacao geometrica."
        )

    visualizar(

        metade_1,

        segmentos
    )


if __name__ == "__main__":

    main()
