# Ontología del dominio MRO

Guía para construir la ontología durante el workshop. La ontología se arma en la
interfaz de Fabric, así que esto es el plano, no un archivo que se importe.

> La ontología sigue en **preview**. Después de cambiarla, el agente puede tardar
> hasta 10 minutos en reflejar el cambio.

---

## Las dos rutas para crear una ontología

Conviene mostrar ambas, porque los asistentes ya tomaron una de ellas.

| Ruta | Cuándo conviene | Qué cuesta |
|---|---|---|
| **Generar desde un modelo semántico** | Ya hay un modelo validado del que cuelga un dashboard. Las medidas viajan como métricas. | Hereda los defectos del modelo. Hay que revisar llaves, relaciones y series de tiempo. |
| **Construir desde cero sobre el Lakehouse** | Se quiere un vocabulario propio, sin arrastrar el modelo de reporte. | Más trabajo inicial. No hereda las métricas calculadas. |

En el workshop se construye **desde cero sobre el Lakehouse**, que es la ruta que
usan hoy, y al final se muestra cómo sumar un modelo semántico como segunda
fuente del agente.

---

## Entidades

### OpCo
Sitio de operación del grupo.

| Propiedad | Tipo | Origen |
|---|---|---|
| `opco_code` **(llave)** | string | `opco.opco_code` |
| `opco_name` | string | `opco.opco_name` |
| `city` | string | `opco.city` |
| `country_code` | string | `opco.country_code` |
| `bay_count` | integer | `opco.bay_count` |
| `certifications` | string | `opco.certifications` |

### Aircraft
Aeronave atendida.

| Propiedad | Tipo | Origen |
|---|---|---|
| `aircraft_id` **(llave)** | string | `aircraft.aircraft_id` |
| `registration` | string | `aircraft.registration` |
| `aircraft_type` | string | `aircraft.aircraft_type` |
| `manufacturer` | string | `aircraft.manufacturer` |
| `category` | string | `aircraft.category` |
| `operator_name` | string | `aircraft.operator_name` |
| `total_flight_hours` | integer | `aircraft.total_flight_hours` |
| `total_cycles` | integer | `aircraft.total_cycles` |

### Visit
Visita de mantenimiento: la unidad de producción del hangar.

| Propiedad | Tipo | Origen |
|---|---|---|
| `visit_id` **(llave)** | string | `visit.visit_id` |
| `check_type` | string | `visit.check_type` |
| `bay_id` | string | `visit.bay_id` |
| `start_date` | datetime | `visit.start_date` |
| `planned_end_date` | datetime | `visit.planned_end_date` |
| `actual_end_date` | datetime | `visit.actual_end_date` |
| `planned_tat_days` | integer | `visit.planned_tat_days` |
| `actual_tat_days` | integer | `visit.actual_tat_days` |
| `tat_variance_days` | integer | `visit.tat_variance_days` |
| `visit_status` | string | `visit.visit_status` |

### WorkOrder
Orden de trabajo dentro de una visita.

| Propiedad | Tipo | Origen |
|---|---|---|
| `work_order_id` **(llave)** | string | `work_order.work_order_id` |
| `ata_chapter` | string | `work_order.ata_chapter` |
| `ata_chapter_name_es` | string | `work_order.ata_chapter_name_es` |
| `ata_chapter_name_en` | string | `work_order.ata_chapter_name_en` |
| `wo_type` | string | `work_order.wo_type` |
| `description_es` | string | `work_order.description_es` |
| `description_en` | string | `work_order.description_en` |
| `planned_labor_hours` | double | `work_order.planned_labor_hours` |
| `actual_labor_hours` | double | `work_order.actual_labor_hours` |
| `wo_status` | string | `work_order.wo_status` |
| `skill_area` | string | `work_order.skill_area` |

### EngineeringAuthorization
El documento que dice cómo proceder con una reparación. Es el corazón del caso prioritario.

| Propiedad | Tipo | Origen |
|---|---|---|
| `ea_number` **(llave)** | string | `engineering_authorization.ea_number` |
| `ata_chapter` | string | `.ata_chapter` |
| `finding_type_en` | string | `.finding_type_en` |
| `finding_type_es` | string | `.finding_type_es` |
| `corrosion_level` | string | `.corrosion_level` |
| `location_description` | string | `.location_description` |
| `disposition_en` | string | `.disposition_en` |
| `disposition_es` | string | `.disposition_es` |
| `estimated_repair_hours` | double | `.estimated_repair_hours` |
| `reinspection_interval_days` | integer | `.reinspection_interval_days` |
| `ea_status` | string | `.ea_status` |
| `issue_date` | datetime | `.issue_date` |
| `summary_es` | string | `.summary_es` |
| `summary_en` | string | `.summary_en` |
| `document_url` | string | `.document_url` |

