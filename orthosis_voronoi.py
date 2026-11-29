
import numpy as np
import matplotlib.pyplot as plt
import trimesh

from shapely.geometry import MultiPoint, box
from shapely.ops import voronoi_diagram, unary_union
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# ======================================
# 1. PARAMETROS DO ANTEBRACO
# ======================================

L = 230

# Semieixos do pulso
a0 = 25
b0 = 17.5

# Semieixos do antebraco superior
a1 = 40
b1 = 30

# Parametros geometricos experimentais
folga = 2
espessura = 3

# ======================================
# 2. PARAMETROS DO VORONOI
# ======================================

largura = 100
altura = L

n_pontos = 25
parede = 3
margem = 6

# Resolucao da triangulacao
area_maxima = 4

# ======================================
# 3. GERACAO DO PADRAO 2D
# ======================================

def gerar_padrao():

    rng = np.random.default_rng(42)

    pontos = rng.uniform(
        low=[0, 0],
        high=[largura, altura],
        size=(n_pontos, 2)
    )

    plano = box(
        0, 0,
        largura, altura
    )

    area_interna = box(
        margem,
        margem,
        largura - margem,
        altura - margem
    )

    diagrama = voronoi_diagram(
        MultiPoint(pontos),
        envelope=plano
    )

    aberturas = []

    for celula in diagrama.geoms:

        celula = celula.intersection(plano)

        abertura = celula.buffer(
            -parede / 2
        )

        abertura = abertura.intersection(
            area_interna
        )

        if not abertura.is_empty:
            aberturas.append(abertura)

    vazios = unary_union(aberturas)

    estrutura = plano.difference(vazios)

    return estrutura, vazios


# ======================================
# 4. EXTRUSAO DO PADRAO
# ======================================

def extrudar_padrao(estrutura):

    malha = trimesh.creation.extrude_polygon(
        estrutura,
        height=espessura,
        engine="triangle",
        triangle_args=f"pq25a{area_maxima}"
    )

    return malha


# ======================================
# 5. MAPEAMENTO PARAMETRICO 3D
# ======================================

def curvar_malha(malha_plana, angulo_inicial):

    malha = malha_plana.copy()

    vertices = malha.vertices.copy()

    # Coordenadas do modelo plano
    u = vertices[:, 0]
    v = vertices[:, 1]
    r = vertices[:, 2]

    # Cada metade ocupa 180 graus
    theta = (
        angulo_inicial
        + (u / largura) * np.pi
    )

    # Interpolacao dos semieixos
    t = v / L

    A = a0 + (a1 - a0) * t
    B = b0 + (b1 - b0) * t

    # Mapeamento para o espaco 3D
    X = (
        A + folga + r
    ) * np.cos(theta)

    Y = (
        B + folga + r
    ) * np.sin(theta)

    Z = v

    # Atualizacao dos vertices
    malha.vertices = np.column_stack([
        X, Y, Z
    ])

    # Corrige a orientacao das normais
    malha.fix_normals()

    return malha


# ======================================
# 6. VALIDACAO E EXPORTACAO
# ======================================

def validar_exportar(malha, nome):

    print(f"\n===== {nome} =====")

    print("Vertices:", len(malha.vertices))
    print("Faces:", len(malha.faces))

    print(
        "Malha fechada:",
        malha.is_watertight
    )

    print(
        "Orientacao consistente:",
        malha.is_winding_consistent
    )

    print(
        "Volume valido:",
        malha.is_volume
    )

    print(
        "Componentes:",
        len(malha.split(only_watertight=False))
    )

    print(
        f"Volume de material: "
        f"{malha.volume / 1000:.2f} cm3"
    )

    if malha.is_watertight and malha.is_volume:

        malha.export(nome + ".stl")

        print("Arquivo STL exportado!")

    else:

        print("ERRO: malha invalida.")


# ======================================
# 7. GERACAO DAS DUAS METADES
# ======================================

estrutura, vazios = gerar_padrao()

