from pathlib import Path
import time
import json

import numpy as np
import pyvista as pv

from modelos.modelo_voronoi import (
    gerar_modelo_voronoi
)

from validation import analisar_malha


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


def mostrar_resultados(dados):

    print("\n" + "=" * 55)

    print(
        "MODELO:",
        dados["tipo"].upper()
    )

    print("=" * 55)

    campos = [

        ("Comprimento", "comprimento", "mm"),

        ("Vertices", "vertices", ""),

        ("Faces", "faces", ""),

        ("Aberturas Voronoi", "n_aberturas", ""),

        ("Volume solido", "volume_solido", "cm3"),

        ("Volume vazado", "volume", "cm3"),

        ("Economia de material", "economia", "%"),

        ("Massa solida", "massa_solida", "g"),

        ("Massa vazada", "massa_vazada", "g"),

        ("Reducao de massa", "reducao_massa", "g"),

        ("Area vazada 2D", "area_vazada", "%"),

        ("Qualidade media", "qualidade_media", ""),

        ("Tempo de geracao", "tempo", "s")
    ]

    for nome, chave, unidade in campos:

        valor = dados[chave]

        print(
            f"{nome}: {valor:.4f} {unidade}"
        )

    print(
        "Validacao basica:",
        dados["valida"]
    )

    print(
        "Validacao avancada:",
        dados["aprovada"]
    )


def exportar_modelo(
    metade_1,
    metade_2,
    dados
):

    pasta = (

        Path("resultados_anatomicos")

        / dados["tipo"]
    )

    pasta.mkdir(

        parents=True,

        exist_ok=True
    )

    # Relatorio JSON

    with open(

        pasta / "relatorio.json",

        "w",

        encoding="utf-8"

    ) as arquivo:

        json.dump(

            dados,

            arquivo,

            indent=4,

            ensure_ascii=False,

            default=lambda x: (
                x.item()
                if isinstance(x, np.generic)
                else str(x)
            )
        )

    if not dados["aprovada"]:

        print(
            "Malha invalida. "
            "Exportacao STL cancelada."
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
        "Arquivos exportados em:",
        pasta
    )


def executar_modelo(
    tipo,
    parametros,
    n_pontos
):

    inicio = time.perf_counter()

    metade_1, metade_2, dados = (

        gerar_modelo_voronoi(

            tipo=tipo,

            parametros_anatomicos=parametros,

            n_pontos=n_pontos,

            parede=3,

            margem=6,

            espessura=3,

            folga=2,

            separacao=4,

            protecao_polegar=5,

            reservar_fixacoes=True,

            quantidade_fixacoes=3,

            area_maxima=4,

            densidade=1.24
        )
    )

    dados["tempo"] = (

        time.perf_counter() - inicio
    )

    # ==================================
    # VALIDACAO AVANCADA
    # ==================================

    analise_1 = analisar_malha(
        metade_1
    )

    analise_2 = analisar_malha(
        metade_2
    )

    # Media ponderada pela quantidade
    # de triangulos de cada metade

    faces_1 = len(
        metade_1.faces
    )

    faces_2 = len(
        metade_2.faces
    )

    qualidade_media = (

        analise_1["qualidade_media"]
        * faces_1

        + analise_2["qualidade_media"]
        * faces_2

    ) / (faces_1 + faces_2)

    dados["qualidade_media"] = float(
        qualidade_media
    )

    dados["analise_metade_1"] = (
        analise_1
    )

    dados["analise_metade_2"] = (
        analise_2
    )

    dados["aprovada"] = bool(

        dados["valida"]

        and analise_1["aprovada"]

        and analise_2["aprovada"]
    )

    mostrar_resultados(
        dados
    )

    exportar_modelo(

        metade_1,

        metade_2,

        dados
    )

    return metade_1, metade_2, dados


def adicionar_modelo(

    plotter,

    metade_1,

    metade_2,

    titulo,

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

    plotter.add_mesh(

        converter_pyvista(m1),

        color="#36a9ae",

        smooth_shading=True
    )

    plotter.add_mesh(

        converter_pyvista(m2),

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

    # ==================================
    # MODELO DO RADIO
    # ==================================

    parametros_radio = {

        "comprimento_antebraco": 180,

        "comprimento_palmar": 50,

        "largura_superior": 80,

        "profundidade_superior": 60,

        "largura_punho": 50,

        "profundidade_punho": 35,

        "largura_palma": 75,

        "profundidade_palma": 28,

        "lateralidade": "direito"
    }

    r1, r2, dados_radio = executar_modelo(

        tipo="radio",

        parametros=parametros_radio,

        n_pontos=35
    )

    # ==================================
    # MODELO DO COTOVELO
    # ==================================

    parametros_cotovelo = {

        "comprimento_braco": 100,

        "comprimento_antebraco": 180,

        "comprimento_palmar": 50,

        "raio_curvatura": 60,

        "angulo_flexao": 90,

        "lateralidade": "direito"
    }

    c1, c2, dados_cotovelo = executar_modelo(

        tipo="cotovelo",

        parametros=parametros_cotovelo,

        n_pontos=70
    )

    # ==================================
    # VISUALIZACAO
    # ==================================

    plotter = pv.Plotter(

        shape=(2, 2),

        window_size=(1400, 950)
    )

    # Radio montado

    plotter.subplot(0, 0)

    adicionar_modelo(

        plotter,

        r1,

        r2,

        "Radio - Montado"
    )

    # Radio explodido

    plotter.subplot(0, 1)

    adicionar_modelo(

        plotter,

        r1,

        r2,

        "Radio - Vista explodida",

        explodido=True,

        deslocamento=45
    )

    # Cotovelo montado

    plotter.subplot(1, 0)

    adicionar_modelo(

        plotter,

        c1,

        c2,

        "Cotovelo - Montado"
    )

    # Cotovelo explodido

    plotter.subplot(1, 1)

    adicionar_modelo(

        plotter,

        c1,

        c2,

        "Cotovelo - Vista explodida",

        explodido=True,

        deslocamento=65
    )

    plotter.show()


if __name__ == "__main__":
    main()