"""Genera el notebook de enriquecimiento del modelo semantico."""
import json, os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "notebooks", "02_enriquecer_modelo.ipynb")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
cells = []


def _src(text):
    lines = text.strip().split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


def md(t):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": _src(t)})


def code(t):
    cells.append({"cell_type": "code", "execution_count": None, "metadata": {},
                  "outputs": [], "source": _src(t)})


md("""
# Enriquecer el modelo semantico

Microsoft lo dice directo: *un modelo inflado de columnas y medidas que nadie usa
le mete ruido al generador de DAX y baja la exactitud*. El metadato es lo que lo
corrige.

Este notebook aplica por codigo lo que nadie va a escribir a mano en 60 columnas:

| Que | Por que importa |
|---|---|
| Descripciones de tablas y columnas | El agente las lee para decidir que campo usar |
| Vocabulario bilingue en la descripcion | Encuentra el termino en espanol o en ingles |
| Ocultar llaves tecnicas | Evita que agrupe por un id sin sentido |
| Formato de numeros y fechas | La respuesta sale en la unidad que el negocio espera |
| Orden de los meses | Enero, Febrero, Marzo y no Abril, Agosto, Diciembre |
| Sin agregacion en anos y numeros de mes | Que no sume 2024 + 2025 = 4049 |
| Carpetas de medidas | Ordena el modelo para quien lo explora |

**Antes de ejecutar:** el modelo semantico `sm_mroh_workshop` tiene que existir, con
sus relaciones y medidas. Ver `semantic-model/MODELO-SEMANTICO.md`.
""")

md("""
## 1. Instalar semantic-link-labs

Da acceso al Tabular Object Model (TOM) desde el notebook. Despues de instalarlo
hay que **reiniciar la sesion de Spark**, que el propio `%pip install` avisa.
""")

code("""
%pip install -q semantic-link-labs
""")

code("""
import sempy_labs as labs
from sempy_labs.tom import connect_semantic_model

MODELO    = "sm_mroh_workshop"
WORKSPACE = None   # None = el workspace del notebook

print(f"Modelo objetivo: {MODELO}")
""")

md("""
## 2. El diccionario de negocio

Aqui vive todo el metadato, separado del codigo que lo aplica. Si manana cambia
una definicion, se cambia aqui y se vuelve a ejecutar.

Las descripciones llevan **los dos idiomas a proposito**. El agente las usa para
resolver a que campo se refiere la pregunta, asi que poner "orden de trabajo
(work order)" hace que encuentre el campo con cualquiera de los dos terminos.
""")

