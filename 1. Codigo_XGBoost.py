import pandas as pd
import numpy as np
from datetime import datetime
from openpyxl import load_workbook
import warnings
from xgboost import XGBRegressor
import os
import joblib

# ==============================
# Ignorar warnings innecesarios
# ==============================
warnings.filterwarnings("ignore")

# ==============================
# 1. LEER ARCHIVO EXCEL ORIGINAL
# ==============================
df = pd.read_excel("motores.xlsx")
df['Fecha'] = pd.to_datetime(df['Fecha'], dayfirst=True)

# ==============================
# 2. CALCULAR INDICADORES LEAN
# ==============================
resultados = []
for motor, datos_motor in df.groupby("MOTOR"):
    datos_motor = datos_motor.sort_values("Fecha").copy()

    fechas_fallas = datos_motor.loc[datos_motor['Falla'] == 1, 'Fecha']
    mantenimientos = datos_motor.loc[datos_motor['Mantenimiento'] == 1]

    mtbf = (fechas_fallas.diff().dropna().dt.total_seconds().mean() / 3600) if len(fechas_fallas) > 1 else 0
    mttr = mantenimientos['Tiempo de Reparacion (h)'].mean() if not mantenimientos.empty else 0
    disponibilidad = mtbf / (mtbf + mttr) if mtbf > 0 and mttr > 0 else 0
    tiempo_ref = 720
    confiabilidad = np.exp(-tiempo_ref / mtbf) if mtbf > 0 else 0

    total_tiempo = (datos_motor['Fecha'].max() - datos_motor['Fecha'].min()).days * 24
    tiempo_operativo = total_tiempo - datos_motor['Tiempo de Reparacion (h)'].sum()
    rendimiento = tiempo_operativo / total_tiempo if total_tiempo > 0 else 0

    resultados.append({
        "MOTOR": motor,
        "Nombre": datos_motor['Nombre'].iloc[0],
        "MTBF (h)": mtbf,
        "MTTR (h)": mttr,
        "Disponibilidad": disponibilidad,
        "Confiabilidad": confiabilidad,
        "Rendimiento": rendimiento
    })

df_indicadores = pd.DataFrame(resultados)

# ==============================
# 3. TIEMPO HASTA PRÓXIMA FALLA
# ==============================
df['Tiempo hasta próxima falla (h)'] = df.groupby('MOTOR')['Fecha'].shift(-1) - df['Fecha']
df['Tiempo hasta próxima falla (h)'] = df['Tiempo hasta próxima falla (h)'].dt.total_seconds() / 3600

# ==============================
# 4. PREDICCIÓN CON XGBOOST (INCREMENTAL)
# ==============================
columnas_modelo = ['Falla', 'Mantenimiento', 'Tiempo de Reparacion (h)']
fallas = df[df['Falla'] == 1].dropna(subset=['Tiempo hasta próxima falla (h)'])

baja_conf_motor = {}
for motor, datos_motor in df.groupby("MOTOR"):
    fallas_motor = datos_motor[datos_motor['Falla'] == 1]
    min_nunique = fallas_motor[columnas_modelo].nunique().min() if not fallas_motor.empty else 2
    baja_conf_motor[motor] = min_nunique < 2

ruta_modelo = "modelo_xgb_incremental.pkl"

if len(fallas) >= 2:
    X = fallas[columnas_modelo].copy()
    y = fallas['Tiempo hasta próxima falla (h)'].values

    if os.path.exists(ruta_modelo):
        # Cargar modelo previo y continuar entrenamiento
        xgb_model = joblib.load(ruta_modelo)
        xgb_model.fit(X, y, xgb_model=xgb_model.get_booster())
    else:
        # Entrenamiento inicial
        xgb_model = XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.1,
            objective='reg:squarederror',
            missing=np.nan,
            random_state=42
        )
        xgb_model.fit(X, y)

    # Guardar modelo actualizado
    joblib.dump(xgb_model, ruta_modelo)

    X_all = df[columnas_modelo].copy()
    df['Predicción Próxima Falla (h)'] = xgb_model.predict(X_all)
else:
    df['Predicción Próxima Falla (h)'] = 0

# ==============================
# 5. UNIR INDICADORES
# ==============================
df_final = df.merge(df_indicadores, on=["MOTOR", "Nombre"], how="left")

# ==============================
# 6. PORCENTAJE POR FECHA + ESTADO
# ==============================
dos_anos_horas = 2 * 365 * 24
ultimo_evento = df_final.groupby('MOTOR')['Fecha'].max().to_dict()
fecha_actual = datetime.now()

