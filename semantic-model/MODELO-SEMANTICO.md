# El modelo semántico

Microsoft lo dice sin rodeos: *el modelo semántico es el factor más importante
en la exactitud, la velocidad y el costo de un agente sobre datos de Fabric*.
Afinar el prompt no compensa un modelo que deja al agente adivinando.

Este es el bloque que más cambia los 28 a 60 segundos, y el que hoy no está en
juego porque el agente consulta solo la ontología.

---

## Por qué sumarlo, si ya hay una ontología

No compiten. Responden preguntas distintas y cuestan distinto.

| | Modelo semántico | Ontología |
|---|---|---|
| Responde | **Cómo se calcula**: desvío de TAT, horas no rutinarias, variación trimestral | **Qué significa y cómo se relaciona**: qué es una Visit, qué la une a una EA |
| Dónde vive el cálculo | En una medida DAX, definida una vez | Se reconstruye en cada consulta |
| Motor | VertiPaq, en memoria | Grafo sobre Lakehouse |
| Fuerte en | Agregados, series de tiempo, comparaciones entre periodos | Recorrer relaciones, vocabulario de negocio |
| Débil en | Vocabulario fuera del modelo | Aritmética de fechas y métricas derivadas |

Un agente admite hasta cinco fuentes. Poner las dos es la recomendación de
Microsoft, no un atajo: el agente toma el significado de la ontología y los
números validados del modelo.

**El argumento de costo:** una comparación trimestre contra trimestre
reconstruida sobre la ontología recorre el grafo y arma la aritmética de fechas
en cada pregunta. La misma comparación, como medida DAX en Direct Lake, se
resuelve en memoria. Es la misma respuesta a una fracción del tiempo y del CU.

---

## Direct Lake, en una línea

Lee los archivos Delta de OneLake directamente a memoria y los procesa con
VertiPaq, el mismo motor de Import, sin copiar los datos ni programar refrescos.
El refresco es *framing*: sólo metadatos, cuestión de segundos.

**El detalle que importa:** el rendimiento de Direct Lake depende de que las
tablas Delta estén bien afinadas. V-Order, pocos archivos Parquet y row groups
grandes. Es exactamente el mismo `OPTIMIZE` del bloque de rendimiento, ahora con
un segundo beneficiario.

Direct Lake cae a DirectQuery, y pierde la ventaja, cuando se exceden los
límites del SKU, cuando hay seguridad a nivel de fila, o cuando el modelo
consulta una vista del SQL analytics endpoint.

---

## Construirlo

1. Abrir el Lakehouse `lh_mroh_workshop` y pasar a **SQL analytics endpoint**.
2. **New semantic model**, nombre `sm_mroh_workshop`.
3. Incluir: `date`, `opco`, `aircraft`, `visit`, `work_order`,
   `engineering_authorization`. Dejar fuera `part_consumption`: no aporta a las
   preguntas del caso y sólo agrega ruido.
4. **Open data model** y crear las relaciones.

### Relaciones

| Desde | Hacia | Cardinalidad |
|---|---|---|
| `date[date_key]` | `visit[start_date]` | 1 a N, **activa** |
| `opco[opco_code]` | `visit[opco_code]` | 1 a N |
| `aircraft[aircraft_id]` | `visit[aircraft_id]` | 1 a N |
| `visit[visit_id]` | `work_order[visit_id]` | 1 a N |
| `work_order[work_order_id]` | `engineering_authorization[work_order_id]` | 1 a 1 |

Una sola ruta de fecha, que entra por `visit`. Así no hay ambigüedad en la
propagación del filtro.

Después: marcar `date` como tabla de fechas (**Mark as date table**, columna
`date_key`). Sin eso, la inteligencia de tiempo no funciona.

### Higiene del modelo

Ocultar `visit_id`, `work_order_id`, `aircraft_id` y `opco_code` de las tablas
de hechos. Son llaves técnicas: si quedan visibles, el agente puede agrupar por
ellas y devolver un resultado sin sentido.

Un modelo inflado de columnas y medidas que nadie usa **le mete ruido al
generador de DAX y baja la exactitud**. Menos es mejor.

---

## Medidas

