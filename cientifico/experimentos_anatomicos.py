
import json
import time
from pathlib import Path
from datetime import datetime
from copy import deepcopy

import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from modelos.modelo_voronoi import gerar_modelo_voronoi
from modelos.validacao_anatomica import validar_ortese


# ==========================================
# CONFIGURACOES GERAIS
# ==========================================

SEMENTES = [42, 142, 242]

PASTA_PROJETO = Path(__file__).resolve().parent

PASTA_RESULTADOS = (
    PASTA_PROJETO / "resultados_anatomicos"
)


# ==========================================
# PARAMETROS DE REFERENCIA
# ==========================================

PARAMETROS_RADIO = {

    "tipo": "radio",

    "parametros_anatomicos": {

        "comprimento_antebraco": 180,
        "comprimento_palmar": 50,

        "largura_superior": 80,
        "profundidade_superior": 60,

        "largura_punho": 50,
        "profundidade_punho": 35,

        "largura_palma": 75,
        "profundidade_palma": 28,

        "lateralidade": "direito"
    },

    "folga": 2,
    "espessura": 3,
    "separacao": 4,

    "n_pontos": 35,
    "parede": 3,
    "margem": 6,

    "area_maxima": 4,

    "reservar_fixacoes": True,
    "com_fechamento": True,

    "quantidade_fixacoes": 3,

    "densidade": 1.24
}


PARAMETROS_COTOVELO = {

    "tipo": "cotovelo",

    "parametros_anatomicos": {

        "comprimento_braco": 100,
        "comprimento_antebraco": 180,
        "comprimento_palmar": 50,

        "raio_curvatura": 60,
        "angulo_flexao": 90,

        "lateralidade": "direito"
    },

    "folga": 2,
    "espessura": 3,
    "separacao": 4,

    "n_pontos": 70,
    "parede": 3,
    "margem": 6,

    "area_maxima": 4,

    "reservar_fixacoes": True,
    "com_fechamento": True,

    "quantidade_fixacoes": 4,

    "densidade": 1.24
}


# ==========================================
# CRIACAO DAS CONFIGURACOES
# ==========================================

def criar_configuracoes(tipo):

    if tipo == "radio":

        base = deepcopy(PARAMETROS_RADIO)

        variacoes = {

            "n_pontos": [20, 50],
            "espessura": [2, 4],
            "parede": [2, 4],
            "area_maxima": [1, 16],
            "quantidade_fixacoes": [2, 4]
        }

    elif tipo == "cotovelo":

        base = deepcopy(PARAMETROS_COTOVELO)

        variacoes = {

            "n_pontos": [40, 100],
            "espessura": [2, 4],
            "parede": [2, 4],
            "area_maxima": [1, 16],
            "quantidade_fixacoes": [3, 5],
            "angulo_flexao": [60, 120]
        }

    else:

        raise ValueError("Tipo de modelo invalido.")

    configuracoes = [

        {
            "nome": f"{tipo}_referencia",
            "variavel": "referencia",
            "valor": None,
            "parametros": deepcopy(base)
        }
    ]

    for variavel, valores in variacoes.items():

        for valor in valores:

            parametros = deepcopy(base)

            if variavel == "angulo_flexao":

                parametros[
                    "parametros_anatomicos"
                ][variavel] = valor

            else:

                parametros[variavel] = valor

            configuracoes.append({

                "nome": (
                    f"{tipo}_{variavel}_{valor}"
                ),

                "variavel": variavel,
                "valor": valor,

                "parametros": parametros
            })

    return configuracoes


# ==========================================
# SERIALIZACAO JSON
# ==========================================

def converter_json(objeto):

    if isinstance(objeto, np.generic):
        return objeto.item()

    if isinstance(objeto, np.ndarray):
        return objeto.tolist()

    if isinstance(objeto, Path):
        return str(objeto)

    raise TypeError(
        f"Tipo nao serializavel: {type(objeto)}"
    )