def porcentaje_fecha(motor):
    fecha_evento = ultimo_evento.get(motor, pd.Timestamp.min)
    horas_transcurridas = (fecha_actual - fecha_evento).total_seconds() / 3600
    pct = (horas_transcurridas / dos_anos_horas) * 100
    return max(0, min(pct, 100))

df_resumen = df_final.groupby(['MOTOR', 'Nombre']).agg({
    'MTBF (h)': 'first',
    'MTTR (h)': 'first',
    'Disponibilidad': 'first',
    'Confiabilidad': 'first',
    'Rendimiento': 'first'
}).reset_index()

df_resumen['Porcentaje por Fecha'] = df_resumen['MOTOR'].apply(porcentaje_fecha)

def estado_mantenimiento_porcentaje(p):
    if 91 <= p <= 100:
        return "REALIZAR MANTENIMIENTO"
    elif 81 <= p <= 90:
        return "FALLA PROXIMA"
    elif 71 <= p <= 80:
        return "VERIFICAR"
    elif 61 <= p <= 70:
        return "NORMAL"
    elif 51 <= p <= 60:
        return "ESTABLE"
    else:
        return "NO MANTENIMIENTO"

df_resumen['Prediccion'] = df_resumen['MOTOR'].apply(
    lambda m: "Predicción con baja confiabilidad" if baja_conf_motor.get(m, False) else ""
)

# ==============================
# ACCIÓN RECOMENDADA
# ==============================
def accion_recomendada(conf):
    try:
        conf = float(conf)
    except:
        return "Valor de confiabilidad inválido"

    if conf == 0: return "Monitorear desde instalación"
    if 0.98 <= conf <= 1.00: return "Motor confiable. Revisión rutinaria"
    if 0.95 <= conf < 0.98: return "Buen estado, vigilar posibles signos"
    if 0.90 <= conf < 0.95: return "Requiere monitoreo frecuente"
    if 0.85 <= conf < 0.90: return "Riesgo de falla"
    return "Mantenimiento urgente"

df_resumen['Accion Recomendada'] = df_resumen['Confiabilidad'].apply(accion_recomendada)

df_resumen['Estado Mantenimiento'] = df_resumen.apply(
    lambda row: "MOTOR NUEVO" if row['MTBF (h)'] == 0 and row['MTTR (h)'] == 0 else estado_mantenimiento_porcentaje(row['Porcentaje por Fecha']),
    axis=1
)

# ==============================
# 6.1 PRÓXIMA FALLA REAL
# ==============================
def proxima_falla_real(motor):
    fecha_ultimo = ultimo_evento.get(motor, None)
    if fecha_ultimo is None:
        return 0
    horas_transcurridas = (fecha_actual - fecha_ultimo).total_seconds() / 3600
    return dos_anos_horas - horas_transcurridas

df_resumen['Próxima Falla (h)'] = df_resumen['MOTOR'].apply(proxima_falla_real)

df_resumen['Accion Próxima Falla'] = df_resumen['Próxima Falla (h)'].apply(
    lambda x:
        "Mantenimiento urgente" if x <= 0 else
        "Mantenimiento preventivo" if 0 < x < 1752 else
        "Monitorear semanalmente" if 1752 <= x < 3328.8 else
        "Mantenimiento programado"
)

# ==============================
# 6.2 FORMATEO FINAL
# ==============================
if 'Rendimiento' in df_resumen.columns:
    df_resumen.drop(columns=['Rendimiento'], inplace=True)

for col in ['Confiabilidad', 'Porcentaje por Fecha', 'Próxima Falla (h)']:
    if col in df_resumen.columns:
        df_resumen[col] = df_resumen[col].round(3)

df_resumen['Fecha Ultimo Mtto'] = df_resumen['MOTOR'].apply(lambda m: ultimo_evento.get(m, pd.NaT))
df_resumen['Fecha Ultimo Mtto'] = pd.to_datetime(df_resumen['Fecha Ultimo Mtto']).dt.strftime('%Y-%m-%d')

cols = df_resumen.columns.tolist()

if 'Accion Recomendada' in cols:
    cols.remove('Accion Recomendada')

if 'Confiabilidad' in cols:
    idx_confiab = cols.index('Confiabilidad')
    cols.insert(idx_confiab + 1, 'Accion Recomendada')

df_resumen = df_resumen[cols]

# ==============================
# 7. EXPORTAR A EXCEL
# ==============================
archivo_salida = "resultados_motores.xlsx"
with pd.ExcelWriter(archivo_salida, engine='openpyxl') as writer:
    df_final.to_excel(writer, sheet_name="Detalle", index=False)
    df_resumen.to_excel(writer, sheet_name="Resumen", index=False)

print(f"Archivo exportado con aprendizaje incremental: {archivo_salida}")