---

## Relaciones

| Desde | Relación | Hacia | Cardinalidad |
|---|---|---|---|
| OpCo | `operates` / *opera* | Visit | 1 a N |
| Visit | `performed_on` / *se realiza sobre* | Aircraft | N a 1 |
| Visit | `contains` / *contiene* | WorkOrder | 1 a N |
| WorkOrder | `authorized_by` / *autorizada por* | EngineeringAuthorization | 1 a 0..1 |
| OpCo | `issued` / *emite* | EngineeringAuthorization | 1 a N |

El nombre de la relación es parte del vocabulario: el agente lo usa para razonar.
Nombres como `rel_01` obligan al modelo a adivinar.

**Cada relación necesita además su enlace de datos**, es decir por qué columnas
se unen las dos entidades:

| Relación | Propiedad origen | Propiedad destino |
|---|---|---|
| opera | `OpCo.opco_code` | `Visit.opco_code` |
| se realiza sobre | `Visit.aircraft_id` | `Aircraft.aircraft_id` |
| contiene | `Visit.visit_id` | `WorkOrder.visit_id` |
| autorizada por | `WorkOrder.work_order_id` | `EngineeringAuthorization.work_order_id` |
| emite | `OpCo.opco_code` | `EngineeringAuthorization.opco_code` |

Sin ese enlace la relación existe en el papel pero no genera instancias, no se
visualiza y el agente no puede recorrerla. Es el paso que más se queda a medias,
incluso creando la ontología con el agente.

---

## Serie de tiempo

La entidad **WorkOrder** se enlaza además con la tabla `WorkOrderEvents` del
Eventhouse, usando `work_order_id` como llave y `event_time` como marca de tiempo.

Esto es lo que vuelve híbrida a la ontología: una misma entidad responde preguntas
históricas desde el Lakehouse y preguntas de "qué está pasando ahora" desde el
Eventhouse, sin mover datos ni duplicar definiciones.

---

## Construirla

Dos caminos. A mano en el canvas, con el menú **+ Add** de la pestaña Home, o con
el **agente de ontología**, que la arma en una conversación a partir de este
mismo documento.

Para la sesión usamos el agente: ver
[`CREAR-CON-AGENTE.md`](CREAR-CON-AGENTE.md). Trae la indicación lista, el
truco de adjuntar este archivo como diccionario, y las tres advertencias que
importan en una demo en vivo.

---

## Enriquecerla

Las entidades y relaciones son el esqueleto. Lo que decide si el agente acierta
es el metadato: descripciones, **sinónimos** y **reglas de negocio**.

La ontología da más juego que el modelo semántico en esto. Los sinónimos son
nativos y no se retiran, al contrario de los de Q&A, y las reglas de negocio no
tienen equivalente del otro lado.

Ver [`ENRIQUECER-ONTOLOGIA.md`](ENRIQUECER-ONTOLOGIA.md): la tabla de sinónimos
bilingües, las 10 reglas del dominio MRO y la indicación lista para pegar en el
agente de ontología.

---

## Decisiones de diseño que vale la pena discutir

**Qué no modelar.** `part_consumption` tiene 52.000 filas y aporta poco al caso de
las EA. Dejarla fuera de la ontología y sumarla como fuente aparte del agente si
hace falta. Cada entidad de más aumenta el contexto que el agente carga en cada
consulta, y por tanto el tiempo y el consumo.

**Bilingüe desde el modelo, no desde el prompt.** Las columnas `_es` y `_en`
conviven en la misma entidad. Así el agente encuentra el término en cualquiera de
los dos idiomas sin que haya que explicárselo en las instrucciones, que es lo que
termina inflando los tokens de entrada.

**Dónde viven las métricas.** `tat_variance_days` está precalculada en la tabla,
no se deriva en la ontología. Los cálculos complejos de fechas, comparaciones mes
contra mes o trimestre contra trimestre son más baratos en un modelo semántico:
se resuelven en memoria con VertiPaq en vez de recorrer el grafo en cada pregunta.

Ese es el argumento para combinar las dos fuentes en el agente, y está
desarrollado en [`../semantic-model/MODELO-SEMANTICO.md`](../semantic-model/MODELO-SEMANTICO.md).
La tabla `date` queda fuera de la ontología a propósito: pertenece al modelo
semántico.
