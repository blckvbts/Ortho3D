
import json
import time

from pathlib import Path
from datetime import datetime

import numpy as np
import trimesh

from geometria.validation import analisar_malha

from modelos.validacao_anatomica import (
    validar_metade
)

from fabricacao.otimizacao_orientacao import (
    OtimizadorOrientacao
)


# ==========================================
# VALIDACAO GEOMETRICA
# ==========================================

def verificar_solido(malha):

    if malha is None:
        return False

    if len(malha.faces) == 0:
        return False

    return bool(

        malha.is_watertight

        and malha.is_winding_consistent

        and malha.is_volume

        and np.all(
            np.isfinite(malha.vertices)
        )

        and malha.volume > 0
    )


# ==========================================
# CORTE POR PLANO
# ==========================================

def cortar_por_plano(
    malha,
    origem,
    normal
):

    origem = np.asarray(
        origem,
        dtype=float
    )

    normal = np.asarray(
        normal,
        dtype=float
    )

    if (
        origem.shape != (3,)
        or normal.shape != (3,)
    ):

        raise ValueError(
            "Plano tridimensional invalido."
        )

    norma = np.linalg.norm(normal)

    if norma <= 1e-12:

        raise ValueError(
            "Vetor normal invalido."
        )

    normal = normal / norma

    positivo = trimesh.intersections.slice_mesh_plane(

        mesh=malha,

        plane_normal=normal,

        plane_origin=origem,

        cap=True,

        engine="earcut"
    )

    negativo = trimesh.intersections.slice_mesh_plane(

        mesh=malha,

        plane_normal=-normal,

        plane_origin=origem,

        cap=True,

        engine="earcut"
    )

    segmentos = []

    for parte in [negativo, positivo]:

        if parte is None:

            raise ValueError(
                "O corte produziu uma parte vazia."
            )

        parte.remove_unreferenced_vertices()

        parte.merge_vertices()

        parte.fix_normals(
            multibody=True
        )

        if not verificar_solido(parte):

            raise ValueError(
                "O corte produziu uma malha invalida."
            )

        componentes = parte.split(
            only_watertight=False
        )

        for componente in componentes:

            componente.fix_normals()

            if not verificar_solido(
                componente
            ):

                raise ValueError(
                    "Componente geometrico invalido."
                )

            segmentos.append(componente)

    if len(segmentos) < 2:

        raise ValueError(
            "Nao foi possivel dividir a malha."
        )

    volume_original = malha.volume

    volume_segmentos = sum(

        parte.volume

        for parte in segmentos
    )

    erro = abs(

        volume_segmentos

        - volume_original

    ) / volume_original

    if erro > 1e-5:

        raise ValueError(
            "O corte nao conservou o volume."
        )

    return segmentos


# ==========================================
# MOTOR DE SEGMENTACAO
# ==========================================