Pegar en la vista de modelo. Cada una lleva descripción: el agente las lee para
decidir cuál usar, y sin descripción tiene que inferirlo del nombre.

```dax
-- ============ Producción ============

Visitas completadas =
CALCULATE ( COUNTROWS ( visit ), visit[visit_status] = "Completed" )
-- Descripción: Número de visitas de mantenimiento cerradas en el periodo.

TAT real promedio =
AVERAGE ( visit[actual_tat_days] )
-- Descripción: Turnaround time real promedio, en días, de las visitas completadas.

Desvío TAT promedio =
AVERAGE ( visit[tat_variance_days] )
-- Descripción: Días promedio de desvío entre el TAT planeado y el real. Positivo = atraso.

Visitas a tiempo % =
VAR Completadas = [Visitas completadas]
VAR ATiempo =
    CALCULATE (
        COUNTROWS ( visit ),
        visit[visit_status] = "Completed",
        visit[tat_variance_days] <= 0
    )
RETURN DIVIDE ( ATiempo, Completadas )
-- Descripción: Porcentaje de visitas completadas que cerraron en el plazo planeado o antes.

-- ============ Trabajo ============

Horas reales =
SUM ( work_order[actual_labor_hours] )
-- Descripción: Horas hombre reales cargadas a órdenes de trabajo cerradas.

Horas no rutinarias =
CALCULATE ( [Horas reales], work_order[wo_type] = "Non-Routine" )
-- Descripción: Horas hombre reales de hallazgos no rutinarios.

Horas no rutinarias % =
DIVIDE ( [Horas no rutinarias], [Horas reales] )
-- Descripción: Proporción del esfuerzo total que se va en hallazgos no rutinarios.
-- Es el indicador de cuánto trabajo aparece fuera del plan.

Desvío de horas % =
DIVIDE (
    [Horas reales] - SUM ( work_order[planned_labor_hours] ),
    SUM ( work_order[planned_labor_hours] )
)
-- Descripción: Diferencia porcentual entre horas reales y planeadas.

-- ============ Ingeniería ============

EA emitidas =
COUNTROWS ( engineering_authorization )
-- Descripción: Engineering Authorizations emitidas en el periodo.

EA de corrosión =
CALCULATE ( [EA emitidas], engineering_authorization[finding_type_en] = "Corrosion" )
-- Descripción: EA cuyo hallazgo es corrosión, en cualquier capítulo ATA.

EA de corrosión en ala =
CALCULATE ( [EA de corrosión], engineering_authorization[ata_chapter] = "57" )
-- Descripción: EA de corrosión en ala, capítulo ATA 57. Es el caso prioritario de ingeniería.

Horas de reparación estimadas =
SUM ( engineering_authorization[estimated_repair_hours] )
-- Descripción: Esfuerzo estimado de reparación acumulado según las EA emitidas.

-- ============ Tiempo ============
-- Esta es la parte cara de reconstruir sobre una ontología.

Desvío TAT trimestre anterior =
CALCULATE ( [Desvío TAT promedio], PREVIOUSQUARTER ( 'date'[date_key] ) )
-- Descripción: Desvío de TAT promedio del trimestre inmediatamente anterior.

Desvío TAT variación =
[Desvío TAT promedio] - [Desvío TAT trimestre anterior]
-- Descripción: Cambio en el desvío de TAT frente al trimestre anterior. Negativo = mejora.

Horas no rutinarias año anterior =
CALCULATE ( [Horas no rutinarias], SAMEPERIODLASTYEAR ( 'date'[date_key] ) )
-- Descripción: Horas no rutinarias del mismo periodo del año anterior.

Horas no rutinarias variación % =
DIVIDE (
    [Horas no rutinarias] - [Horas no rutinarias año anterior],
    [Horas no rutinarias año anterior]
)
-- Descripción: Variación porcentual de horas no rutinarias contra el año anterior.
```

---

## Enriquecer el modelo

Las medidas con descripción son el piso, no el techo. Microsoft lo plantea así:
*un modelo inflado de columnas y medidas que nadie usa le mete ruido al
generador de DAX y baja la exactitud*. El metadato es lo que lo corrige.

Son 76 columnas. Escribirlas a mano no es viable, así que va por código:
[`notebooks/02_enriquecer_modelo.ipynb`](../notebooks/02_enriquecer_modelo.ipynb),
con `semantic-link-labs` sobre el Tabular Object Model.

