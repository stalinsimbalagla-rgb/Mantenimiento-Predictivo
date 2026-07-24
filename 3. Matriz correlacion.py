import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ======================================================
# Cargar datos
# ======================================================

archivo = "resultados_motores.xlsx"

df = pd.read_excel(
    archivo,
    sheet_name="Resumen"
)

# ======================================================
# Variables de estudio
# ======================================================

variables = [
    "MTBF (h)",
    "MTTR (h)",
    "Disponibilidad",
    "Confiabilidad",
    "Próxima Falla (h)"
]

datos = df[variables].copy()

# Convertir a numérico (por seguridad)
for col in variables:
    datos[col] = pd.to_numeric(datos[col], errors="coerce")

# Eliminar registros incompletos
datos = datos.dropna()

print(f"Registros utilizados: {len(datos)}")

# ======================================================
# Matriz de correlación de Pearson
# ======================================================

correlacion = datos.corr(method="pearson")

print("\nMatriz de correlación:\n")
print(correlacion)

# ======================================================
# Guardar en Excel
# ======================================================

with pd.ExcelWriter("Matriz_Correlacion_Pearson.xlsx") as writer:
    correlacion.to_excel(
        writer,
        sheet_name="Correlacion"
    )

print("\nMatriz guardada correctamente.")

# ======================================================
# Heatmap
# ======================================================

plt.figure(figsize=(8,6))

sns.set_style("white")

sns.heatmap(
    correlacion,
    annot=True,
    cmap="coolwarm",
    vmin=-1,
    vmax=1,
    linewidths=0.8,
    square=True,
    fmt=".3f",
    annot_kws={"size":11},
    cbar_kws={"label":"Coeficiente de Pearson"}
)

plt.title(
    "Matriz de Correlación de Pearson",
    fontsize=14,
    fontweight="bold"
)

plt.xticks(rotation=20, ha="right")
plt.yticks(rotation=0)

plt.tight_layout()

plt.savefig(
    "Matriz_Correlacion_Pearson.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()
