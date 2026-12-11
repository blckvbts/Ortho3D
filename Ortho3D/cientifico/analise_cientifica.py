from pathlib import Path

import numpy as np
import pandas as pd


METRICAS = [
    "economia",
    "massa",
    "qualidade_media",
    "qualidade_minima",
    "vertices",
    "faces",
    "tempo_geracao",
    "tempo_validacao",
    "tempo_total"
]


STATUS_VALIDOS = [
    "APROVADA",
    "REPROVADA",
    "INCOMPLETA",
    "ERRO"
]


# ============================================================
# CARREGAMENTO DOS RESULTADOS
# ============================================================

def carregar_resultados(arquivo):

    arquivo = Path(arquivo)

    if not arquivo.exists():

        raise FileNotFoundError(
            str(arquivo)
        )

    tabela = pd.read_csv(
        arquivo
    )

    return validar_resultados(
        tabela
    )


# ============================================================
# VALIDACAO DOS DADOS EXPERIMENTAIS
# ============================================================

def validar_resultados(tabela):

    tabela = tabela.copy()

    obrigatorias = [
        "tipo",
        "configuracao",
        "semente",
        "status",
        "economia",
        "massa",
        "qualidade_media",
        "tempo_total"
    ]

    ausentes = [
        coluna
        for coluna in obrigatorias
        if coluna not in tabela.columns
    ]

    if ausentes:

        raise ValueError(
            "Colunas ausentes: "
            + ", ".join(ausentes)
        )

    if tabela.empty:

        raise ValueError(
            "Tabela experimental vazia."
        )

    tabela["status"] = (
        tabela["status"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    invalidos = tabela.loc[
        ~tabela["status"].isin(
            STATUS_VALIDOS
        )
    ]

    if not invalidos.empty:

        raise ValueError(
            "Existem status desconhecidos."
        )

    identificadores = [
        "tipo",
        "configuracao",
        "semente"
    ]

    if tabela.duplicated(
        subset=identificadores
    ).any():

        raise ValueError(
            "Existem experimentos duplicados."
        )

    for metrica in METRICAS:

        if metrica in tabela.columns:

            tabela[metrica] = pd.to_numeric(
                tabela[metrica],
                errors="coerce"
            )

    aprovadas = tabela[
        tabela["status"] == "APROVADA"
    ]

    for metrica in METRICAS:

        if metrica not in aprovadas.columns:

            continue

        valores = aprovadas[metrica]

        if not np.isfinite(
            valores.to_numpy(dtype=float)
        ).all():

            raise ValueError(
                "Valores invalidos em "
                + metrica
            )

    if not aprovadas.empty:

        if not aprovadas["economia"].between(
            0, 100
        ).all():

            raise ValueError(
                "Economia fora dos limites."
            )

        if not aprovadas[
            "qualidade_media"
        ].between(0, 1).all():

            raise ValueError(
                "Qualidade fora dos limites."
            )

        if (
            aprovadas["massa"] <= 0
        ).any():

            raise ValueError(
                "Massa invalida."
            )

        if (
            aprovadas["tempo_total"] < 0
        ).any():

            raise ValueError(
                "Tempo invalido."
            )

    return tabela


# ============================================================
# ESTATISTICAS DESCRITIVAS
# ============================================================

def calcular_estatisticas(valores):

    valores = np.asarray(
        valores,
        dtype=float
    )

    valores = valores[
        np.isfinite(valores)
    ]

    n = len(valores)

    if n == 0:

        return {
            "n": 0,
            "media": np.nan,
            "mediana": np.nan,
            "variancia": np.nan,
            "desvio_padrao": np.nan,
            "minimo": np.nan,
            "maximo": np.nan,
            "cv_percentual": np.nan
        }

    media = float(
        np.mean(valores)
    )

    variancia = (
        float(np.var(valores, ddof=1))
        if n > 1
        else np.nan
    )

    desvio = (
        float(np.std(valores, ddof=1))
        if n > 1
        else np.nan
    )

    cv = (
        desvio / media * 100
        if media > 0 and n > 1
        else np.nan
    )

    return {
        "n": n,
        "media": media,
        "mediana": float(
            np.median(valores)
        ),
        "variancia": variancia,
        "desvio_padrao": desvio,
        "minimo": float(
            np.min(valores)
        ),
        "maximo": float(
            np.max(valores)
        ),
        "cv_percentual": cv
    }


# ============================================================
# TAXA DE APROVACAO
# ============================================================

def calcular_taxas(tabela):

    registros = []

    grupos = tabela.groupby(
        ["tipo", "configuracao"]
    )

    for (tipo, configuracao), grupo in grupos:

        total = len(grupo)

        aprovadas = int(
            (grupo["status"] == "APROVADA").sum()
        )

        reprovadas = int(
            (grupo["status"] == "REPROVADA").sum()
        )

        incompletas = int(
            (grupo["status"] == "INCOMPLETA").sum()
        )

        erros = int(
            (grupo["status"] == "ERRO").sum()
        )

        registros.append({
            "tipo": tipo,
            "configuracao": configuracao,
            "total": total,
            "aprovadas": aprovadas,
            "reprovadas": reprovadas,
            "incompletas": incompletas,
            "erros": erros,
            "taxa_aprovacao": (
                aprovadas / total * 100
            )
        })

    return pd.DataFrame(
        registros
    )


# ============================================================
# RESUMO ESTATISTICO POR CONFIGURACAO
# ============================================================

def gerar_resumo_estatistico(tabela):

    registros = []

    aprovadas = tabela[
        tabela["status"] == "APROVADA"
    ]

    grupos = aprovadas.groupby(
        ["tipo", "configuracao"]
    )

    for (tipo, configuracao), grupo in grupos:

        for metrica in METRICAS:

            if metrica not in grupo.columns:

                continue

            estatisticas = calcular_estatisticas(
                grupo[metrica]
            )

            registros.append({
                "tipo": tipo,
                "configuracao": configuracao,
                "metrica": metrica,
                **estatisticas
            })

    colunas = [
        "tipo",
        "configuracao",
        "metrica",
        "n",
        "media",
        "mediana",
        "variancia",
        "desvio_padrao",
        "minimo",
        "maximo",
        "cv_percentual"
    ]

    return pd.DataFrame(
        registros,
        columns=colunas
    )


# ============================================================
# COMPARACAO COM CONFIGURACAO DE REFERENCIA
# ============================================================

def comparar_referencia(
    tabela,
    referencias
):

    registros = []

    aprovadas = tabela[
        tabela["status"] == "APROVADA"
    ]

    for tipo, configuracao_ref in referencias.items():

        dados_tipo = aprovadas[
            aprovadas["tipo"] == tipo
        ]

        referencia = dados_tipo[
            dados_tipo["configuracao"]
            == configuracao_ref
        ]

        if referencia.empty:

            raise ValueError(
                "Referencia sem resultados "
                "aprovados: "
                + str(tipo)
            )

        grupos = dados_tipo.groupby(
            "configuracao"
        )

        for configuracao, grupo in grupos:

            if configuracao == configuracao_ref:

                continue

            for metrica in METRICAS:

                if metrica not in grupo.columns:

                    continue

                pares = grupo[
                    ["semente", metrica]
                ].merge(
                    referencia[
                        ["semente", metrica]
                    ],
                    on="semente",
                    suffixes=("_atual", "_ref")
                )

                if pares.empty:

                    continue

                atual = pares[
                    metrica + "_atual"
                ]

                ref = pares[
                    metrica + "_ref"
                ]

                diferencas = atual - ref

                media_atual = float(
                    atual.mean()
                )

                media_ref = float(
                    ref.mean()
                )

                variacao = (
                    (
                        media_atual - media_ref
                    ) / media_ref * 100
                    if media_ref != 0
                    else np.nan
                )

                registros.append({
                    "tipo": tipo,
                    "configuracao": configuracao,
                    "referencia": configuracao_ref,
                    "metrica": metrica,
                    "n_pares": len(pares),
                    "media_atual": media_atual,
                    "media_referencia": media_ref,
                    "diferenca_absoluta": float(
                        diferencas.mean()
                    ),
                    "variacao_percentual": variacao
                })

    return pd.DataFrame(registros)


# ============================================================
# EXPORTACAO DOS RESULTADOS
# ============================================================

def exportar_analise(
    tabela,
    pasta,
    referencias=None
):

    tabela = validar_resultados(
        tabela
    )

    pasta = Path(pasta)

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    taxas = calcular_taxas(
        tabela
    )

    resumo = gerar_resumo_estatistico(
        tabela
    )

    taxas.to_csv(
        pasta / "taxas_aprovacao.csv",
        index=False,
        encoding="utf-8-sig"
    )

    resumo.to_csv(
        pasta / "resumo_estatistico.csv",
        index=False,
        encoding="utf-8-sig"
    )

    tabela.to_csv(
        pasta / "resultados_validados.csv",
        index=False,
        encoding="utf-8-sig"
    )

    comparacoes = None

    if referencias:

        comparacoes = comparar_referencia(
            tabela,
            referencias
        )

        comparacoes.to_csv(
            pasta / "comparacao_referencia.csv",
            index=False,
            encoding="utf-8-sig"
        )

    return {
        "taxas": taxas,
        "resumo": resumo,
        "comparacoes": comparacoes,
        "pasta": str(pasta)
    }