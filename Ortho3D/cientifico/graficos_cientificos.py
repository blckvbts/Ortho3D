from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from cientifico.analise_cientifica import (
    calcular_taxas,
    gerar_resumo_estatistico
)


def configurar_grafico():

    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.labelsize": 12,
        "figure.dpi": 120,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False
    })


def grafico_metrica(
    resumo,
    tipo,
    metrica,
    titulo,
    unidade,
    arquivo
):

    dados = resumo[
        (resumo["tipo"] == tipo)
        & (resumo["metrica"] == metrica)
    ].copy()

    if dados.empty:

        return False

    nomes = dados[
        "configuracao"
    ].astype(str).tolist()

    medias = dados[
        "media"
    ].to_numpy(dtype=float)

    desvios = dados[
        "desvio_padrao"
    ].to_numpy(dtype=float)

    posicoes = np.arange(
        len(nomes)
    )

    fig, ax = plt.subplots(
        figsize=(12, 6)
    )

    ax.bar(
        posicoes,
        medias,
        color="#3978A8",
        edgecolor="#234B68",
        alpha=0.85
    )

    validos = np.isfinite(
        desvios
    )

    if validos.any():

        ax.errorbar(
            posicoes[validos],
            medias[validos],
            yerr=desvios[validos],
            fmt="none",
            ecolor="#333333",
            capsize=4
        )

    ax.set_xticks(
        posicoes
    )

    ax.set_xticklabels(
        nomes,
        rotation=35,
        ha="right"
    )

    ax.set_title(
        titulo + " - " + tipo
    )

    ax.set_ylabel(
        unidade
    )

    ax.set_xlabel(
        "Configuracao experimental"
    )

    ax.grid(
        axis="y",
        alpha=0.2
    )

    fig.text(
        0.5,
        0.01,
        "Barras: media. Erro: desvio padrao amostral.",
        ha="center",
        fontsize=9
    )

    fig.tight_layout(
        rect=[0, 0.04, 1, 1]
    )

    fig.savefig(
        str(arquivo),
        bbox_inches="tight"
    )

    plt.close(fig)

    return True


def grafico_aprovacao(
    tabela,
    arquivo
):

    taxas = calcular_taxas(
        tabela
    )

    nomes = (
        taxas["tipo"].astype(str)
        + " - "
        + taxas["configuracao"].astype(str)
    )

    fig, ax = plt.subplots(
        figsize=(12, max(6, len(nomes) * 0.35))
    )

    categorias = [
        ("aprovadas", "#279C79", "Aprovadas"),
        ("reprovadas", "#DC4545", "Reprovadas"),
        ("incompletas", "#D49B39", "Incompletas"),
        ("erros", "#777777", "Erros")
    ]

    acumulado = np.zeros(
        len(taxas)
    )

    for coluna, cor, legenda in categorias:

        valores = (
            taxas[coluna]
            / taxas["total"]
            * 100
        ).to_numpy()

        ax.barh(
            nomes,
            valores,
            left=acumulado,
            color=cor,
            label=legenda
        )

        acumulado += valores

    ax.set_xlim(
        0, 100
    )

    ax.set_xlabel(
        "Percentual dos experimentos (%)"
    )

    ax.set_title(
        "Resultados da validacao geometrica"
    )

    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=2
    )

    fig.tight_layout()

    fig.savefig(
        str(arquivo),
        bbox_inches="tight"
    )

    plt.close(fig)


def grafico_economia_qualidade(
    tabela,
    arquivo
):

    aprovadas = tabela[
        tabela["status"] == "APROVADA"
    ]

    if aprovadas.empty:

        return False

    fig, ax = plt.subplots(
        figsize=(9, 6)
    )

    for tipo, grupo in aprovadas.groupby("tipo"):

        ax.scatter(
            grupo["economia"],
            grupo["qualidade_media"],
            label=tipo,
            alpha=0.75,
            s=50
        )

    ax.set_xlabel(
        "Economia de material (%)"
    )

    ax.set_ylabel(
        "Qualidade media dos triangulos"
    )

    ax.set_title(
        "Relacao entre economia e qualidade geometrica"
    )

    ax.set_ylim(
        0, 1.02
    )

    ax.grid(
        alpha=0.2
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(
        str(arquivo),
        bbox_inches="tight"
    )

    plt.close(fig)

    return True


def gerar_graficos_cientificos(
    tabela,
    pasta
):

    configurar_grafico()

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    resumo = gerar_resumo_estatistico(
        tabela
    )

    metricas = [
        (
            "economia",
            "Economia de material",
            "Economia (%)"
        ),
        (
            "massa",
            "Massa estimada",
            "Massa (g)"
        ),
        (
            "qualidade_media",
            "Qualidade geometrica",
            "Qualidade (0 a 1)"
        ),
        (
            "tempo_total",
            "Desempenho computacional",
            "Tempo (s)"
        ),
        (
            "faces",
            "Complexidade da malha",
            "Quantidade de faces"
        )
    ]

    arquivos = []

    for tipo in tabela["tipo"].unique():

        for metrica, titulo, unidade in metricas:

            arquivo = pasta / (
                f"{tipo}_{metrica}.png"
            )

            gerado = grafico_metrica(
                resumo,
                tipo,
                metrica,
                titulo,
                unidade,
                arquivo
            )

            if gerado:

                arquivos.append(
                    str(arquivo)
                )

    arquivo = pasta / "taxa_aprovacao.png"

    grafico_aprovacao(
        tabela,
        arquivo
    )

    arquivos.append(
        str(arquivo)
    )

    arquivo = pasta / "economia_qualidade.png"

    if grafico_economia_qualidade(
        tabela,
        arquivo
    ):

        arquivos.append(
            str(arquivo)
        )

    return arquivos