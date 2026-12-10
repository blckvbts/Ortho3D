import argparse
from pathlib import Path

from cientifico.analise_cientifica import (
    carregar_resultados,
    exportar_analise
)

from cientifico.graficos_cientificos import (
    gerar_graficos_cientificos
)


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Analise cientifica dos "
            "experimentos Ortho3D"
        )
    )

    parser.add_argument(
        "arquivo",
        help="Arquivo CSV dos experimentos"
    )

    parser.add_argument(
        "--saida",
        default="resultados_cientificos"
    )

    argumentos = parser.parse_args()

    tabela = carregar_resultados(
        argumentos.arquivo
    )

    pasta = Path(
        argumentos.saida
    )

    resultado = exportar_analise(
        tabela,
        pasta
    )

    graficos = gerar_graficos_cientificos(
        tabela,
        pasta / "graficos"
    )

    print("\n" + "=" * 60)

    print("ANALISE CIENTIFICA - ORTHO3D")

    print("=" * 60)

    print(
        "\nTotal de experimentos:",
        len(tabela)
    )

    print(
        "\nResultados por status:"
    )

    print(
        tabela["status"].value_counts()
    )

    print(
        "\nTaxas de aprovacao:"
    )

    print(
        resultado["taxas"].to_string(
            index=False
        )
    )

    print(
        "\nGraficos gerados:",
        len(graficos)
    )

    print(
        "\nPasta de resultados:",
        pasta.resolve()
    )


if __name__ == "__main__":

    main()