def salvar_json(arquivo, dados):

    with open(
        arquivo,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(

            dados,
            f,

            indent=4,
            ensure_ascii=False,

            default=converter_json
        )


# ==========================================
# EXECUCAO DE UM EXPERIMENTO
# ==========================================

def executar_teste(
    configuracao,
    semente,
    pasta,
    exportar_stl=False
):

    parametros = deepcopy(
        configuracao["parametros"]
    )

    parametros["semente"] = semente

    tipo = parametros["tipo"]

    identificador = (
        f"{configuracao['nome']}_s{semente}"
    )

    pasta_teste = pasta / identificador

    pasta_teste.mkdir(
        parents=True,
        exist_ok=True
    )

    resultado = {

        "teste": identificador,

        "configuracao": configuracao["nome"],

        "tipo": tipo,

        "variavel": configuracao["variavel"],
        "valor": configuracao["valor"],

        "semente": semente,

        "pontos": parametros["n_pontos"],
        "espessura": parametros["espessura"],
        "parede": parametros["parede"],

        "area_maxima": parametros["area_maxima"],

        "fixacoes": parametros[
            "quantidade_fixacoes"
        ],

        "angulo": parametros[
            "parametros_anatomicos"
        ].get("angulo_flexao"),

        "vertices": None,
        "faces": None,

        "volume_solido": None,
        "volume_vazado": None,

        "massa": None,
        "economia": None,
        "area_vazada": None,

        "qualidade_media": None,
        "qualidade_minima": None,

        "tempo_geracao": None,
        "tempo_validacao": None,
        "tempo_total": None,

        "autointersecoes": None,
        "interferencia": None,

        "verificacao_completa": False,
        "aprovada": False,

        "status": "ERRO",
        "erro": ""
    }

    inicio_total = time.perf_counter()

    dados = None
    validacao = None

    try:

        # ==================================
        # GERACAO DO MODELO
        # ==================================

        inicio = time.perf_counter()

        metade_1, metade_2, dados = (
            gerar_modelo_voronoi(
                **parametros
            )
        )

        resultado["tempo_geracao"] = (
            time.perf_counter() - inicio
        )

        resultado.update({

            "vertices": dados["vertices"],
            "faces": dados["faces"],

            "volume_solido": dados[
                "volume_solido"
            ],

            "volume_vazado": dados["volume"],

            "massa": dados["massa_vazada"],

            "economia": dados["economia"],

            "area_vazada": dados["area_vazada"]
        })

        # ==================================
        # VALIDACAO DAS MALHAS
        # ==================================

        inicio = time.perf_counter()

        validacao = validar_ortese(
            metade_1,
            metade_2
        )

        resultado["tempo_validacao"] = (
            time.perf_counter() - inicio
        )

        analise_1 = validacao[
            "metade_1"
        ]["analise"]

        analise_2 = validacao[
            "metade_2"
        ]["analise"]

        avancada_1 = validacao[
            "metade_1"
        ]["validacao_avancada"]

        avancada_2 = validacao[
            "metade_2"
        ]["validacao_avancada"]

        interferencia = validacao[
            "interferencia"
        ]

        resultado["qualidade_media"] = (
            validacao["qualidade_media"]
        )

        resultado["qualidade_minima"] = min(

            analise_1["qualidade_minima"],
            analise_2["qualidade_minima"]
        )

        auto_1 = avancada_1.get(
            "autointersecoes"
        )

        auto_2 = avancada_2.get(
            "autointersecoes"
        )

        if auto_1 is True or auto_2 is True:

            resultado["autointersecoes"] = True

        elif auto_1 is False and auto_2 is False:

            resultado["autointersecoes"] = False

        resultado["interferencia"] = (
            interferencia.get("interferencia")
        )

        completa = bool(
            validacao["verificacao_completa"]
        )

        aprovada = bool(

            dados["valida"]

            and validacao["aprovada"]

            and completa
        )

        resultado["verificacao_completa"] = (
            completa
        )

        resultado["aprovada"] = aprovada

        if aprovada:

            resultado["status"] = "APROVADA"

        elif not completa:

            resultado["status"] = "INCOMPLETA"

        else:

            resultado["status"] = "REPROVADA"

        # ==================================
        # EXPORTACAO OPCIONAL
        # ==================================

        if aprovada and exportar_stl:

            metade_1.export(

                str(
                    pasta_teste / "metade_1.stl"
                )
            )

            metade_2.export(

                str(
                    pasta_teste / "metade_2.stl"
                )
            )

    except Exception as erro:

        resultado["status"] = "ERRO"

        resultado["aprovada"] = False

        resultado["erro"] = str(erro)

    resultado["tempo_total"] = (

        time.perf_counter() - inicio_total
    )

    # ======================================
    # RELATORIO INDIVIDUAL
    # ======================================

    salvar_json(

        pasta_teste / "relatorio.json",

        {

            "parametros": parametros,

            "resultado": resultado,

            "dados_geometricos": dados,

            "validacao": validacao
        }
    )

    return resultado


# ==========================================
# RESUMO ESTATISTICO
# ==========================================

def gerar_resumo(tabela):

    aprovados = tabela[
        tabela["aprovada"] == True
    ].copy()

    if aprovados.empty:

        return pd.DataFrame()

    resumo = aprovados.groupby(

        ["tipo", "configuracao"],

        as_index=False

    ).agg(

        repeticoes=("teste", "count"),

        economia_media=("economia", "mean"),

        economia_desvio=("economia", "std"),

        massa_media=("massa", "mean"),

        massa_desvio=("massa", "std"),

        qualidade_media=(
            "qualidade_media", "mean"
        ),

        qualidade_desvio=(
            "qualidade_media", "std"
        ),

        faces_media=("faces", "mean"),

        tempo_geracao_medio=(
            "tempo_geracao", "mean"
        ),

        tempo_validacao_medio=(
            "tempo_validacao", "mean"
        )
    )

    return resumo


# ==========================================
# GERACAO DOS GRAFICOS
# ==========================================

def gerar_graficos(tabela, pasta):

    pasta_graficos = pasta / "graficos"

    pasta_graficos.mkdir(
        parents=True,
        exist_ok=True
    )

    aprovados = tabela[
        tabela["aprovada"] == True
    ]

    if aprovados.empty:

        return

    indicadores = {

        "economia": "Economia de material (%)",

        "massa": "Massa estimada (g)",

        "qualidade_media": "Qualidade media",

        "faces": "Numero de faces",

        "tempo_geracao": "Tempo de geracao (s)",

        "tempo_validacao": "Tempo de validacao (s)"
    }

    variaveis = {

        "pontos": "Pontos de Voronoi",

        "espessura": "Espessura (mm)",

        "parede": "Parede do Voronoi (mm)",

        "area_maxima": "Area maxima (mm2)",

        "fixacoes": "Quantidade de fixacoes",

        "angulo": "Angulo de flexao (graus)"
    }

    correspondencia = {

        "pontos": "n_pontos",

        "espessura": "espessura",

        "parede": "parede",

        "area_maxima": "area_maxima",

        "fixacoes": "quantidade_fixacoes",

        "angulo": "angulo_flexao"
    }

    for tipo in ["radio", "cotovelo"]:

        dados_tipo = aprovados[
            aprovados["tipo"] == tipo
        ]

        if dados_tipo.empty:

            continue

        for coluna, rotulo in variaveis.items():

            if tipo == "radio" and coluna == "angulo":

                continue

            variavel = correspondencia[coluna]

            # Seleciona apenas a referencia e
            # as variacoes do parametro analisado.

            dados = dados_tipo[

                dados_tipo["variavel"].isin(

                    ["referencia", variavel]
                )
            ]

            for indicador, eixo_y in indicadores.items():

                estatistica = dados.groupby(

                    coluna

                )[indicador].agg(

                    ["mean", "std", "count"]
                ).dropna(subset=["mean"])

                if estatistica.empty:

                    continue

                figura = Figure(
                    figsize=(8, 5)
                )

                FigureCanvasAgg(figura)

                ax = figura.add_subplot(111)

                ax.errorbar(

                    estatistica.index,

                    estatistica["mean"],

                    yerr=estatistica["std"].fillna(0),

                    marker="o",

                    linewidth=2,

                    capsize=5
                )

                ax.set_xlabel(rotulo)

                ax.set_ylabel(eixo_y)

                ax.set_title(

                    f"{tipo.upper()} - {eixo_y}"
                )

                ax.set_xticks(
                    estatistica.index
                )

                ax.grid(
                    True,
                    alpha=0.3
                )

                for x, linha in estatistica.iterrows():

                    ax.annotate(

                        f"n={int(linha['count'])}",

                        (x, linha["mean"]),

                        xytext=(0, 10),

                        textcoords="offset points",

                        ha="center"
                    )

                figura.tight_layout()

                figura.savefig(

                    pasta_graficos /
                    f"{tipo}_{coluna}_{indicador}.png",

                    dpi=180
                )

                figura.clear()


# ==========================================
# EXECUCAO GERAL
# ==========================================

def executar_experimentos_anatomicos(

    tipos=("radio", "cotovelo"),

    sementes=None,

    exportar_stl=False,

    callback=None,

    pasta_saida=None
):

    if sementes is None:

        sementes = SEMENTES

    sementes = list(sementes)

    if not sementes:

        raise ValueError(
            "Informe pelo menos uma semente."
        )

    configuracoes = []

    for tipo in tipos:

        configuracoes.extend(
            criar_configuracoes(tipo)
        )

    total = len(configuracoes) * len(sementes)

    if total == 0:

        raise ValueError(
            "Nenhum experimento selecionado."
        )

    if pasta_saida is None:

        pasta_saida = PASTA_RESULTADOS

    pasta = Path(pasta_saida) / (

        datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )
    )

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    resultados = []

    atual = 0

    inicio = time.perf_counter()

    for configuracao in configuracoes:

        for semente in sementes:

            atual += 1

            mensagem = (

                f"[{atual}/{total}] "

                f"{configuracao['nome']} "

                f"| Semente: {semente}"
            )

            print(mensagem, flush=True)

            if callback:

                callback(
                    atual - 1,
                    total,
                    mensagem
                )

            resultado = executar_teste(

                configuracao,

                semente,

                pasta,

                exportar_stl
            )

            resultados.append(resultado)

            mensagem_resultado = (

                f"Resultado: {resultado['status']}"
            )

            print(
                mensagem_resultado,
                flush=True
            )

            # Salva a tabela a cada teste.
            # Assim, os resultados anteriores
            # permanecem registrados.

            pd.DataFrame(resultados).to_csv(

                pasta / "resultados.csv",

                sep=";",
                decimal=",",
                index=False,

                encoding="utf-8-sig"
            )

            if callback:

                callback(

                    atual,
                    total,

                    mensagem_resultado
                )

    tabela = pd.DataFrame(resultados)

    resumo = gerar_resumo(tabela)

    resumo.to_csv(

        pasta / "resumo_estatistico.csv",

        sep=";",
        decimal=",",
        index=False,

        encoding="utf-8-sig"
    )

    gerar_graficos(
        tabela,
        pasta
    )

    contagem = tabela[
        "status"
    ].value_counts().to_dict()

    salvar_json(

        pasta / "resumo_geral.json",

        {

            "total": total,

            "sementes": sementes,

            "tipos": list(tipos),

            "status": contagem,

            "tempo_total": (
                time.perf_counter() - inicio
            ),

            "metodologia": "OFAT",

            "finalidade": (
                "Avaliacao geometrica experimental. "
                "Nao constitui validacao clinica "
                "ou mecanica."
            )
        }
    )

    print(
        "\nExperimentos concluidos."
    )

    print(
        "Resultados em:",
        pasta
    )

    return tabela, resumo, pasta


# ==========================================
# EXECUCAO INDEPENDENTE
# ==========================================

if __name__ == "__main__":

    executar_experimentos_anatomicos()
