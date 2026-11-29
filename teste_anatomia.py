import numpy as np
import matplotlib.pyplot as plt

from anatomia.antebraco import perfil_radio


def main():

    # Criacao do perfil anatomico
    perfil = perfil_radio()

    # Geracao da superficie tridimensional
    X, Y, Z = perfil.superficie()

    # Verificacao das coordenadas
    assert np.isfinite(X).all()
    assert np.isfinite(Y).all()
    assert np.isfinite(Z).all()

    # Verificacao da continuidade angular
    assert np.allclose(X[:, 0], X[:, -1])
    assert np.allclose(Y[:, 0], Y[:, -1])

    # Informacoes geometricas
    print("Comprimento:", perfil.comprimento, "mm")

    print(
        "Punho:",
        2 * perfil.a(180),
        "x",
        2 * perfil.b(180),
        "mm"
    )

    print(
        "Palma:",
        2 * perfil.a(230),
        "x",
        2 * perfil.b(230),
        "mm"
    )

    # Criacao da janela
    fig = plt.figure(figsize=(12, 6))

    # -----------------------------------
    # Visualizacao tridimensional
    # -----------------------------------

    ax = fig.add_subplot(121, projection="3d")

    ax.plot_surface(
        X,
        Y,
        Z,
        color="#d5aa8c",
        edgecolor="none"
    )

    ax.set_box_aspect([
        np.ptp(X),
        np.ptp(Y),
        np.ptp(Z)
    ])

    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")

    ax.set_title("Superficie anatomica")

    # -----------------------------------
    # Grafico do perfil anatomico
    # -----------------------------------

    ax2 = fig.add_subplot(122)

    z = np.linspace(
        0,
        perfil.comprimento,
        200
    )

    ax2.plot(
        z,
        2 * perfil.a(z),
        label="Largura",
        linewidth=2
    )

    ax2.plot(
        z,
        2 * perfil.b(z),
        label="Profundidade",
        linewidth=2
    )

    ax2.set_xlabel("Posicao longitudinal (mm)")
    ax2.set_ylabel("Dimensao (mm)")
    ax2.set_title("Perfil anatomico interpolado")

    ax2.legend()
    ax2.grid()

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()