
import numpy as np
import matplotlib.pyplot as plt

# Semieixos da elipse (mm)
a = 35
b = 25

# Quantidade de pontos
n = 100

# Angulos de 0 a 2*pi
theta = np.linspace(0, 2 * np.pi, n)

# Equacoes parametricas
x = a * np.cos(theta)
y = b * np.sin(theta)

# Visualizacao
plt.figure(figsize=(7, 7))
plt.plot(x, y, color="teal")
plt.scatter(x, y, s=8, color="teal")

plt.axhline(0, color="gray")
plt.axvline(0, color="gray")

plt.xlabel("X (mm)")
plt.ylabel("Y (mm)")
plt.title("Secao transversal do antebraco")
plt.axis("equal")
plt.grid(True)

plt.show()