code('''
TABLAS = {
    "date": "Dimension de fecha (date dimension). Calendario del 2024 al 2026. "
            "Marcarla como tabla de fechas para que funcione la inteligencia de tiempo.",
    "opco": "Sitio de operacion del grupo (operating company, OpCo, planta, estacion). "
            "Cada OpCo es una instalacion de mantenimiento con sus bahias y certificaciones.",
    "aircraft": "Aeronave atendida (aircraft, avion, equipo, matricula). "
                "Incluye tipo, operador y horas y ciclos totales acumulados.",
    "visit": "Visita de mantenimiento (maintenance visit, check, evento de hangar, input). "
             "Es la unidad de produccion: una aeronave entra, se trabaja y sale. "
             "Aqui vive el TAT, planeado y real.",
    "work_order": "Orden de trabajo (work order, WO, tarjeta, task card). "
                  "Tarea dentro de una visita. Puede ser rutinaria o no rutinaria, "
                  "y se clasifica por capitulo ATA.",
    "engineering_authorization": "Engineering Authorization (EA, autorizacion de ingenieria, "
                                 "disposicion tecnica). Documento que aprueba como reparar un "
                                 "hallazgo. Es el corazon del caso de corrosion en ala.",
}

COLUMNAS = {
    "date": {
        "date_key": "Fecha (date). Llave de la dimension y columna que marca la tabla de fechas.",
        "year": "Ano calendario (year).",
        "quarter": "Numero de trimestre, 1 a 4 (quarter number).",
        "quarter_label": "Trimestre con ano, por ejemplo Q3 2026 (quarter label).",
        "month_number": "Numero de mes, 1 a 12 (month number). Ordena los nombres de mes.",
        "month_name_es": "Nombre del mes en espanol (month name).",
        "month_name_en": "Nombre del mes en ingles (month name).",
        "year_month": "Ano y mes como 2026-07 (year-month).",
        "day_of_month": "Dia del mes (day of month).",
        "iso_week": "Semana ISO del ano (ISO week).",
        "is_weekend": "1 si es sabado o domingo (weekend flag).",
    },
    "opco": {
        "opco_code": "Codigo del sitio, por ejemplo ANV-SAL (OpCo code, codigo de planta).",
        "opco_name": "Nombre del sitio (OpCo name, nombre de la planta).",
        "city": "Ciudad donde opera el sitio (city).",
        "country_code": "Pais del sitio en codigo ISO de dos letras (country).",
        "timezone": "Zona horaria del sitio (time zone).",
        "bay_count": "Numero de bahias de mantenimiento disponibles (bays, lineas, docks). "
                     "Es la medida de capacidad instalada del sitio.",
        "opened_year": "Ano de apertura del sitio (opened year).",
        "certifications": "Certificaciones aeronauticas vigentes, por ejemplo FAA Part-145 "
                          "o EASA Part-145 (certifications, habilitaciones).",
    },
    "aircraft": {
        "aircraft_id": "Identificador interno de la aeronave (aircraft id).",
        "registration": "Matricula de la aeronave (registration, tail number, matricula).",
        "aircraft_type": "Modelo de aeronave, por ejemplo A320-200 (aircraft type, modelo, flota).",
        "manufacturer": "Fabricante: Airbus, Boeing o Embraer (manufacturer, fabricante).",
        "category": "Categoria: Narrowbody, Widebody o Regional (category, fuselaje).",
        "operator_name": "Aerolinea propietaria u operadora (operator, customer, cliente, aerolinea).",
        "year_built": "Ano de fabricacion (year built).",
        "total_flight_hours": "Horas de vuelo totales acumuladas (total flight hours, TFH).",
        "total_cycles": "Ciclos totales acumulados, un ciclo es un despegue y aterrizaje "
                        "(total cycles, TC).",
    },
    "visit": {
        "visit_id": "Identificador de la visita (visit id).",
        "opco_code": "Sitio donde se realiza la visita (OpCo).",
        "aircraft_id": "Aeronave atendida (aircraft id).",
        "registration": "Matricula de la aeronave atendida (registration, matricula).",
        "aircraft_type": "Modelo de la aeronave atendida (aircraft type, modelo).",
        "operator_name": "Aerolinea cliente de la visita (operator, cliente).",
        "check_type": "Tipo de chequeo: C-Check, D-Check, HMV, Cabin Modification, Paint o "
                      "Cargo Conversion (check type, tipo de evento).",
        "bay_id": "Bahia asignada a la visita (bay, dock, linea).",
        "start_date": "Fecha de ingreso de la aeronave (induction date, fecha de entrada).",
        "planned_end_date": "Fecha de salida planeada (planned redelivery).",
        "actual_end_date": "Fecha de salida real (actual redelivery). Vacia si no ha cerrado.",
        "planned_tat_days": "TAT planeado en dias (planned turnaround time).",
        "actual_tat_days": "TAT real en dias (actual turnaround time).",
        "tat_variance_days": "Dias de desvio entre el TAT planeado y el real (TAT variance). "
                             "Positivo significa que la visita cerro tarde.",
        "visit_status": "Estado: Completed, In Progress o Planned (visit status, estado).",
    },
    "work_order": {
        "work_order_id": "Identificador de la orden de trabajo (work order id, WO).",
        "visit_id": "Visita a la que pertenece la orden (visit id).",
        "opco_code": "Sitio donde se ejecuta la orden (OpCo).",
        "ata_chapter": "Capitulo ATA de dos digitos que clasifica el sistema intervenido, "
                       "por ejemplo 57 para alas (ATA chapter, capitulo).",
        "ata_chapter_name_en": "Nombre del capitulo ATA en ingles (ATA chapter name).",
        "ata_chapter_name_es": "Nombre del capitulo ATA en espanol (nombre del capitulo).",
        "wo_type": "Routine o Non-Routine (work order type). Non-Routine es el trabajo que "
                   "aparece fuera del plan al abrir la aeronave.",
        "description_es": "Descripcion de la tarea en espanol (task description).",
        "description_en": "Descripcion de la tarea en ingles (task description).",
        "planned_labor_hours": "Horas hombre planeadas (planned man-hours, HH planeadas).",
        "actual_labor_hours": "Horas hombre reales cargadas (actual man-hours, HH reales).",
        "wo_status": "Estado: Open, In Work, On Hold, Closed o Cancelled (work order status).",
        "opened_date": "Fecha de apertura de la orden (opened date).",
        "skill_area": "Especialidad que ejecuta: Structures, Avionics, Interiors, Powerplant "
                      "o Systems (skill area, especialidad, taller).",
    },
    "engineering_authorization": {
        "ea_number": "Numero de la Engineering Authorization (EA number).",
        "work_order_id": "Orden de trabajo que origino la EA (work order id).",
        "visit_id": "Visita en la que se detecto el hallazgo (visit id).",
        "opco_code": "Sitio que emitio la EA (OpCo).",
        "aircraft_type": "Modelo de aeronave sobre el que aplica la EA (aircraft type, flota).",
        "ata_chapter": "Capitulo ATA del hallazgo. 57 es alas (ATA chapter).",
        "finding_type_en": "Tipo de hallazgo en ingles: Corrosion, Crack, Dent, Delamination, "
                           "Wear, Lightning Strike o Erosion (finding type).",
        "finding_type_es": "Tipo de hallazgo en espanol: corrosion, fisura, abolladura y otros "
                           "(tipo de hallazgo, dano).",
        "corrosion_level": "Nivel de corrosion segun el SRM: Level 1, 2 o 3 (corrosion level). "
                           "Vacio cuando el hallazgo no es corrosion.",
        "location_description": "Ubicacion exacta del hallazgo en la estructura, con estacion, "
                                "larguero o costilla (location, ubicacion).",
        "disposition_en": "Disposicion aprobada en ingles: Repair per SRM, Blend-out, Doubler "
                          "Installation y otras (disposition).",
        "disposition_es": "Disposicion aprobada en espanol (disposicion, accion correctiva).",
        "estimated_repair_hours": "Horas hombre estimadas para ejecutar la reparacion "
                                  "(estimated repair man-hours).",
        "reinspection_interval_days": "Dias hasta la proxima inspeccion exigida por la EA "
                                      "(reinspection interval). Vacio si no aplica.",
        "ea_status": "Estado: Approved, Superseded o Draft (EA status). Superseded significa "
                     "que otra EA la reemplazo y no debe usarse como precedente vigente.",
        "issue_date": "Fecha de emision de la EA (issue date).",
        "summary_en": "Resumen tecnico del hallazgo y su disposicion, en ingles (summary).",
        "summary_es": "Resumen tecnico del hallazgo y su disposicion, en espanol (resumen).",
        "document_url": "Enlace al PDF de la EA en SharePoint (document link).",
    },
}

# Llaves tecnicas: existen para las relaciones, no para que nadie agrupe por ellas
OCULTAR = {
    "visit": ["aircraft_id"],
    "work_order": ["visit_id", "opco_code"],
    "engineering_authorization": ["work_order_id", "visit_id"],
    "date": ["month_number"],
}

FORMATOS = {
    "date":   {"date_key": "yyyy-mm-dd"},
    "visit":  {"start_date": "yyyy-mm-dd", "planned_end_date": "yyyy-mm-dd",
               "actual_end_date": "yyyy-mm-dd", "planned_tat_days": "#,##0",
               "actual_tat_days": "#,##0", "tat_variance_days": "#,##0"},
    "work_order": {"opened_date": "yyyy-mm-dd", "planned_labor_hours": "#,##0.0",
                   "actual_labor_hours": "#,##0.0"},
    "engineering_authorization": {"issue_date": "yyyy-mm-dd",
                                  "estimated_repair_hours": "#,##0.0"},
    "aircraft": {"total_flight_hours": "#,##0", "total_cycles": "#,##0"},
}

# Columnas numericas que son etiquetas, no cantidades: sumarlas no significa nada
SIN_AGREGACION = {
    "date": ["year", "quarter", "month_number", "day_of_month", "iso_week", "is_weekend"],
    "opco": ["opened_year", "bay_count"],
    "aircraft": ["year_built"],
}

# Ordenar los nombres de mes por su numero, no alfabeticamente
ORDENAR_POR = {"date": {"month_name_es": "month_number", "month_name_en": "month_number"}}

CATEGORIAS = {"opco": {"city": "City", "country_code": "Country"}}

CARPETAS = {
    "Visitas completadas": "Produccion", "TAT real promedio": "Produccion",
    "Desvio TAT promedio": "Produccion", "Visitas a tiempo %": "Produccion",
    "Horas reales": "Trabajo", "Horas no rutinarias": "Trabajo",
    "Horas no rutinarias %": "Trabajo", "Desvio de horas %": "Trabajo",
    "EA emitidas": "Ingenieria", "EA de corrosion": "Ingenieria",
    "EA de corrosion en ala": "Ingenieria", "Horas de reparacion estimadas": "Ingenieria",
    "Desvio TAT trimestre anterior": "Tiempo", "Desvio TAT variacion": "Tiempo",
    "Horas no rutinarias ano anterior": "Tiempo", "Horas no rutinarias variacion %": "Tiempo",
}

FORMATO_MEDIDAS = {
    "Visitas a tiempo %": "0.0%", "Horas no rutinarias %": "0.0%",
    "Desvio de horas %": "0.0%", "Horas no rutinarias variacion %": "0.0%",
    "TAT real promedio": "#,##0.0", "Desvio TAT promedio": "#,##0.0",
    "Desvio TAT trimestre anterior": "#,##0.0", "Desvio TAT variacion": "#,##0.0",
    "Horas reales": "#,##0.0", "Horas no rutinarias": "#,##0.0",
    "Horas de reparacion estimadas": "#,##0.0",
    "Visitas completadas": "#,##0", "EA emitidas": "#,##0",
    "EA de corrosion": "#,##0", "EA de corrosion en ala": "#,##0",
    "Horas no rutinarias ano anterior": "#,##0.0",
}

total = sum(len(v) for v in COLUMNAS.values())
print(f"{len(TABLAS)} tablas y {total} columnas por documentar")
''')

