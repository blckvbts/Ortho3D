
from shapely.geometry import box
from shapely.ops import unary_union


def retangulo_arredondado(
    x1, y1, x2, y2, raio
):

    return box(
        x1 + raio,
        y1 + raio,
        x2 - raio,
        y2 - raio
    ).buffer(raio)


def adicionar_fixacoes(
    estrutura,
    largura,
    comprimento,
    quantidade=3,
    altura_aba=24,
    largura_aba=12,
    largura_fenda=4,
    altura_fenda=16
):

    abas = []
    fendas = []

    for i in range(quantidade):

        if quantidade == 1:
            proporcao = 0.5

        else:
            proporcao = (
                0.2
                + 0.6 * i / (quantidade - 1)
            )

        z = comprimento * proporcao

        y1 = z - altura_aba / 2
        y2 = z + altura_aba / 2

        # Aba esquerda, dentro da borda
        aba_esquerda = retangulo_arredondado(
            0,
            y1,
            largura_aba,
            y2,
            2
        )

        # Aba direita
        aba_direita = retangulo_arredondado(
            largura - largura_aba,
            y1,
            largura,
            y2,
            2
        )

        abas.extend([
            aba_esquerda,
            aba_direita
        ])

        # Centro das fendas
        centro_esquerda = largura_aba / 2

        centro_direita = (
            largura - largura_aba / 2
        )

        for centro in [
            centro_esquerda,
            centro_direita
        ]:

            fenda = retangulo_arredondado(
                centro - largura_fenda / 2,
                z - altura_fenda / 2,
                centro + largura_fenda / 2,
                z + altura_fenda / 2,
                1
            )

            fendas.append(fenda)

    # Adiciona regioes reforcadas
    estrutura = estrutura.union(
        unary_union(abas)
    )

    # Remove as fendas
    estrutura = estrutura.difference(
        unary_union(fendas)
    )

    return estrutura
