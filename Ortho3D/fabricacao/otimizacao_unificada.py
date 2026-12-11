import time

import numpy as np
import trimesh

from fabricacao.preparacao import (
    analisar_suportes,
    estimar_filamento,
    verificar_fabricacao
)

from fabricacao.otimizacao_orientacao import (
    OtimizadorOrientacao
)


METODOS = (
    "original",
    "rapido",
    "avancado"
)


def validar_configuracao(
    mesa,
    margem,
    angulo_limite,
    peso_suporte
):

    mesa = np.asarray(
        mesa,
        dtype=float
    )

    if mesa.shape != (3,):

        raise ValueError(
            "A mesa deve possuir tres dimensoes."
        )

    if not np.all(np.isfinite(mesa)):

        raise ValueError(
            "Dimensoes invalidas."
        )

    if not np.isfinite(margem) or margem < 0:

        raise ValueError(
            "Margem invalida."
        )

    if np.any(mesa <= 2 * margem):

        raise ValueError(
            "Mesa insuficiente para a margem."
        )

    if not 0 < angulo_limite < 90:

        raise ValueError(
            "Angulo limite invalido."
        )

    if not 0 <= peso_suporte <= 1:

        raise ValueError(
            "Peso de suporte invalido."
        )

    return mesa


def posicionar_malha(malha):

    modelo = malha.copy()

    minimo = modelo.bounds[0]

    modelo.apply_translation(
        -minimo
    )

    return modelo


def avaliar_orientacao(
    malha,
    mesa,
    margem,
    angulo_limite,
    peso_suporte
):

    dimensoes = np.asarray(
        malha.extents,
        dtype=float
    )

    disponivel = (
        np.asarray(mesa)
        - 2 * margem
    )

    cabe = bool(
        np.all(
            dimensoes <= disponivel + 1e-6
        )
    )

    suportes = analisar_suportes(
        malha,
        angulo_limite=angulo_limite
    )

    percentual = float(
        suportes["percentual_critico"]
    )

    altura = float(
        dimensoes[2]
    )

    peso_altura = 1 - peso_suporte

    custo = (
        peso_suporte * percentual / 100
        +
        peso_altura * altura / disponivel[2]
    )

    return {
        "dimensoes_mm": dimensoes.tolist(),
        "altura_mm": altura,
        "percentual_critico": percentual,
        "area_critica_mm2": float(
            suportes["area_critica_mm2"]
        ),
        "cabe_na_impressora": cabe,
        "custo": float(custo)
    }


def gerar_rotacoes_rapidas():

    return [
        ("Original", 0, [1, 0, 0]),
        ("X +90", 90, [1, 0, 0]),
        ("X -90", -90, [1, 0, 0]),
        ("X 180", 180, [1, 0, 0]),
        ("Y +90", 90, [0, 1, 0]),
        ("Y -90", -90, [0, 1, 0])
    ]


def otimizar_rapido(
    malha,
    mesa,
    margem,
    angulo_limite,
    peso_suporte
):

    melhor_modelo = None
    melhor_resultado = None

    resultados = []

    for nome, angulo, eixo in gerar_rotacoes_rapidas():

        modelo = malha.copy()

        matriz = trimesh.transformations.rotation_matrix(
            np.deg2rad(angulo),
            eixo
        )

        modelo.apply_transform(
            matriz
        )

        modelo = posicionar_malha(
            modelo
        )

        dados = avaliar_orientacao(
            modelo,
            mesa,
            margem,
            angulo_limite,
            peso_suporte
        )

        dados["orientacao"] = nome

        resultados.append(dados)

        if not dados["cabe_na_impressora"]:

            continue

        if (
            melhor_resultado is None
            or dados["custo"]
            < melhor_resultado["custo"]
        ):

            melhor_modelo = modelo

            melhor_resultado = dados

    return (
        melhor_modelo,
        melhor_resultado,
        resultados
    )