md("""
## 3. Aplicarlo

Cada paso va envuelto por separado y reporta lo que hizo. Si una propiedad no la
soporta tu version del modelo, ese paso falla solo y el resto sigue aplicandose.
""")

code('''
aplicados, omitidos = [], []


def intentar(etiqueta, fn):
    try:
        fn()
        aplicados.append(etiqueta)
    except Exception as e:
        omitidos.append(f"{etiqueta}: {type(e).__name__} {e}")


with connect_semantic_model(dataset=MODELO, workspace=WORKSPACE, readonly=False) as tom:

    tablas = {t.Name: t for t in tom.model.Tables}
    print("Tablas en el modelo:", ", ".join(sorted(tablas)))
    print()

    # --- descripciones de tabla ---
    for nombre, desc in TABLAS.items():
        if nombre in tablas:
            intentar(f"tabla {nombre}", lambda t=tablas[nombre], d=desc: setattr(t, "Description", d))

    # --- descripciones de columna ---
    for tabla, cols in COLUMNAS.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col, desc in cols.items():
            if col in existentes:
                intentar(f"{tabla}.{col} desc",
                         lambda c=existentes[col], d=desc: setattr(c, "Description", d))

    # --- ocultar llaves tecnicas ---
    for tabla, cols in OCULTAR.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col in cols:
            if col in existentes:
                intentar(f"{tabla}.{col} oculta",
                         lambda c=existentes[col]: setattr(c, "IsHidden", True))

    # --- formatos ---
    for tabla, cols in FORMATOS.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col, fmt in cols.items():
            if col in existentes:
                intentar(f"{tabla}.{col} formato",
                         lambda c=existentes[col], f=fmt: setattr(c, "FormatString", f))

    # --- sin agregacion ---
    import Microsoft.AnalysisServices.Tabular as TOM
    sin_agregar = getattr(TOM.AggregateFunction, "None")
    for tabla, cols in SIN_AGREGACION.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col in cols:
            if col in existentes:
                intentar(f"{tabla}.{col} sin agregacion",
                         lambda c=existentes[col]: setattr(c, "SummarizeBy", sin_agregar))

    # --- orden por columna ---
    for tabla, pares in ORDENAR_POR.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col, por in pares.items():
            if col in existentes and por in existentes:
                intentar(f"{tabla}.{col} ordenada por {por}",
                         lambda c=existentes[col], p=existentes[por]: setattr(c, "SortByColumn", p))

    # --- categorias de datos ---
    for tabla, cols in CATEGORIAS.items():
        if tabla not in tablas:
            continue
        existentes = {c.Name: c for c in tablas[tabla].Columns}
        for col, cat in cols.items():
            if col in existentes:
                intentar(f"{tabla}.{col} categoria {cat}",
                         lambda c=existentes[col], x=cat: setattr(c, "DataCategory", x))

    # --- medidas: carpeta y formato ---
    medidas = {m.Name: m for t in tom.model.Tables for m in t.Measures}
    print("Medidas encontradas:", len(medidas))
    for nombre, carpeta in CARPETAS.items():
        if nombre in medidas:
            intentar(f"medida {nombre} carpeta",
                     lambda m=medidas[nombre], c=carpeta: setattr(m, "DisplayFolder", c))
    for nombre, fmt in FORMATO_MEDIDAS.items():
        if nombre in medidas:
            intentar(f"medida {nombre} formato",
                     lambda m=medidas[nombre], f=fmt: setattr(m, "FormatString", f))

print(f"\\nAplicados: {len(aplicados)}")
print(f"Omitidos:  {len(omitidos)}")
for o in omitidos[:15]:
    print("   ", o)
''')

