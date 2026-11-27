"""Genera el notebook de carga para Fabric a partir de celdas en texto plano."""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "notebooks", "01_cargar_datos.ipynb")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

RAW = "https://raw.githubusercontent.com/REEMPLAZAR-ORG/fabric-iq-mroh-workshop/main"

cells = []


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip().split("\n")})


def code(text):
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {},
                  "outputs": [], "source": text.strip().split("\n")})


md(f"""
# Workshop de Fabric IQ — Carga de datos

Dataset sintetico de un grupo MRO ficticio (**AeroNova MRO Group**), con 4 OpCos.
Ningun dato proviene de un cliente real.

**Antes de ejecutar:** adjunta un Lakehouse a este notebook (panel izquierdo, *Add lakehouse*).

Este notebook crea 7 tablas Delta en el Lakehouse:

| Tabla | Filas | Para que sirve |
|---|---|---|
| `opco` | 4 | Sitios del grupo |
| `date` | 1.096 | Dimension de fecha, 2024-2026 |
| `aircraft` | 120 | Flota atendida |
| `visit` | ~500 | Visitas de mantenimiento, con TAT plan vs real |
| `work_order` | ~29.000 | Ordenes de trabajo, rutinarias y no rutinarias |
| `engineering_authorization` | 1.800 | EA con hallazgos, disposicion y texto bilingue |
| `part_consumption` | ~52.000 | Consumo de materiales |

El vocabulario es **bilingue a proposito**: hay columnas `_es` y `_en`.
Asi probamos que el agente responda en el idioma del usuario.
""")

md("""
## 1. Configuracion

Si tu tenant bloquea la salida a GitHub, pon `USAR_URL = False`, sube los CSV a
`Files/raw/` en el Lakehouse y vuelve a ejecutar.
""")

code(f"""
USAR_URL = True
RAW_BASE = "{RAW}"
RUTA_LOCAL = "Files/raw"          # usada cuando USAR_URL = False
ESQUEMA_DESTINO = ""              # dejar vacio salvo que uses lakehouse con esquemas

TABLAS = {{
    "opco":                      "data/batch/opco.csv",
    "date":                      "data/batch/date.csv",
    "aircraft":                  "data/batch/aircraft.csv",
    "visit":                     "data/batch/visit.csv",
    "work_order":                "data/batch/work_order.csv",
    "engineering_authorization": "data/batch/engineering_authorization.csv",
    "part_consumption":          "data/batch/part_consumption.csv",
}}

EVENTOS = "data/realtime/work_order_events.csv"
print(f"{{len(TABLAS)}} tablas por cargar")
""")

md("""
## 2. Descarga

Trae los CSV a `Files/raw/` del Lakehouse. Si ya estan ahi, este paso los deja igual.
""")

code("""
import os, urllib.request

destino = "/lakehouse/default/Files/raw"
os.makedirs(destino, exist_ok=True)

if USAR_URL:
    for nombre, ruta in {**TABLAS, "work_order_events": EVENTOS}.items():
        local = f"{destino}/{os.path.basename(ruta)}"
        if os.path.exists(local):
            print(f"  ya estaba  {nombre}")
            continue
        try:
            urllib.request.urlretrieve(f"{RAW_BASE}/{ruta}", local)
            print(f"  descargado {nombre:28s} {os.path.getsize(local)/1e6:6.1f} MB")
        except Exception as e:
            print(f"  ERROR      {nombre}: {e}")
            print("  -> pon USAR_URL = False y sube los CSV manualmente a Files/raw/")
            raise
else:
    print("Modo manual: se leeran los CSV que ya esten en Files/raw/")
""")

md("""
## 3. Carga a tablas Delta

Dos detalles que si importan para el rendimiento del agente:

- **Tipos correctos.** La ontologia solo acepta ciertos tipos. Una fecha guardada
  como texto no sirve para una serie de tiempo y obliga a convertir en cada consulta.
- **`OPTIMIZE` al final.** Evita el problema de muchos archivos pequenos, que es la
  causa mas comun de consultas lentas sobre un Lakehouse.
""")