malha_plana = extrudar_padrao(estrutura)

# Primeira metade: 0 a 180 graus
metade_1 = curvar_malha(
    malha_plana,
    angulo_inicial=0
)

# Segunda metade: 180 a 360 graus
metade_2 = curvar_malha(
    malha_plana,
    angulo_inicial=np.pi
)

# ======================================
# 8. INFORMACOES GEOMETRICAS
# ======================================

area_total = largura * altura

percentual_vazado = (
    vazios.area / area_total
) * 100

print("===== ORTHO3D =====")

print(
    f"Area vazada no plano: "
    f"{percentual_vazado:.2f}%"
)

validar_exportar(
    metade_1,
    "ortese_metade_1"
)

validar_exportar(
    metade_2,
    "ortese_metade_2"
)

# ======================================
# 9. VISUALIZACAO
# ======================================

fig = plt.figure(figsize=(15, 8))

# --------------------------------------
# PADRAO BIDIMENSIONAL
# --------------------------------------

ax1 = fig.add_subplot(131)

ax1.add_patch(
    plt.Rectangle(
        (0, 0),
        largura,
        altura,
        color="teal"
    )
)

def desenhar_aberturas(geometria):

    if geometria.geom_type == "Polygon":

        x, y = geometria.exterior.xy

        ax1.fill(x, y, color="white")

    elif hasattr(geometria, "geoms"):

        for parte in geometria.geoms:
            desenhar_aberturas(parte)

desenhar_aberturas(vazios)

ax1.set_xlim(0, largura)
ax1.set_ylim(0, altura)

ax1.set_aspect("equal")

ax1.set_title("Padrao de Voronoi 2D")

ax1.set_xlabel("U (mm)")
ax1.set_ylabel("V (mm)")

# --------------------------------------
# FUNCAO DE RENDERIZACAO
# --------------------------------------

def desenhar_malha(ax, malha, cor):

    triangulos = malha.vertices[malha.faces]

    # Vetor da fonte luminosa
    luz = np.array([1, 1, 2], dtype=float)
    luz /= np.linalg.norm(luz)

    # Iluminacao difusa
    intensidade = np.clip(
        malha.face_normals @ luz,
        0,
        1
    )

    # Componente ambiente
    intensidade = 0.35 + 0.65 * intensidade

    cor_base = np.array(cor)

    cores = (
        intensidade[:, None] * cor_base
    )

    colecao = Poly3DCollection(
        triangulos,
        facecolors=cores,
        edgecolors="none"
    )

    ax.add_collection3d(colecao)


def configurar_eixos(ax, limite=65):

    ax.set_xlim(-limite, limite)
    ax.set_ylim(-limite, limite)
    ax.set_zlim(0, L)

    ax.set_box_aspect([
        2 * limite,
        2 * limite,
        L
    ])

    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")

    ax.view_init(elev=20, azim=35)


# --------------------------------------
# ORTESE MONTADA
# --------------------------------------

ax2 = fig.add_subplot(
    132,
    projection="3d"
)

desenhar_malha(
    ax2,
    metade_1,
    [0.10, 0.75, 0.75]
)

desenhar_malha(
    ax2,
    metade_2,
    [0.10, 0.75, 0.75]
)

configurar_eixos(ax2)

ax2.set_title("Ortese montada")

# --------------------------------------
# VISTA EXPLODIDA
# --------------------------------------

ax3 = fig.add_subplot(
    133,
    projection="3d"
)

parte_1 = metade_1.copy()
parte_2 = metade_2.copy()

# Transladar as metades
parte_1.apply_translation([0, 25, 0])
parte_2.apply_translation([0, -25, 0])

desenhar_malha(
    ax3,
    parte_1,
    [0.10, 0.75, 0.75]
)

desenhar_malha(
    ax3,
    parte_2,
    [0.20, 0.55, 0.85]
)

configurar_eixos(ax3, limite=80)

ax3.set_title("Vista explodida")

plt.tight_layout()
plt.show()
