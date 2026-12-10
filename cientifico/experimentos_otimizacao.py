from pathlib import Path

import pandas as pd

from fabricacao.otimizacao_unificada import (
    otimizar_modelo
)


def comparar_otimizadores(
    malha,
    nome_modelo,
    mesa=(220, 220, 250),
    margem=2,
    repeticoes=3
):

    if repeticoes < 1:

        raise ValueError(
            "Quantidade de repeticoes invalida."
        )

    registros = []

    configuracoes = [
        ("original", 30),
        ("rapido", 30),
        ("avancado", 60),
        ("avancado", 30),
        ("avancado", 15)
    ]

    for metodo, passo in configuracoes:

        for repeticao in range(
            1,
            repeticoes + 1
        ):

            registro = {
                "modelo": nome_modelo,
                "metodo": metodo,
                "passo": (
                    passo
                    if metodo == "avancado"
                    else None
                ),
                "repeticao": repeticao,
                "aprovada": False,
                "erro": None
            }

            try:

                modelo, dados = otimizar_modelo(
                    malha,
                    metodo=metodo,
                    mesa=mesa,
                    margem=margem,
                    passo_global=passo
                )

                melhor = (
                    dados.get("melhor_orientacao")
                    or {}
                )

                registro.update({
                    "encontrou_orientacao": dados.get(
                        "encontrou_orientacao",
                        False
                    ),
                    "altura_mm": melhor.get(
                        "altura_mm"
                    ),
                    "percentual_critico": melhor.get(
                        "percentual_critico"
                    ),
                    "area_critica_mm2": melhor.get(
                        "area_critica_mm2"
                    ),
                    "custo": melhor.get(
                        "custo"
                    ),
                    "tempo_s": dados.get(
                        "tempo_s"
                    ),
                    "volume_preservado": dados.get(
                        "volume_preservado"
                    ),
                    "aprovada": dados.get(
                        "aprovada",
                        False
                    ),
                    "erro": dados.get(
                        "erro"
                    )
                })

            except Exception as erro:

                registro["erro"] = str(
                    erro
                )

            registros.append(
                registro
            )

            print(
                nome_modelo,
                metodo,
                passo,
                repeticao,
                registro["aprovada"]
            )

    return pd.DataFrame(
        registros
    )


def salvar_comparacao(
    tabela,
    pasta="resultados_otimizacao"
):

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    tabela.to_csv(
        pasta / "comparacao_otimizadores.csv",
        index=False,
        encoding="utf-8-sig"
    )

    aprovadas = tabela[
        tabela["aprovada"] == True
    ].copy()

    aprovadas["passo"] = (
        aprovadas["passo"]
        .fillna(0)
    )

    metricas = [
        "altura_mm",
        "percentual_critico",
        "custo",
        "tempo_s"
    ]

    for metrica in metricas:

        if metrica not in aprovadas.columns:

            aprovadas[metrica] = float("nan")

    resumo = aprovadas.groupby(
        ["modelo", "metodo", "passo"]
    )[metricas].agg(
        ["mean", "std", "count"]
    )

    resumo.columns = [
        "_".join(coluna)
        for coluna in resumo.columns
    ]

    resumo = resumo.reset_index()

    resumo.to_csv(
        pasta / "resumo_otimizadores.csv",
        index=False,
        encoding="utf-8-sig"
    )

    return resumo