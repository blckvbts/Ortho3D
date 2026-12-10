
import time

from pathlib import Path

from geometria.geometry import gerar_ortese

from geometria.validation import analisar_malha

from relatorios.report import (
    salvar_relatorio,
    salvar_experimentos,
    gerar_graficos
)


# ======================================
# PARAMETROS PADRAO
# ======================================

padrao = {

    "comprimento": 230,

    "largura_pulso": 50,

    "profundidade_pulso": 35,

    "largura_superior": 80,

    "profundidade_superior": 60,

    "folga": 2,

    "espessura": 3,

    "n_pontos": 25,

    "parede": 3,

    "margem": 6,

    "area_maxima": 4,

    "com_fixacao": True,

    "quantidade_fixacoes": 3,

    "separacao": 4,

    "densidade": 1.24
}


# ======================================
# CONFIGURACOES DOS EXPERIMENTOS
# ======================================

testes = [

    ("T1", {}),

    ("T2", {"n_pontos": 15}),

    ("T3", {"n_pontos": 50}),

    ("T4", {"parede": 2}),

    ("T5", {"parede": 4}),

    ("T6", {"espessura": 2}),

    ("T7", {"espessura": 4}),

    ("T8", {"area_maxima": 1}),

    ("T9", {"area_maxima": 16}),

    ("T10", {"com_fixacao": False})
]


# ======================================
# EXECUCAO DOS EXPERIMENTOS
# ======================================

def executar_experimentos():

    resultados = []

    pasta_principal = Path("resultados")

    pasta_principal.mkdir(
        exist_ok=True
    )

    for nome, alteracoes in testes:

        print(f"\nExecutando {nome}...")

        parametros = padrao.copy()

        parametros.update(alteracoes)

        try:

            inicio = time.perf_counter()

            metade_1, metade_2, dados = (
                gerar_ortese(**parametros)
            )

            tempo = (
                time.perf_counter() - inicio
            )

            validacao_1 = analisar_malha(
                metade_1
            )

            validacao_2 = analisar_malha(
                metade_2
            )

            total_faces = (

                validacao_1["faces"]

                + validacao_2["faces"]
            )

            qualidade_media = (

                validacao_1["qualidade_media"]
                * validacao_1["faces"]

                + validacao_2["qualidade_media"]
                * validacao_2["faces"]

            ) / total_faces

            aprovada = (

                dados["valida"]

                and validacao_1["aprovada"]

                and validacao_2["aprovada"]
            )

            resultado = {

                "teste": nome,

                "pontos":
                    parametros["n_pontos"],

                "parede":
                    parametros["parede"],

                "espessura":
                    parametros["espessura"],

                "area_maxima":
                    parametros["area_maxima"],

                "fixacao":
                    parametros["com_fixacao"],

                "vertices":
                    dados["vertices"],

                "faces":
                    dados["faces"],

                "volume_solido":
                    dados["volume_solido"],

                "volume_vazado":
                    dados["volume"],

                "economia":
                    dados["economia"],

                "massa":
                    dados["massa_vazada"],

                "area_vazada":
                    dados["area_vazada"],

                "qualidade_media":
                    qualidade_media,

                "tempo":
                    tempo,

                "aprovada":
                    aprovada,

                "erro": ""
            }

            pasta_teste = (
                pasta_principal / nome
            )

            pasta_teste.mkdir(
                exist_ok=True
            )

            salvar_relatorio(

                parametros,

                dados,

                validacao_1,

                validacao_2,

                tempo,

                pasta_teste
            )

            if aprovada:

                metade_1.export(

                    str(
                        pasta_teste
                        / "metade_1.stl"
                    )
                )

                metade_2.export(

                    str(
                        pasta_teste
                        / "metade_2.stl"
                    )
                )

            resultados.append(resultado)

            print(
                f"Tempo: {tempo:.3f} s"
            )

            print(
                f"Economia: "
                f"{dados['economia']:.2f}%"
            )

            print(
                f"Qualidade: "
                f"{qualidade_media:.4f}"
            )

            print(
                f"Aprovada: {aprovada}"
            )

        except Exception as erro:

            resultados.append({

                "teste": nome,

                "aprovada": False,

                "erro": str(erro)
            })

            print(f"Erro em {nome}: {erro}")

    tabela = salvar_experimentos(
        resultados
    )

    # Gera graficos somente dos testes
    # que passaram nas verificacoes

    tabela_valida = tabela[
        tabela["aprovada"] == True
    ]

    if not tabela_valida.empty:

        gerar_graficos(
            tabela_valida
        )

    print("\nExperimentos finalizados.")

    print(
        "Consulte a pasta resultados."
    )


if __name__ == "__main__":

    executar_experimentos()