code("""
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, DoubleType, DateType

CASTS = {
    "opco":    {"bay_count": IntegerType(), "opened_year": IntegerType()},
    "date":    {"date_key": DateType(), "year": IntegerType(), "quarter": IntegerType(),
                "month_number": IntegerType(), "day_of_month": IntegerType(),
                "iso_week": IntegerType(), "is_weekend": IntegerType()},
    "aircraft": {"year_built": IntegerType(), "total_flight_hours": IntegerType(),
                 "total_cycles": IntegerType()},
    "visit":   {"start_date": DateType(), "planned_end_date": DateType(),
                "actual_end_date": DateType(), "planned_tat_days": IntegerType(),
                "actual_tat_days": IntegerType(), "tat_variance_days": IntegerType()},
    "work_order": {"opened_date": DateType(), "planned_labor_hours": DoubleType(),
                   "actual_labor_hours": DoubleType()},
    "engineering_authorization": {"issue_date": DateType(),
                                  "estimated_repair_hours": DoubleType(),
                                  "reinspection_interval_days": IntegerType()},
    "part_consumption": {"consumption_date": DateType(), "quantity": IntegerType(),
                         "unit_cost_usd": DoubleType(), "total_cost_usd": DoubleType()},
}

for nombre, ruta in TABLAS.items():
    archivo = f"Files/raw/{os.path.basename(ruta)}"
    df = (spark.read.option("header", True).option("multiLine", True)
          .option("escape", '"').csv(archivo))
    for col, tipo in CASTS.get(nombre, {}).items():
        if col in df.columns:
            df = df.withColumn(col, F.col(col).cast(tipo))
    full = f"{ESQUEMA_DESTINO}.{nombre}" if ESQUEMA_DESTINO else nombre
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(full)
    print(f"  {nombre:28s} {df.count():>7,} filas")
""")

code("""
# Compactar: menos archivos, consultas mas rapidas y menos CU por consulta
for nombre in TABLAS:
    full = f"{ESQUEMA_DESTINO}.{nombre}" if ESQUEMA_DESTINO else nombre
    spark.sql(f"OPTIMIZE {full}")
    print(f"  optimizada {nombre}")
""")

md("""
## 4. Verificacion

Si algo de esto no cuadra, la ontologia y el agente heredaran el problema.
""")

code("""
print("Visitas por sitio y estado")
spark.sql('''
    SELECT opco_code, visit_status, COUNT(*) AS visitas,
           ROUND(AVG(tat_variance_days), 1) AS desvio_tat_dias
    FROM visit GROUP BY opco_code, visit_status ORDER BY opco_code, visit_status
''').show(30, False)

print("Engineering Authorizations por capitulo ATA y tipo de hallazgo (top 10)")
spark.sql('''
    SELECT ata_chapter, finding_type_en, COUNT(*) AS ea
    FROM engineering_authorization
    GROUP BY ata_chapter, finding_type_en ORDER BY ea DESC LIMIT 10
''').show(10, False)

print("Caso prioritario: corrosion en ala (ATA 57)")
spark.sql('''
    SELECT corrosion_level, disposition_es, COUNT(*) AS casos,
           ROUND(AVG(estimated_repair_hours), 1) AS horas_promedio
    FROM engineering_authorization
    WHERE ata_chapter = '57' AND finding_type_en = 'Corrosion'
    GROUP BY corrosion_level, disposition_es ORDER BY casos DESC
''').show(20, False)
""")

md("""
## 5. Opcional: eventos en el Lakehouse

Para la parte de tiempo real los eventos van al **Eventhouse**, no aqui.
Esta celda deja una copia en el Lakehouse solo para comparar el rendimiento de
las dos rutas durante la sesion.
""")

code("""
df_ev = (spark.read.option("header", True).csv("Files/raw/work_order_events.csv")
         .withColumn("event_time", F.to_timestamp("event_time"))
         .withColumn("pause_duration_min", F.col("pause_duration_min").cast(IntegerType())))
df_ev.write.mode("overwrite").option("overwriteSchema", "true") \\
     .format("delta").saveAsTable("work_order_events")
print(f"  work_order_events  {df_ev.count():,} filas")
spark.sql("OPTIMIZE work_order_events")
""")

md("""
---

Listo. Siguiente paso: **crear la ontologia**. Sigue `ontology/ONTOLOGIA.md` del repositorio.
""")

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Synapse PySpark", "language": "Python", "name": "synapse_pyspark"},
        "language_info": {"name": "python"},
        "microsoft": {"language": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print(f"Notebook escrito: {OUT} ({len(cells)} celdas)")