| Qué aplica | Por qué importa |
|---|---|
| Descripción en las 6 tablas y las 76 columnas | El agente las lee para decidir qué campo usar |
| Vocabulario bilingüe dentro de la descripción | Encuentra el término en español o en inglés |
| Ocultar 6 llaves técnicas | Evita que agrupe por un id sin significado |
| Formato en 14 columnas y 16 medidas | La respuesta sale en la unidad que el negocio espera |
| `month_name` ordenado por `month_number` | Enero, Febrero, Marzo y no Abril, Agosto, Diciembre |
| Sin agregación en años y números de mes | Que no sume 2024 + 2025 = 4049 |
| Carpetas en las 16 medidas | Producción, Trabajo, Ingeniería y Tiempo |

### El vocabulario bilingüe va en la descripción

Esta es la decisión de diseño que vale explicar en la sesión. Lo natural sería
usar **sinónimos** de Q&A, pero Microsoft está retirando esas experiencias. Y el
data agent lee las descripciones de todos modos.

Así que cada descripción lleva los dos idiomas y los términos de taller:

```
work_order  →  "Orden de trabajo (work order, WO, tarjeta, task card).
                Tarea dentro de una visita..."

visit       →  "Visita de mantenimiento (maintenance visit, check,
                evento de hangar, input)..."
```

Con eso, "¿cuántas tarjetas abiertas hay?" y "how many open work orders?"
resuelven al mismo campo, sin inflar las instrucciones del agente.

### Lo que no se aplica por código

1. **Marcar la tabla de fechas**: `date` → *Mark as date table*, columna `date_key`.
2. **Prep for AI**: vive en Power BI, es la siguiente sección.
3. **Best Practice Analyzer**: desde el menú del modelo semántico.

---

## Prep for AI

Es la pieza que casi nadie configura, y es donde se gana la exactitud. Vive en
Power BI, no en el agente. **Un modelo semántico se configura por aquí, no con
las instrucciones del agente.**

Diferencias frente a un Lakehouse como fuente, que conviene tener presentes:

| | Lakehouse | Modelo semántico |
|---|---|---|
| Selección de tablas | Sí | Sí, y de columnas si hay Prep for AI |
| Instrucciones por fuente | Sí | **No**, van en AI Instructions |
| Consultas de ejemplo | Sí | **No**, van en Verified Answers |

### 1. AI data schema

Elegir sólo las tablas y columnas que responden las preguntas del agente. Lo que
se deja fuera no estorba al generador de DAX.

Ojo con el cruce de selecciones:

| Caso | Qué pasa |
|---|---|
| Tabla en el agente y en Prep for AI | Sólo se usan las columnas de Prep for AI |
| Tabla sólo en el agente | Se usan todas sus columnas |
| Tabla sólo en Prep for AI | El agente la ignora |

### 2. Verified answers

Respuestas aprobadas que se disparan con preguntas concretas. Reemplazan a las
consultas de ejemplo, que no aplican para modelos semánticos. Se guardan a nivel
del modelo, así que sirven para cualquier agente que lo use.

Recomendación de Microsoft: **5 a 7 preguntas disparadoras** por respuesta, con
variantes formales y coloquiales, y hasta 3 filtros.

Tres que valen la pena para este caso:

| Respuesta verificada | Preguntas disparadoras |
|---|---|
| Desvío de TAT por sitio | "¿Cuál es el desvío de TAT por sitio?", "¿Qué OpCo va más atrasado?", "Muéstrame el turnaround por planta", "How is TAT variance by site?", "¿Dónde se nos está yendo el tiempo?" |
| Horas no rutinarias por capítulo ATA | "¿Qué capítulos ATA consumen más horas no rutinarias?", "¿Dónde aparece el trabajo fuera de plan?", "Non-routine hours by ATA chapter", "¿Qué nos está generando más hallazgos?" |
| EA de corrosión por tipo de aeronave | "¿Cuántas EA de corrosión tenemos por tipo de aeronave?", "Corrosion EAs by fleet", "¿Qué flota tiene más corrosión?", "Muéstrame los hallazgos de corrosión por modelo" |

