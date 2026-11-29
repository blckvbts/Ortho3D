
import time
import numpy as np


# ==========================================
# MATRIZES DE ROTACAO
# ==========================================

def matriz_rotacao_x(angulo):

    a = np.deg2rad(angulo)

    c = np.cos(a)
    s = np.sin(a)

    return np.array([

        [1, 0, 0],

        [0, c, -s],

        [0, s, c]

    ], dtype=float)


def matriz_rotacao_y(angulo):

    a = np.deg2rad(angulo)

    c = np.cos(a)
    s = np.sin(a)

    return np.array([

        [c, 0, s],

        [0, 1, 0],

        [-s, 0, c]

    ], dtype=float)


def matriz_rotacao_z(angulo):

    a = np.deg2rad(angulo)

    c = np.cos(a)
    s = np.sin(a)

    return np.array([

        [c, -s, 0],

        [s, c, 0],

        [0, 0, 1]

    ], dtype=float)


def matriz_rotacao(rx, ry, rz):

    return (

        matriz_rotacao_z(rz)

        @ matriz_rotacao_y(ry)

        @ matriz_rotacao_x(rx)
    )


# ==========================================
# OTIMIZADOR
# ==========================================

class OtimizadorOrientacao:

    def __init__(
        self,
        malha,
        mesa=(220, 220, 250),
        angulo_limite=45,
        peso_suporte=0.8,
        margem=2.0
    ):

        self.malha = malha.copy()

        self.mesa = np.asarray(
            mesa,
            dtype=float
        )

        self.angulo_limite = float(
            angulo_limite
        )

        self.peso_suporte = float(
            peso_suporte
        )

        self.peso_altura = (
            1 - self.peso_suporte
        )

        self.margem = float(margem)

        if self.mesa.shape != (3,):

            raise ValueError(
                "A mesa deve possuir tres dimensoes."
            )

        if not np.all(
            np.isfinite(self.mesa)
        ):

            raise ValueError(
                "Dimensoes invalidas."
            )

        if np.any(self.mesa <= 0):

            raise ValueError(
                "Dimensoes devem ser positivas."
            )

        if not 0 <= self.peso_suporte <= 1:

            raise ValueError(
                "Peso deve estar entre zero e um."
            )

        if not 0 <= self.angulo_limite <= 90:

            raise ValueError(
                "Angulo limite invalido."
            )

        if (
            not np.isfinite(self.margem)
            or self.margem < 0
        ):

            raise ValueError(
                "Margem invalida."
            )

        self.volume_disponivel = (

            self.mesa

            - np.array([

                2 * self.margem,

                2 * self.margem,

                self.margem
            ])
        )

        if np.any(
            self.volume_disponivel <= 0
        ):

            raise ValueError(
                "Margem maior que o volume disponivel."
            )

        if (
            len(self.malha.vertices) == 0
            or len(self.malha.faces) == 0
        ):

            raise ValueError(
                "Malha vazia."
            )

        if not self.malha.is_volume:

            raise ValueError(
                "A malha deve possuir volume valido."
            )

        # Centralizacao para rotacao

        self.centro = np.asarray(
            self.malha.bounds
        ).mean(axis=0)

        self.vertices = (

            np.asarray(self.malha.vertices)

            - self.centro
        )

        self.faces = np.asarray(
            self.malha.faces
        )

        self.normais = np.asarray(
            self.malha.face_normals
        )

        self.areas = np.asarray(
            self.malha.area_faces
        )

        self.area_total = float(
            self.areas.sum()
        )

        if (
            self.area_total <= 0
            or not np.isfinite(self.area_total)
            or not np.all(np.isfinite(self.vertices))
            or not np.all(np.isfinite(self.normais))
        ):

            raise ValueError(
                "Geometria invalida."
            )

        self.limite_normal = (

            -np.sin(

                np.deg2rad(
                    self.angulo_limite
                )
            )
        )

        self.cache = {}

    # ======================================
    # NORMALIZAR ANGULOS
    # ======================================

    def normalizar_angulos(
        self,
        angulos
    ):

        return tuple(

            round(float(a) % 360, 6)

            for a in angulos
        )

    # ======================================
    # AVALIAR UMA ORIENTACAO
    # ======================================

    def avaliar(
        self,
        rx,
        ry,
        rz
    ):

        chave = self.normalizar_angulos(
            (rx, ry, rz)
        )

        if chave in self.cache:

            return self.cache[chave]

        R = matriz_rotacao(*chave)

        vertices_rotacionados = (

            self.vertices @ R.T
        )

        minimo = vertices_rotacionados.min(
            axis=0
        )

        maximo = vertices_rotacionados.max(
            axis=0
        )

        dimensoes = maximo - minimo

        cabe = bool(

            np.all(

                dimensoes

                <= self.volume_disponivel + 1e-8
            )
        )

        # Rotacao das normais

        normais_rotacionadas = (

            self.normais @ R.T
        )

        nz = normais_rotacionadas[:, 2]

        mascara_critica = (

            nz < self.limite_normal
        )

        # Altura de cada vertice
        # em relacao a mesa

        alturas = (

            vertices_rotacionados[:, 2]

            - minimo[2]
        )

        # Excluir faces inteiramente
        # apoiadas sobre a mesa

        alturas_faces = alturas[
            self.faces
        ]

        faces_na_mesa = (

            alturas_faces.max(axis=1)

            <= 0.05
        )

        mascara_critica &= (
            ~faces_na_mesa
        )

        area_critica = float(

            self.areas[
                mascara_critica
            ].sum()
        )

        proporcao_critica = (

            area_critica

            / self.area_total
        )

        altura_normalizada = (

            dimensoes[2]

            / self.volume_disponivel[2]
        )

        custo = (

            self.peso_suporte

            * proporcao_critica

            + self.peso_altura

            * altura_normalizada
        )

        # Mede quanto a peca ultrapassa
        # o volume disponivel.

        excesso = np.maximum(

            dimensoes

            - self.volume_disponivel,

            0
        )

        violacao = float(

            np.sum(

                excesso

                / self.volume_disponivel
            )
        )

        resultado = {

            "angulos": list(chave),

            "dimensoes_mm":
                dimensoes.tolist(),

            "altura_mm":
                float(dimensoes[2]),

            "cabe_na_mesa":
                cabe,

            "area_critica_mm2":
                area_critica,

            "percentual_critico":
                proporcao_critica * 100,

            "faces_criticas":
                int(mascara_critica.sum()),

            "altura_normalizada":
                float(altura_normalizada),

            "custo":
                float(custo),

            "violacao":
                violacao
        }

        self.cache[chave] = resultado

        return resultado

    # ======================================
    # CRITERIO DE CLASSIFICACAO
    # ======================================

    def chave_classificacao(
        self,
        resultado
    ):

        return (

            not resultado["cabe_na_mesa"],

            resultado["violacao"],

            resultado["custo"]
        )

    # ======================================
    # OTIMIZACAO BASICA
    # ======================================

    def busca_basica(self):

        orientacoes = [

            (0, 0, 0),

            (90, 0, 0),

            (270, 0, 0),

            (180, 0, 0),

            (0, 90, 0),

            (0, 270, 0)
        ]

        resultados = [

            self.avaliar(*angulos)

            for angulos in orientacoes
        ]

        return min(

            resultados,

            key=self.chave_classificacao
        )

    # ======================================
    # BUSCA ANGULAR INICIAL
    # ======================================

    def busca_global(
        self,
        passo=30,
        callback=None
    ):

        if not isinstance(passo, int):

            raise ValueError(
                "O passo deve ser inteiro."
            )

        if not 5 <= passo <= 90:

            raise ValueError(
                "Passo angular invalido."
            )

        valores = list(
            range(0, 360, passo)
        )

        total = len(valores) ** 3

        atual = 0

        for rx in valores:

            for ry in valores:

                for rz in valores:

                    self.avaliar(
                        rx,
                        ry,
                        rz
                    )

                    atual += 1

                    if (
                        callback is not None
                        and (
                            atual % 20 == 0
                            or atual == total
                        )
                    ):

                        callback(

                            atual,

                            total,

                            "Busca angular global"
                        )

    # ======================================
    # REFINAMENTO LOCAL
    # ======================================

    def refinar(
        self,
        centro,
        passo,
        raio
    ):

        rx, ry, rz = centro

        deslocamentos = range(

            -raio,

            raio + 1,

            passo
        )

        for dx in deslocamentos:

            for dy in deslocamentos:

                for dz in deslocamentos:

                    self.avaliar(

                        rx + dx,

                        ry + dy,

                        rz + dz
                    )

    # ======================================
    # MELHORES CANDIDATOS
    # ======================================

    def melhores(
        self,
        quantidade=3
    ):

        ordenados = sorted(

            self.cache.values(),

            key=self.chave_classificacao
        )

        selecionados = []

        matrizes = []

        for resultado in ordenados:

            R = matriz_rotacao(

                *resultado["angulos"]
            )

            repetido = any(

                np.allclose(

                    R,

                    anterior,

                    atol=1e-6
                )

                for anterior in matrizes
            )

            if repetido:
                continue

            selecionados.append(
                resultado
            )

            matrizes.append(R)

            if len(selecionados) >= quantidade:
                break

        return selecionados

    # ======================================
    # CONSTRUIR MALHA OTIMIZADA
    # ======================================

    def construir_malha(
        self,
        resultado
    ):

        R = matriz_rotacao(

            *resultado["angulos"]
        )

        modelo = self.malha.copy()

        modelo.vertices = (

            self.vertices @ R.T
        )

        minimo = modelo.bounds[0]

        dimensoes = modelo.extents

        # Centralizar nos eixos X e Y
        # e posicionar a base em Z = 0.

        destino = np.array([

            (self.mesa[0] - dimensoes[0]) / 2,

            (self.mesa[1] - dimensoes[1]) / 2,

            0
        ])

        modelo.apply_translation(

            destino - minimo
        )

        return modelo

    # ======================================
    # EXECUTAR OTIMIZACAO
    # ======================================

    def otimizar(
        self,
        passo_global=30,
        candidatos=3,
        callback=None
    ):

        if candidatos < 1:

            raise ValueError(
                "Informe pelo menos um candidato."
            )

        inicio = time.perf_counter()

        original = self.avaliar(
            0, 0, 0
        )

        basica = self.busca_basica()

        def progresso_global(
            atual,
            total,
            mensagem
        ):

            if callback:

                callback(

                    int(70 * atual / total),

                    mensagem
                )

        self.busca_global(

            passo=passo_global,

            callback=progresso_global
        )

        melhores = self.melhores(
            candidatos
        )

        for resultado in melhores:

            self.refinar(

                resultado["angulos"],

                passo=10,

                raio=20
            )

        if callback:

            callback(

                85,

                "Refinamento angular de 10 graus"
            )

        melhores = self.melhores(
            candidatos
        )

        for resultado in melhores:

            self.refinar(

                resultado["angulos"],

                passo=5,

                raio=10
            )

        avancada = self.melhores(1)[0]

        modelo = None

        if avancada["cabe_na_mesa"]:

            modelo = self.construir_malha(
                avancada
            )

        melhoria = None

        if (

            basica["cabe_na_mesa"]

            and avancada["cabe_na_mesa"]

            and basica["custo"] > 0
        ):

            melhoria = (

                1

                - avancada["custo"]

                / basica["custo"]

            ) * 100

        relatorio = {

            "original": original,

            "basica": basica,

            "avancada": avancada,

            "mesa_mm":
                self.mesa.tolist(),

            "margem_mm":
                self.margem,

            "angulo_limite":
                self.angulo_limite,

            "peso_suporte":
                self.peso_suporte,

            "peso_altura":
                self.peso_altura,

            "orientacoes_avaliadas":
                len(self.cache),

            "melhoria_custo_percentual":
                melhoria,

            "tempo_s":

                time.perf_counter() - inicio,

            "encontrou_orientacao":

                avancada["cabe_na_mesa"]
        }

        if callback:

            callback(
                100,
                "Otimizacao concluida"
            )

        return modelo, relatorio


# ==========================================
# MASCARA PARA VISUALIZACAO
# ==========================================

def identificar_faces_criticas(
    malha,
    angulo_limite=45
):

    nz = malha.face_normals[:, 2]

    limite = -np.sin(

        np.deg2rad(angulo_limite)
    )

    alturas = (

        malha.vertices[:, 2]

        - malha.bounds[0, 2]
    )

    faces_na_mesa = (

        alturas[malha.faces].max(axis=1)

        <= 0.05
    )

    return (

        (nz < limite)

        & (~faces_na_mesa)
    )
