
import matplotlib.pyplot as plt

from geometry import gerar_padrao
from fixacao import adicionar_fixacoes

largura = 100
comprimento = 230

estrutura, percentual = gerar_padrao(
    largura,
    comprimento,
    n_pontos=25,
    parede=3,
    margem=6
)

estrutura_fixacao = adicionar_fixacoes(
    estrutura,
    largura,
    comprimento,
    quantidade=3
)

fig, eixos = plt.subplots(
    1, 2,
    figsize=(10, 8)
)


def desenhar(ax, poligono):

    if poligono.geom_type == "Polygon":

        x, y = poligono.exterior.xy

        ax.fill(x, y, color="teal")

        for abertura in poligono.interiors:

            x, y = abertura.xy

            ax.fill(x, y, color="white")

    elif hasattr(poligono, "geoms"):

        for parte in poligono.geoms:
            desenhar(ax, parte)

    ax.set_aspect("equal")
    ax.set_xlim(-5, largura + 5)
    ax.set_ylim(-5, comprimento + 5)


desenhar(eixos[0], estrutura)

eixos[0].set_title("Sem fixacao")

desenhar(eixos[1], estrutura_fixacao)

eixos[1].set_title("Com fixacao")

plt.tight_layout()
plt.show()
