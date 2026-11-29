
import numpy as np
import matplotlib.pyplot as plt
import trimesh

from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# ======================================
# 1. PARAMETROS GEOMETRICOS
# ======================================

L = 230

# Semieixos do pulso
a0 = 25
b0 = 17.5

# Semieixos do antebraco
a1 = 40
b1 = 30

# Parametros experimentais da ortese
folga = 2
espessura = 3

# Resolucao
n_theta = 80
n_z = 50

# ======================================
# 2. COORDENADAS PARAMETRICAS
# ======================================

theta = np.linspace(
    0, 2 * np.pi, n_theta, endpoint=False
)

z = np.linspace(0, L, n_z)

Theta, Z = np.meshgrid(theta, z)

t = Z / L

A = a0 + (a1 - a0) * t
B = b0 + (b1 - b0) * t

# ======================================
# 3. SUPERFICIE DO ANTEBRACO
# ======================================

X_braco = A * np.cos(Theta)
Y_braco = B * np.sin(Theta)

# ======================================
# 4. SUPERFICIE INTERNA DA ORTESE
# ======================================

X_int = (A + folga) * np.cos(Theta)
Y_int = (B + folga) * np.sin(Theta)

# ======================================
# 5. SUPERFICIE EXTERNA DA ORTESE
# ======================================

X_ext = (
    A + folga + espessura
) * np.cos(Theta)

Y_ext = (
    B + folga + espessura
) * np.sin(Theta)

# ======================================
# 6. CONSTRUCAO DOS VERTICES
# ======================================

vertices_ext = np.column_stack([
    X_ext.ravel(),
    Y_ext.ravel(),
    Z.ravel()
])

vertices_int = np.column_stack([
    X_int.ravel(),
    Y_int.ravel(),
    Z.ravel()
])

vertices = np.vstack([
    vertices_ext,
    vertices_int
])

N = len(vertices_ext)

faces = []

# ======================================
# 7. FACES DAS SUPERFICIES LATERAIS
# ======================================

for i in range(n_z - 1):

    for j in range(n_theta):

        j_next = (j + 1) % n_theta

        v0 = i * n_theta + j
        v1 = i * n_theta + j_next

        v2 = (i + 1) * n_theta + j_next
        v3 = (i + 1) * n_theta + j

        # Superficie externa
        faces.append([v0, v1, v2])
        faces.append([v0, v2, v3])

        # Superficie interna
        # Orientacao invertida
        faces.append([
            v0 + N, v2 + N, v1 + N
        ])

        faces.append([
            v0 + N, v3 + N, v2 + N
        ])

# ======================================
# 8. FECHAMENTO DA BORDA INFERIOR
# ======================================

for j in range(n_theta):

    j_next = (j + 1) % n_theta

    e0 = j
    e1 = j_next

    i0 = e0 + N
    i1 = e1 + N

    faces.append([e0, i0, i1])
    faces.append([e0, i1, e1])

# ======================================
# 9. FECHAMENTO DA BORDA SUPERIOR
# ======================================

base = (n_z - 1) * n_theta

for j in range(n_theta):

    j_next = (j + 1) % n_theta

    e0 = base + j
    e1 = base + j_next

    i0 = e0 + N
    i1 = e1 + N

    faces.append([e0, e1, i1])
    faces.append([e0, i1, i0])

faces = np.array(faces)

# ======================================
# 10. CONSTRUCAO DA MALHA
# ======================================

mesh = trimesh.Trimesh(
    vertices=vertices,
    faces=faces,
    process=True
)

# ======================================
# 11. INFORMACOES DA MALHA
# ======================================

print("===== ORTHO3D =====")

print("Vertices:", len(mesh.vertices))
print("Faces:", len(mesh.faces))

print("Malha fechada:", mesh.is_watertight)

print(
    "Orientacao consistente:",
    mesh.is_winding_consistent
)

print("Volume valido:", mesh.is_volume)

print(
    f"Volume de material: "
    f"{mesh.volume / 1000:.2f} cm³"
)

# ======================================
# 12. EXPORTACAO STL
# ======================================

if mesh.is_watertight and mesh.is_volume:

    mesh.export("ortese_solida.stl")

    print("Arquivo STL exportado!")

else:

    print("Erro: malha invalida.")

# ======================================
# 13. VISUALIZACAO
# ======================================

fig = plt.figure(figsize=(12, 8))

# Antebraco e ortese
ax1 = fig.add_subplot(121, projection="3d")

ax1.plot_surface(
    X_braco,
    Y_braco,
    Z,
    color="#d5aa8c",
    alpha=1
)

triangulos = mesh.vertices[mesh.faces]

colecao = Poly3DCollection(
    triangulos,
    facecolor="teal",
    edgecolor="none",
    alpha=0.35
)

ax1.add_collection3d(colecao)

ax1.set_title("Antebraco e ortese")

# Ortese isolada
ax2 = fig.add_subplot(122, projection="3d")

colecao2 = Poly3DCollection(
    triangulos,
    facecolor="teal",
    edgecolor="#175c65",
    linewidth=0.1,
    alpha=1
)

ax2.add_collection3d(colecao2)

ax2.set_title("Malha triangular da ortese")

# Ajuste dos eixos
lim_x = np.max(np.abs(vertices[:, 0]))
lim_y = np.max(np.abs(vertices[:, 1]))

for ax in [ax1, ax2]:

    ax.set_xlim(-lim_x, lim_x)
    ax.set_ylim(-lim_y, lim_y)
    ax.set_zlim(0, L)

    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")

    ax.set_box_aspect([
        2 * lim_x,
        2 * lim_y,
        L
    ])

    ax.view_init(elev=25, azim=45)

plt.tight_layout()
plt.show()
