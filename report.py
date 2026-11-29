
import json
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path


# ======================================
# RELATORIO INDIVIDUAL
# ======================================

def salvar_relatorio(
    parametros,
    dados,
    validacao_1,
    validacao_2,
    tempo,
    pasta="resultados"
):

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    relatorio = {

        "parametros": parametros,

        "geometria": dados,

        "validacao_metade_1":
            validacao_1,

        "validacao_metade_2":
            validacao_2,

        "tempo_processamento_s":
            float(tempo)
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
            ensure_ascii=False
        )

    with open(

        pasta / "relatorio.txt",

        "w",

        encoding="utf-8"

    ) as arquivo:

        arquivo.write(
            "ORTHO3D - RELATORIO TECNICO\n"
        )

        arquivo.write(
            "=" * 40 + "\n\n"
        )

        for secao, valores in relatorio.items():

            arquivo.write(
                secao.upper() + "\n"
            )

            if isinstance(valores, dict):

                for chave, valor in valores.items():

                    arquivo.write(
                        f"{chave}: {valor}\n"
                    )

            else:

                arquivo.write(
                    f"{valores}\n"
                )

            arquivo.write("\n")

        arquivo.write(
            "Prototipo academico experimental.\n"
        )

        arquivo.write(
            "Sem validacao mecanica ou clinica.\n"
        )


# ======================================
# RELATORIO DOS EXPERIMENTOS
# ======================================

def salvar_experimentos(
    resultados,
    pasta="resultados"
):

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    tabela = pd.DataFrame(resultados)

    tabela.to_csv(

        pasta / "experimentos.csv",

        index=False,

        sep=";",

        decimal=",",

        encoding="utf-8-sig"
    )

    return tabela


# ======================================
# GRAFICOS COMPARATIVOS
# ======================================

def gerar_graficos(
    tabela,
    pasta="resultados"
):

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    configuracoes = [

        (
            "volume_vazado",
            "Volume de material",
            "Volume (cm3)",
            "volume.png"
        ),

        (
            "economia",
            "Economia de material",
            "Economia (%)",
            "economia.png"
        ),

        (
            "qualidade_media",
            "Qualidade media dos triangulos",
            "Qualidade",
            "qualidade.png"
        ),

        (
            "tempo",
            "Tempo de processamento",
            "Tempo (s)",
            "tempo.png"
        ),

        (
            "faces",
            "Complexidade da malha",
            "Quantidade de faces",
            "faces.png"
        ),

        (
            "massa",
            "Massa estimada",
            "Massa (g)",
            "massa.png"
        )
    ]

    for coluna, titulo, eixo_y, nome in configuracoes:

        fig, ax = plt.subplots(
            figsize=(10, 6)
        )

        ax.bar(
            tabela["teste"],
            tabela[coluna],
            color="#218e98"
        )

        ax.set_title(titulo)

        ax.set_xlabel("Experimento")

        ax.set_ylabel(eixo_y)

        ax.grid(
            axis="y",
            alpha=0.2
        )

        if coluna == "qualidade_media":
            ax.set_ylim(0, 1)

        plt.tight_layout()

        fig.savefig(

            pasta / nome,

            dpi=300,

            bbox_inches="tight"
        )

        plt.close(fig)