class SegmentadorOrtese:

    def __init__(
        self,
        mesa=(220, 220, 250),
        margem=2,
        max_segmentos=16,
        passo_angular=60,
        angulo_limite=45,
        peso_suporte=0.8
    ):

        self.mesa = np.asarray(
            mesa,
            dtype=float
        )

        self.margem = float(margem)

        self.max_segmentos = int(
            max_segmentos
        )

        self.passo_angular = int(
            passo_angular
        )

        self.angulo_limite = float(
            angulo_limite
        )

        self.peso_suporte = float(
            peso_suporte
        )

        if (
            self.mesa.shape != (3,)
            or not np.all(
                np.isfinite(self.mesa)
            )
            or np.any(self.mesa <= 0)
        ):

            raise ValueError(
                "Dimensoes da impressora invalidas."
            )

        if (
            not np.isfinite(self.margem)
            or self.margem < 0
        ):

            raise ValueError(
                "Margem invalida."
            )

        if self.max_segmentos < 1:

            raise ValueError(
                "Quantidade de segmentos invalida."
            )

        self.disponivel = (

            self.mesa

            - np.array([

                2 * self.margem,

                2 * self.margem,

                self.margem
            ])
        )

        if np.any(
            self.disponivel <= 0
        ):

            raise ValueError(
                "Volume disponivel invalido."
            )

    # ======================================
    # BUSCAR ORIENTACAO
    # ======================================

    def buscar_orientacao(
        self,
        malha
    ):

        otimizador = OtimizadorOrientacao(

            malha,

            mesa=self.mesa,

            margem=self.margem,

            angulo_limite=self.angulo_limite,

            peso_suporte=self.peso_suporte
        )

        modelo, relatorio = (

            otimizador.otimizar(

                passo_global=self.passo_angular,

                candidatos=2
            )
        )

        return modelo, relatorio

    # ======================================
    # AVALIAR TAMANHO
    # ======================================

    def estimar_excesso(
        self,
        malha
    ):

        dimensoes = np.sort(
            malha.extents
        )

        capacidade = np.sort(
            self.disponivel
        )

        proporcoes = (

            dimensoes / capacidade
        )

        return float(
            proporcoes.max()
        )

    # ======================================
    # ESCOLHER PLANO DE CORTE
    # ======================================

    def escolher_corte(
        self,
        malha
    ):

        limites = malha.bounds

        dimensoes = malha.extents

        centro = limites.mean(
            axis=0
        )

        volume_original = malha.volume

        melhor = None

        erros = []

        # Testar os tres eixos,
        # priorizando a maior dimensao.

        eixos = np.argsort(
            dimensoes
        )[::-1]

        # Evitar cortar exatamente
        # no centro em todos os testes.

        fracoes = [

            0.5,

            0.4,

            0.6,

            0.33,

            0.67
        ]

        for eixo in eixos:

            if dimensoes[eixo] <= 1e-8:
                continue

            normal = np.zeros(3)

            normal[eixo] = 1

            for fracao in fracoes:

                origem = centro.copy()

                origem[eixo] = (

                    limites[0, eixo]

                    + fracao

                    * dimensoes[eixo]
                )

                try:

                    partes = cortar_por_plano(

                        malha,

                        origem,

                        normal
                    )

                    volumes = [

                        parte.volume

                        for parte in partes
                    ]

                    # Evitar fragmentos
                    # extremamente pequenos.

                    menor_fracao = (

                        min(volumes)

                        / volume_original
                    )

                    if menor_fracao < 0.02:
                        continue

                    excesso = max(

                        self.estimar_excesso(
                            parte
                        )

                        for parte in partes
                    )

                    desequilibrio = (

                        max(volumes)

                        - min(volumes)

                    ) / volume_original

                    # O corte cria duas
                    # superficies adicionais.

                    area_adicional = max(

                        0.0,

                        sum(

                            parte.area

                            for parte in partes

                        ) - malha.area
                    )

                    area_corte = (

                        area_adicional / 2
                    )

                    area_normalizada = (

                        area_adicional

                        / malha.area
                    )

                    custo = (

                        excesso

                        + 0.20 * desequilibrio

                        + 0.10 * area_normalizada

                        + 0.05 * (len(partes) - 2)
                    )

                    candidato = {

                        "partes": partes,

                        "eixo": int(eixo),

                        "origem":
                            origem.tolist(),

                        "normal":
                            normal.tolist(),

                        "fracao":
                            fracao,

                        "area_corte_mm2":
                            float(area_corte),

                        "custo":
                            float(custo)
                    }

                    if (

                        melhor is None

                        or custo < melhor["custo"]
                    ):

                        melhor = candidato

                except Exception as erro:

                    erros.append(
                        str(erro)
                    )

        if melhor is None:

            detalhe = (

                erros[-1]

                if erros

                else "Nenhum corte aceitavel."
            )

            raise RuntimeError(

                "Nao foi encontrado um plano "
                "de corte valido. "

                + detalhe
            )

        return melhor

    # ======================================
    # SEGMENTACAO RECURSIVA
    # ======================================

    def segmentar(
        self,
        malha,
        callback=None
    ):

        inicio = time.perf_counter()

        if not verificar_solido(malha):

            raise ValueError(
                "A malha original nao e valida."
            )

        volume_original = float(
            malha.volume
        )

        pendentes = [

            (
                "S1",

                malha.copy(),

                0
            )
        ]

        concluidos = []

        cortes = []

        while pendentes:

            identificador, atual, nivel = (

                pendentes.pop(0)
            )

            if callback:

                callback(

                    f"Avaliando segmento "
                    f"{identificador}"
                )

            modelo, orientacao = (

                self.buscar_orientacao(
                    atual
                )
            )

            # Se encontrou uma orientacao
            # compativel, nao cortar.

            if modelo is not None:

                analise = analisar_malha(
                    modelo
                )

                validacao = validar_metade(
                    modelo
                )

                volume_preservado = bool(

                    np.isclose(

                        modelo.volume,

                        atual.volume,

                        rtol=1e-6,

                        atol=1e-8
                    )
                )

                cabe = bool(

                    np.all(

                        modelo.extents

                        <= self.disponivel + 1e-6
                    )
                )

                aprovado = bool(

                    analise["aprovada"]

                    and validacao["aprovada"]

                    and volume_preservado

                    and cabe
                )

                concluidos.append({

                    "id":
                        identificador,

                    "nivel":
                        nivel,

                    "original":
                        atual,

                    "impressao":
                        modelo,

                    "dados": {

                        "id":
                            identificador,

                        "nivel":
                            nivel,

                        "volume_mm3":
                            float(atual.volume),

                        "dimensoes_mm":
                            modelo.extents.tolist(),

                        "orientacao":
                            orientacao,

                        "analise":
                            analise,

                        "validacao":
                            validacao,

                        "volume_preservado":
                            volume_preservado,

                        "cabe_na_impressora":
                            cabe,

                        "aprovada":
                            aprovado
                    }
                })

                continue

            # Limite para evitar
            # segmentacao indefinida.

            if nivel >= 10:

                raise RuntimeError(
                    "Limite de recursao atingido."
                )

            if (

                len(concluidos)

                + len(pendentes)

                + 2

                > self.max_segmentos
            ):

                raise RuntimeError(

                    "Limite de segmentos atingido "
                    "sem encontrar uma solucao."
                )

            if callback:

                callback(

                    f"Cortando segmento "
                    f"{identificador}"
                )

            corte = self.escolher_corte(
                atual
            )

            partes = corte.pop("partes")

            if (

                len(concluidos)

                + len(pendentes)

                + len(partes)

                > self.max_segmentos
            ):

                raise RuntimeError(
                    "Quantidade maxima excedida."
                )

            corte["segmento_pai"] = (
                identificador
            )

            corte["quantidade_partes"] = (
                len(partes)
            )

            corte["segmentos_filhos"] = [
                f"{identificador}.{i}"
                for i in range(1, len(partes) + 1)
            ]
            corte["conectores_configurados"] = False
            cortes.append(corte)

            for i, parte in enumerate(
                partes,
                start=1
            ):

                pendentes.append((

                    f"{identificador}.{i}",

                    parte,

                    nivel + 1
                ))

        # ==================================
        # CONSERVACAO DO VOLUME
        # ==================================

        volume_final = sum(

            segmento["original"].volume

            for segmento in concluidos
        )

        erro_volume = abs(

            volume_final

            - volume_original

        ) / volume_original

        conservado = bool(
            erro_volume <= 1e-5
        )

        aprovado = bool(

            conservado

            and len(concluidos) > 0

            and all(

                segmento["dados"]["aprovada"]

                for segmento in concluidos
            )
        )

        relatorio = {

            "mesa_mm":
                self.mesa.tolist(),

            "margem_mm":
                self.margem,

            "volume_disponivel_mm":
                self.disponivel.tolist(),

            "volume_original_cm3":
                volume_original / 1000,

            "volume_segmentado_cm3":
                float(volume_final / 1000),

            "erro_volume_percentual":
                float(erro_volume * 100),

            "volume_conservado":
                conservado,

            "quantidade_segmentos":
                len(concluidos),

            "quantidade_cortes":
                len(cortes),

            "segmentacao_necessaria":
                len(cortes) > 0,

            "cortes":
                cortes,

            "segmentos": [

                segmento["dados"]

                for segmento in concluidos
            ],

            "tempo_s":

                time.perf_counter() - inicio,

            "aprovada":
                aprovado,

            "finalidade":

                "Segmentacao geometrica experimental. "
                "Nao inclui sistema de uniao estrutural."
        }

        if callback:

            callback(
                "Segmentacao concluida."
            )

        return concluidos, relatorio


