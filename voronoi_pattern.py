
import numpy as np
import matplotlib.pyplot as plt

from shapely.geometry import MultiPoint, box
from shapely.ops import voronoi_diagram, unary_union

# ======================================
# 1. PARAMETROS
# ======================================

largura = 200
altura = 230

n_pontos = 40

# Largura nominal das paredes
parede = 3

# Margem nas extremidades
margem = 6

# ======================================
# 2. GERACAO DOS PONTOS
# ======================================

rng = np.random.default_rng(42)

pontos = rng.uniform(
    low=[0, 0],
    high=[largura, altura],
    size=(n_pontos, 2)
)

# ======================================
# 3. LIMITES DO PLANO
# ======================================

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

# ======================================
# 4. DIAGRAMA DE VORONOI
# ======================================

diagrama = voronoi_diagram(
    MultiPoint(pontos),
    envelope=plano
)

# ======================================
# 5. GERACAO DAS ABERTURAS
# ======================================

aberturas = []

for celula in diagrama.geoms:

    # Limita a celula ao plano
    celula = celula.intersection(plano)

    # Reduz o tamanho da celula
    abertura = celula.buffer(
        -parede / 2
    )

    # Preserva as margens
    abertura = abertura.intersection(
        area_interna
    )

    if not abertura.is_empty:
        aberturas.append(abertura)

# ======================================
# 6. UNIAO DAS ABERTURAS
# ======================================

vazios = unary_union(aberturas)

# Remove as aberturas do plano
estrutura = plano.difference(vazios)

# ======================================
# 7. CALCULO DAS AREAS
# ======================================

area_total = plano.area
area_material = estrutura.area
area_vazada = vazios.area

porcentagem = (
    area_vazada / area_total
) * 100

print("===== ORTHO3D =====")

print(f"Area total: {area_total:.2f} mm2")

print(
    f"Area de material: "
    f"{area_material:.2f} mm2"
)

print(
    f"Area vazada: "
    f"{area_vazada:.2f} mm2"
)

print(
    f"Percentual vazado: "
    f"{porcentagem:.2f}%"
)

# ======================================
# 8. VISUALIZACAO
# ======================================

fig, ax = plt.subplots(figsize=(8, 9))

# Fundo representando o material
ax.add_patch(
    plt.Rectangle(
        (0, 0),
        largura,
        altura,
        color="teal"
    )
)

# Funcao para desenhar poligonos
def desenhar_abertura(geometria):

    if geometria.geom_type == "Polygon":

        x, y = geometria.exterior.xy

        ax.fill(
            x, y,
            color="white"
        )

    elif hasattr(geometria, "geoms"):

        for parte in geometria.geoms:
            desenhar_abertura(parte)

for abertura in aberturas:

    desenhar_abertura(abertura)

ax.set_xlim(0, largura)
ax.set_ylim(0, altura)

ax.set_aspect("equal")

ax.set_xlabel("X (mm)")
ax.set_ylabel("Y (mm)")

ax.set_title(
    "Ortho3D - Estrutura vazada"
)

plt.tight_layout()
plt.show()