def otimizar_modelo(
    malha,
    metodo="avancado",
    mesa=(220, 220, 250),
    margem=2,
    angulo_limite=45,
    peso_suporte=0.8,
    passo_global=30,
    densidade=1.24,
    diametro_filamento=1.75,
    preco_kg=100
):

    inicio = time.perf_counter()

    if metodo not in METODOS:

        raise ValueError(
            f"Metodo desconhecido: {metodo}"
        )

    if not isinstance(malha, trimesh.Trimesh):

        raise TypeError(
            "Malha invalida."
        )

    if (
        len(malha.vertices) == 0
        or len(malha.faces) == 0
    ):

        raise ValueError(
            "Malha vazia."
        )

    if not np.all(np.isfinite(malha.vertices)):

        raise ValueError(
            "Vertices invalidos."
        )

    if not malha.is_volume:

        raise ValueError(
            "A malha precisa representar um volume valido."
        )

    if not np.isfinite(densidade) or densidade <= 0:

        raise ValueError(
            "Densidade invalida."
        )

    if (
        not np.isfinite(diametro_filamento)
        or diametro_filamento <= 0
    ):

        raise ValueError(
            "Diametro de filamento invalido."
        )

    if not np.isfinite(preco_kg) or preco_kg < 0:

        raise ValueError(
            "Preco invalido."
        )

    mesa = validar_configuracao(
        mesa,
        margem,
        angulo_limite,
        peso_suporte
    )

    original = posicionar_malha(
        malha
    )

    dados_original = avaliar_orientacao(
        original,
        mesa,
        margem,
        angulo_limite,
        peso_suporte
    )

    modelo_final = None
    dados_final = None
    detalhes = {}

    if metodo == "original":

        if dados_original["cabe_na_impressora"]:

            modelo_final = original

            dados_final = dados_original.copy()

            dados_final["orientacao"] = "Original"

        detalhes["orientacoes_avaliadas"] = 1

    elif metodo == "rapido":

        (
            modelo_final,
            dados_final,
            resultados
        ) = otimizar_rapido(
            malha,
            mesa,
            margem,
            angulo_limite,
            peso_suporte
        )

        detalhes["orientacoes_avaliadas"] = len(
            resultados
        )

        detalhes["resultados"] = resultados

    elif metodo == "avancado":

        if passo_global not in (15, 30, 60):

            raise ValueError(
                "Passo angular invalido."
            )

        otimizador = OtimizadorOrientacao(
            malha.copy(),
            mesa=tuple(mesa),
            angulo_limite=angulo_limite,
            peso_suporte=peso_suporte,
            margem=margem
        )

        modelo, relatorio = otimizador.otimizar(
            passo_global=passo_global
        )

        detalhes["busca_avancada"] = relatorio

        (
            modelo_rapido,
            dados_rapido,
            resultados_rapidos
        ) = otimizar_rapido(
            malha,
            mesa,
            margem,
            angulo_limite,
            peso_suporte
        )

        detalhes["busca_rapida"] = resultados_rapidos

        candidatos = []

        if modelo is not None:

            modelo = posicionar_malha(
                modelo
            )

            avaliacao = avaliar_orientacao(
                modelo,
                mesa,
                margem,
                angulo_limite,
                peso_suporte
            )

            avaliacao["orientacao"] = (
                "Busca avancada"
            )

            if avaliacao["cabe_na_impressora"]:

                candidatos.append(
                    (modelo, avaliacao)
                )

        if modelo_rapido is not None:

            candidatos.append(
                (modelo_rapido, dados_rapido)
            )

        if candidatos:

            modelo_final, dados_final = min(
                candidatos,
                key=lambda item: item[1]["custo"]
            )

    if modelo_final is None:

        return None, {
            "metodo": metodo,
            "encontrou_orientacao": False,
            "aprovada": False,
            "original": dados_original,
            "detalhes": detalhes,
            "tempo_s": (
                time.perf_counter() - inicio
            ),
            "erro": (
                "Nenhuma orientacao testada "
                "cabe na impressora."
            )
        }

    volume_preservado = bool(
        np.isclose(
            modelo_final.volume,
            malha.volume,
            rtol=1e-6,
            atol=1e-6
        )
    )

    validacao = verificar_fabricacao(
        modelo_final
    )

    filamento = estimar_filamento(
        modelo_final,
        densidade=densidade,
        diametro_filamento=diametro_filamento,
        preco_kg=preco_kg
    )

    melhoria = None

    if (
        dados_original["cabe_na_impressora"]
        and dados_original["custo"] > 1e-12
    ):

        melhoria = 100 * (
            1
            - dados_final["custo"]
            / dados_original["custo"]
        )

    aprovada = bool(
        validacao["aprovada"]
        and dados_final["cabe_na_impressora"]
        and volume_preservado
    )

    relatorio = {
        "metodo": metodo,
        "encontrou_orientacao": True,
        "original": dados_original,
        "melhor_orientacao": dados_final,
        "validacao": validacao,
        "filamento": filamento,
        "mesa_mm": mesa.tolist(),
        "margem_mm": margem,
        "angulo_limite": angulo_limite,
        "peso_suporte": peso_suporte,
        "peso_altura": 1 - peso_suporte,
        "passo_global": passo_global,
        "volume_preservado": volume_preservado,
        "melhoria_custo_percentual": melhoria,
        "detalhes": detalhes,
        "tempo_s": (
            time.perf_counter() - inicio
        ),
        "aprovada": aprovada,
        "finalidade": (
            "Prototipo academico experimental."
        )
    }

    return modelo_final, relatorio