### 3. AI instructions

Terminología del negocio y, sobre todo, **consultas DAX de ejemplo**. Validarlas
antes en DAX Query View: escribir la consulta, ver que devuelva el número
correcto, y recién entonces incluirla.

Borrador para este modelo:

```
BUSINESS TERMS
- TAT means turnaround time: days from visit start to visit close.
- A positive tat_variance_days means the visit closed late.
- Non-routine work is unplanned work found during a check.
- EA means Engineering Authorization: the approved repair disposition.
- OpCo is a maintenance site of the group.

ROUTING
- Use visit and date for questions about turnaround, schedule and site performance.
- Use work_order for questions about labor hours and ATA chapters.
- Use engineering_authorization for questions about findings, corrosion and dispositions.

CONVENTIONS
- Labor is expressed in man-hours (MH).
- Unless the user gives a period, use the last 12 months.
- Business vocabulary exists in Spanish and English. Match either.
```

La última línea de ROUTING es la que más rinde: parte el modelo en dominios
lógicos y reduce la ambigüedad.

---

## Sumarlo al agente

En el data agent, **Add data source → Power BI semantic model**. Seleccionar las
mismas tablas que se definieron en el AI data schema: si no coinciden, el
comportamiento es el de la tabla de arriba y suele sorprender.

En las instrucciones del agente va sólo lo que aplica a **todas** las fuentes:
formato de respuesta, enrutamiento entre fuentes, idioma. Lo específico del
modelo semántico no se pasa al generador de DAX desde ahí, así que ponerlo
es gastar tokens sin efecto.

Instrucción de enrutamiento para el agente del workshop:

```
ROUTING BETWEEN SOURCES
- Ontology: questions about what something is, how entities relate, and finding
  comparable precedents in Engineering Authorizations.
- Semantic model: questions about totals, averages, percentages, trends and
  comparisons between periods.
- When a question needs both, get the figure from the semantic model and the
  context from the ontology.
```

---

## Verificar

Al probar, **revisar el DAX que generó el agente** en cada respuesta. Si el
resultado está mal, el DAX dice qué hay que ajustar: el modelo, el AI data
schema, las verified answers o las AI instructions.

Preguntas de prueba, que obligan a usar el modelo y no la ontología:

1. ¿Cuál es el desvío de TAT promedio por sitio este año?
2. What percentage of labor hours is non-routine at ANV-SAL?
3. ¿Cómo viene el desvío de TAT contra el trimestre anterior?
4. ¿Cuántas EA de corrosión en ala emitimos en 2026 frente a 2025?

La tercera y la cuarta son las que demuestran el punto: inteligencia de tiempo,
resuelta en memoria.

### Lista de verificación

| | Punto |
|---|---|
| ☐ | Existe una tabla de fechas marcada y relacionada con los hechos |
| ☐ | Cada métrica que usa el negocio existe como medida |
| ☐ | Cada medida tiene descripción |
| ☐ | Las llaves técnicas están ocultas |
| ☐ | Las cifras cuadran con un reporte de Power BI sobre el mismo modelo |
| ☐ | Prep for AI configurado antes de conectar el modelo al agente |

Y una herramienta que vale el minuto: **Best Practice Analyzer** y **Semantic
Model Memory Analyzer**, desde un notebook de Fabric. Detectan tipos
incorrectos, columnas de alta cardinalidad, columnas que sobran y patrones DAX
ineficientes.

---

## Fuentes

- [Buenas prácticas de modelo semántico para el data agent](https://learn.microsoft.com/fabric/data-science/semantic-model-best-practices)
- [Agregar un modelo semántico como fuente del data agent](https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model)
- [Preparar un modelo semántico para agentes de IA](https://learn.microsoft.com/power-platform/architecture/key-concepts/copilot-studio-fabric/semantic-model-ai-agents)
- [Prep for AI en Power BI](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai)
- [Direct Lake](https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview)
- [Rendimiento de Direct Lake y salud de las tablas Delta](https://learn.microsoft.com/fabric/fundamentals/direct-lake-understand-storage)
- [Generar una ontología desde modelos semánticos](https://learn.microsoft.com/fabric/iq/ontology/how-to-generate-from-semantic-models)