# ==========================================
# CONVERSAO PARA JSON
# ==========================================

def converter_json(objeto):

    if isinstance(
        objeto,
        np.generic
    ):

        return objeto.item()

    if isinstance(
        objeto,
        np.ndarray
    ):

        return objeto.tolist()

    raise TypeError(

        f"Objeto nao serializavel: "
        f"{type(objeto)}"
    )


# ==========================================
# EXPORTACAO
# ==========================================

def exportar_segmentos(
    segmentos,
    relatorio,
    pasta,
    prefixo="ortese"
):

    if not relatorio.get(
        "aprovada",
        False
    ):

        raise ValueError(

            "Segmentacao nao aprovada "
            "geometricamente."
        )

    if len(segmentos) != relatorio[
        "quantidade_segmentos"
    ]:

        raise ValueError(
            "Quantidade de segmentos inconsistente."
        )

    for segmento in segmentos:

        if not verificar_solido(
            segmento["impressao"]
        ):

            raise ValueError(
                "Segmento invalido."
            )

    destino = Path(pasta) / (

        prefixo

        + "_"

        + datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )
    )

    destino.mkdir(
        parents=True,
        exist_ok=False
    )

    for i, segmento in enumerate(

        segmentos,

        start=1
    ):

        # Modelo na orientacao de impressao.

        segmento["impressao"].export(

            destino /

            f"segmento_{i:02d}_impressao.stl"
        )

        # Modelo nas coordenadas originais.

        segmento["original"].export(

            destino /

            f"segmento_{i:02d}_montagem.stl"
        )

    with open(

        destino / "relatorio_segmentacao.json",

        "w",

        encoding="utf-8"

    ) as arquivo:

        json.dump(

            relatorio,

            arquivo,

            indent=4,

            ensure_ascii=False,

            default=converter_json,

            allow_nan=False
        )

    return destino