md("""
## 4. Revisar el resultado

Si alguna columna aparece sin descripcion, el agente va a tener que adivinar para
que sirve. Esa es exactamente la fuente de un DAX equivocado.
""")

code('''
import pandas as pd

filas = []
with connect_semantic_model(dataset=MODELO, workspace=WORKSPACE, readonly=True) as tom:
    for t in tom.model.Tables:
        for c in t.Columns:
            if str(c.Type) == "RowNumber":
                continue
            filas.append({
                "tabla": t.Name,
                "columna": c.Name,
                "oculta": bool(c.IsHidden),
                "formato": str(c.FormatString or ""),
                "descripcion": (str(c.Description or "")[:70]),
            })

df = pd.DataFrame(filas)
sin_desc = df[df["descripcion"] == ""]
print(f"Columnas totales:          {len(df)}")
print(f"Columnas sin descripcion:  {len(sin_desc)}")
if len(sin_desc):
    print("\\nRevisar estas:")
    display(sin_desc[["tabla", "columna"]])

display(df)
''')

md("""
## 5. Lo que todavia va a mano

Tres cosas que no se aplican por codigo y hay que hacer en la interfaz:

1. **Marcar la tabla de fechas.** En el modelo, `date` → *Mark as date table*,
   columna `date_key`. Sin esto la inteligencia de tiempo no funciona.
2. **Prep for AI.** El AI data schema, las verified answers y las AI instructions
   viven en Power BI. Ver `semantic-model/MODELO-SEMANTICO.md`.
3. **Best Practice Analyzer.** Desde el menu del modelo semantico, detecta tipos
   incorrectos, columnas de alta cardinalidad y patrones DAX ineficientes.

> Sobre sinonimos: Microsoft esta retirando las experiencias de Q&A, asi que el
> vocabulario alterno conviene llevarlo en la **descripcion**, que es lo que el
> agente lee de todos modos. Por eso cada descripcion de arriba trae los terminos
> en espanol y en ingles.
""")

nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Synapse PySpark", "language": "Python",
                                  "name": "synapse_pyspark"},
                   "language_info": {"name": "python"},
                   "microsoft": {"language": "python"}},
      "nbformat": 4, "nbformat_minor": 5}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print(f"Notebook escrito: {OUT} ({len(cells)} celdas)")
