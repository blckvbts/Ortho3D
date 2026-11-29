import numpy as np
import matplotlib.pyplot as plt

from anatomia.mao import GeometriaMao
from anatomia.polegar import AberturaPolegar


def desenhar(
    ax,
    X,
    Y,
    Z,
    titulo,
    cor
):

    ax.plot_surface(
        X,
        Y,
        Z,
        color=cor,
        edgecolor="none",
        rstride=1,
        cstride=1,
        shade=True
    )

    ax.set_box_aspect([
        np.nanmax(X) - np.nanmin(X),
        np.nanmax(Y) - np.nanmin(Y),
        np.nanmax(Z) - np.nanmin(Z)
    ])

    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")

    ax.set_title(titulo)

    ax.view_init(
        elev=20,
        azim=45
    )


def main():

    # Membro direito

    direito = GeometriaMao(
        lateralidade="direito"
    )

    # Membro esquerdo

    esquerdo = GeometriaMao(
        lateralidade="esquerdo"
    )

    # Superficies

    XD, YD, ZD, TD = direito.superficie()

    XE, YE, ZE, TE = esquerdo.superficie()

    # Validacao do espelhamento

    assert np.allclose(XD, -XE)
    assert np.allclose(YD, YE)
    assert np.allclose(ZD, ZE)

    print("Espelhamento: OK")

    # Validacao das coordenadas

    for matriz in [
        XD, YD, ZD,
        XE, YE, ZE
    ]:

        assert np.isfinite(matriz).all()

    print("Coordenadas: OK")

    # Criacao da abertura

    polegar = AberturaPolegar(
        centro_z=205,
        centro_angular=45,
        altura=30,
        abertura_angular=60
    )

    mascara = polegar.mascara(TD, ZD)

    assert mascara.any()

    print("Abertura do polegar: OK")

    print(
        "Pontos removidos:",
        np.count_nonzero(mascara)
    )

    # Superficie direita com abertura

    XD2, YD2, ZD2 = polegar.aplicar(
        XD, YD, ZD, TD
    )

    # Superficie esquerda com abertura

    XE2, YE2, ZE2 = polegar.aplicar(
        XE, YE, ZE, TE
    )

    # Janela de visualizacao

    fig = plt.figure(
        figsize=(15, 7)
    )

    ax1 = fig.add_subplot(
        131,
        projection="3d"
    )

    ax2 = fig.add_subplot(
        132,
        projection="3d"
    )

    ax3 = fig.add_subplot(
        133,
        projection="3d"
    )

    desenhar(
        ax1,
        XD,
        YD,
        ZD,
        "Superficie anatomica",
        "#d5aa8c"
    )

    desenhar(
        ax2,
        XD2,
        YD2,
        ZD2,
        "Direito com abertura",
        "#36a9ae"
    )

    desenhar(
        ax3,
        XE2,
        YE2,
        ZE2,
        "Esquerdo com abertura",
        "#36a9ae"
    )

    ax3.view_init(
        elev=20,
        azim=135
    )

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()