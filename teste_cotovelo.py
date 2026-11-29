import numpy as np
import matplotlib.pyplot as plt

from anatomia.cotovelo import GeometriaCotovelo
from anatomia.polegar import AberturaPolegar


def configurar_eixos(ax, pontos):

    pontos = np.asarray(pontos)

    dimensoes = np.ptp(
        pontos,
        axis=0
    )

    dimensoes = np.maximum(
        dimensoes,
        1
    )

    ax.set_box_aspect(dimensoes)

    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")

    ax.view_init(
        elev=20,
        azim=-65
    )


def main():

    # Criacao da geometria

    geometria = GeometriaCotovelo(

        comprimento_braco=100,

        comprimento_antebraco=180,

        comprimento_palmar=50,

        raio_curvatura=60,

        angulo_flexao=90,

        lateralidade="direito"
    )

    # Geracao da superficie

    X, Y, Z, Theta, S = (
        geometria.superficie()
    )

    # Amostragem da trajetoria

    s, C, T, N, B = (
        geometria.trajetoria.amostrar(200)
    )

    # -------------------------------
    # Validacao matematica
    # -------------------------------

    assert np.isfinite(X).all()
    assert np.isfinite(Y).all()
    assert np.isfinite(Z).all()

    assert np.allclose(
        np.linalg.norm(T, axis=1),
        1
    )

    assert np.allclose(
        np.linalg.norm(N, axis=1),
        1
    )

    assert np.allclose(
        np.linalg.norm(B, axis=1),
        1
    )

    # Produtos escalares

    assert np.allclose(
        np.sum(T * N, axis=1),
        0
    )

    assert np.allclose(
        np.sum(T * B, axis=1),
        0
    )

    assert np.allclose(
        np.sum(N * B, axis=1),
        0
    )

    # Produto vetorial

    assert np.allclose(
        np.cross(T, N),
        B
    )

    # Continuidade angular

    assert np.allclose(
        X[:, 0],
        X[:, -1]
    )

    assert np.allclose(
        Y[:, 0],
        Y[:, -1]
    )

    assert np.allclose(
        Z[:, 0],
        Z[:, -1]
    )

    print("Coordenadas: OK")

    print("Vetores unitarios: OK")

    print("Ortogonalidade: OK")

    print("Produto vetorial: OK")

    print("Continuidade angular: OK")

    print(
        "Comprimento do arco:",
        round(
            geometria.trajetoria.comprimento_arco,
            2
        ),
        "mm"
    )

    print(
        "Comprimento total:",
        round(
            geometria.comprimento,
            2
        ),
        "mm"
    )

    # -------------------------------
    # Abertura experimental do polegar
    # -------------------------------

    centro_polegar = (

        geometria.trajetoria.inicio_palmar

        + geometria.comprimento_palmar / 2
    )

    polegar = AberturaPolegar(

        centro_z=centro_polegar,

        centro_angular=45,

        altura=30,

        abertura_angular=60
    )

    mascara = polegar.mascara(
        Theta,
        S
    )

    assert mascara.any()

    X2 = X.copy()
    Y2 = Y.copy()
    Z2 = Z.copy()

    X2[mascara] = np.nan
    Y2[mascara] = np.nan
    Z2[mascara] = np.nan

    print("Abertura do polegar: OK")

    # -------------------------------
    # Janela de visualizacao
    # -------------------------------

    fig = plt.figure(
        figsize=(16, 7)
    )

    pontos = np.column_stack([

        X.ravel(),

        Y.ravel(),

        Z.ravel()
    ])

    # Grafico 1 - Trajetoria

    ax1 = fig.add_subplot(
        131,
        projection="3d"
    )

    ax1.plot(

        C[:, 0],

        C[:, 1],

        C[:, 2],

        color="black",

        linewidth=2
    )

    # Vetores locais

    for i in range(0, len(C), 20):

        ax1.quiver(
            *C[i],
            *T[i],
            length=25,
            color="orange"
        )

        ax1.quiver(
            *C[i],
            *N[i],
            length=25,
            color="green"
        )

        ax1.quiver(
            *C[i],
            *B[i],
            length=25,
            color="purple"
        )

    ax1.set_title(
        "Trajetoria e vetores locais"
    )

    configurar_eixos(
        ax1,
        pontos
    )

    # Grafico 2 - Superficie completa

    ax2 = fig.add_subplot(
        132,
        projection="3d"
    )

    ax2.plot_surface(

        X,

        Y,

        Z,

        color="#d5aa8c",

        edgecolor="none",

        rstride=1,

        cstride=1
    )

    ax2.set_title(
        "Geometria anatomica"
    )

    configurar_eixos(
        ax2,
        pontos
    )

    # Grafico 3 - Superficie com abertura

    ax3 = fig.add_subplot(
        133,
        projection="3d"
    )

    ax3.plot_surface(

        X2,

        Y2,

        Z2,

        color="#36a9ae",

        edgecolor="none",

        rstride=1,

        cstride=1
    )

    ax3.set_title(
        "Superficie com abertura"
    )

    configurar_eixos(
        ax3,
        pontos
    )

    plt.tight_layout()

    plt.show()


if __name__ == "__main__":
    main()