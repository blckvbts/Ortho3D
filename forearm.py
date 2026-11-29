

import numpy as np
import matplotlib.pyplot as plt

# ==============================
# 1. PARAMETROS DO ANTEBRACO
# ==============================

L = 230

# Semieixos do pulso
a0 = 25
b0 = 17.5

# Semieixos da extremidade superior
a1 = 40
b1 = 30

# Resolucao do modelo
n_theta = 80
n_z = 50

# ==============================
# 2. COORDENADAS PARAMETRICAS
# ==============================

theta = np.linspace(0, 2 * np.pi, n_theta)
z = np.linspace(0, L, n_z)

Theta, Z = np.meshgrid(theta, z)

# ==============================
# 3. INTERPOLACAO LINEAR
# ==============================

t = Z / L

A = a0 + (a1 - a0) * t
B = b0 + (b1 - b0) * t

# ==============================
# 4. GERACAO DA SUPERFICIE
# ==============================

X = A * np.cos(Theta)
Y = B * np.sin(Theta)

# ==============================
# 5. VISUALIZACAO 3D
# ==============================

fig = plt.figure(figsize=(9, 8))
ax = fig.add_subplot(111, projection="3d")

ax.plot_surface(
    X, Y, Z,
    color="#d5aa8c",
    edgecolor="none",
    alpha=1.0,
    shade=True
)

ax.set_xlabel("X (mm)")
ax.set_ylabel("Y (mm)")
ax.set_zlabel("Z (mm)")

ax.set_title("Ortho3D - Modelo do antebraco")

# Preservar as proporcoes do modelo
ax.set_box_aspect([
    np.ptp(X),
    np.ptp(Y),
    np.ptp(Z)
])

plt.tight_layout()
plt.show()
