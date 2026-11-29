import trimesh

from otimizacao_unificada import (
    otimizar_modelo
)


def executar():

    malha = trimesh.creation.box(
        extents=[40, 60, 180]
    )

    metodos = [
        "original",
        "rapido",
        "avancado"
    ]

    resultados = {}

    for metodo in metodos:

        print("\n" + "=" * 60)

        print(
            f"METODO: {metodo.upper()}"
        )

        modelo, dados = otimizar_modelo(
            malha,
            metodo=metodo,
            mesa=(220, 220, 250),
            margem=2,
            angulo_limite=45,
            peso_suporte=0.8,
            passo_global=30
        )

        if modelo is None:

            print(dados["erro"])

            continue

        orientacao = dados[
            "melhor_orientacao"
        ]

        print(
            "Dimensoes:",
            orientacao["dimensoes_mm"]
        )

        print(
            "Altura:",
            orientacao["altura_mm"]
        )

        print(
            "Superficie critica:",
            orientacao["percentual_critico"]
        )

        print(
            "Custo:",
            orientacao["custo"]
        )

        print(
            "Volume preservado:",
            dados["volume_preservado"]
        )

        print(
            "Aprovada:",
            dados["aprovada"]
        )

        print(
            "Tempo:",
            round(dados["tempo_s"], 4),
            "s"
        )

        resultados[metodo] = dados

    print("\n" + "=" * 60)

    print("COMPARACAO FINAL")

    for metodo, dados in resultados.items():

        custo = dados[
            "melhor_orientacao"
        ]["custo"]

        print(
            f"{metodo:12s} | "
            f"Custo: {custo:.6f} | "
            f"Tempo: {dados['tempo_s']:.4f} s"
        )


if __name__ == "__main__":

    executar()