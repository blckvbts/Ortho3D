
import numpy as np
import matplotlib.pyplot as plt

from scipy.spatial import Voronoi, voronoi_plot_2d

# Dimensoes do plano (mm)
largura = 200
altura = 230

# Quantidade de pontos geradores
n_pontos = 40

# Gerador aleatorio reproduzivel
rng = np.random.default_rng(42)

# Geracao dos pontos
pontos = rng.uniform(
    low=[0, 0],
    high=[largura, altura],
    size=(n_pontos, 2)
)

# Diagrama de Voronoi
vor = Voronoi(pontos)

# Visualizacao
fig, ax = plt.subplots(figsize=(8, 9))

voronoi_plot_2d(
    vor,
    ax=ax,
    show_vertices=False,
    show_points=True,
    line_colors="teal",
    line_width=1.5,
    point_size=4
)

ax.set_xlim(0, largura)
ax.set_ylim(0, altura)

ax.set_aspect("equal")

ax.set_xlabel("X (mm)")
ax.set_ylabel("Y (mm)")

ax.set_title("Ortho3D - Diagrama de Voronoi")

plt.tight_layout()
plt.show()
