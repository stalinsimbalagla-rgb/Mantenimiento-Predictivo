# Mantenimiento-Predictivo
Sistema de manteniento predictivo, integrando indicadores Lean Maintenance, utilizando algoritmo XGBoost

Utilizacion del Código

1. Tener instalado Python 3.10
2. Tener instalado las siguientes librerias de Python
    - Pandas
    - NumPy
    - XGBoost
    - OpenPyXL
3. Orden De ejecución del Codigo
  3.1. Abrir en la plataforma IDLE Python "1. Codigo_XGBoost.py"
  3.2. Ejecutar el codigo presionando "F5" automaticamente leera el archivo Excel "motores.xlsx"
  3.3. Una vez ejecutado el codigo nos mostrara como resultado otro archivo Excel llamado "resultados_motores.xlsx"
  3.4. Luego abrir el archivo "Tablero.pbix" en el programa Power BI, donde se mostraran los KPI´s y Predicciones del sistema
       o ingresar al siguiente enlace: https://app.powerbi.com/groups/me/reports/ae9094ed-18ee-45b9-8e91-8ff10d3a46a6/f8432271aaa2b8175d30?experience=power-bi&bookmarkGuid=875e34f5eb3c0b497004
  3.5. Para la evaluacion del sistema mediante codigo, descargamos el archivo "2. Evaluación_de_Codigo.py" y posteriormente ejecutamos en Python: donde se visualizara
       los resultados de la confiabilidad del sistema.
  3.6. por ultimo descargamos y ejecutamos en Python el archivo "3. Matriz correlacion.py" el cual nos mostrará una matriz de correlacion del sistema
