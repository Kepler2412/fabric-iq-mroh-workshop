# Configurar el Eventhouse como fuente del agente

Al agregar `eh_mroh_workshop` el agente pide tres cosas. Esto es lo que va en
cada una, contra la tabla `WorkOrderEvents`.

---

## Data source instructions

Guía al generador de KQL sobre esta fuente en particular. Pegar tal cual:

```
This source holds live hangar floor events from maintenance work orders,
in the WorkOrderEvents table. One row per event.

ALWAYS APPLY A TIME FILTER. This is high-volume event data. If the user gives
no period, default to the last 24 hours with: | where event_time > ago(24h)

EVENT TYPES
TaskCardScanned, WorkStarted, WorkPaused, WorkResumed, NonRoutineRaised,
PartRequested, PartReceived, InspectionPassed, InspectionFailed, WorkCompleted.

PAUSE REASONS (only present on WorkPaused events)
Awaiting Parts, Awaiting Engineering, Awaiting Inspection, Shift Change,
Awaiting Tooling, Access Restricted. pause_reason_es holds the Spanish term
and pause_duration_min the minutes lost.

CURRENT STATE
A work order's current state is its latest event, not a status column. Use
arg_max(event_time, ...) by work_order_id, or the EstadoActualOrdenes() function.

PREFER THE STORED FUNCTIONS over rewriting their logic:
- EstadoActualOrdenes(): latest known state of every work order.
- HorasPerdidasPorMotivo(ventana): hours lost by pause reason in a window.
- OrdenesDetenidas(umbral_min): work orders paused beyond a minute threshold.

Use this source for "what is happening now" questions. For historical totals,
averages and period comparisons, prefer the semantic model.
```

La penúltima sección importa: la documentación dice que NL2KQL **también usa las
funciones definidas en la base**, así que nombrarlas evita que el agente
reconstruya la lógica cada vez, con el costo y el riesgo de error que eso trae.

---

## Example queries

Seis pares de pregunta y KQL. Mezclan español e inglés a propósito.

**1. Pulso del hangar**
```
¿Qué está pasando en el hangar en la última hora?
```
```kusto
WorkOrderEvents
| where event_time > ago(1h)
| summarize eventos = count() by event_type
| order by eventos desc
```

**2. Horas perdidas por motivo**
```
¿Cuántas horas perdimos por falta de repuestos esta semana?
```
```kusto
HorasPerdidasPorMotivo(7d)
| where motivo has "repuestos" or motivo has "Parts"
```

**3. Órdenes detenidas ahora**
```
¿Qué órdenes de trabajo están detenidas en este momento?
```
```kusto
OrdenesDetenidas(240)
```

**4. Hallazgos no rutinarios por bahía**
```
Which bays raised the most non-routine findings in the last 24 hours?
```
```kusto
WorkOrderEvents
| where event_time > ago(24h) and event_type == "NonRoutineRaised"
| summarize hallazgos = count() by opco_code, bay_id
| order by hallazgos desc
```

**5. Estado actual de una orden**
```
¿Cuál es el estado actual de la orden de trabajo WO0012345?
```
```kusto
EstadoActualOrdenes()
| where work_order_id == "WO0012345"
```

**6. Cierres por sitio**
```
How many work orders were completed per site in the last 7 days?
```
```kusto
WorkOrderEvents
| where event_time > ago(7d) and event_type == "WorkCompleted"
| summarize cerradas = dcount(work_order_id) by opco_code
| order by cerradas desc
```

> El número de orden del ejemplo 5 hay que cambiarlo por uno que exista en tu
> carga. Sácalo con `WorkOrderEvents | take 1 | project work_order_id`.

### Cargarlos de una vez

El panel tiene **Import from JSON**, pero el formato no está documentado. El
atajo: agrega **un** ejemplo a mano, usa **Export all** para ver la estructura
que genera Fabric, y arma el JSON con los otros cinco sobre ese molde.

Con seis ejemplos, agregarlos a mano toma unos tres minutos. No vale la pena
pelear con el formato en vivo.

---

## Schema object descriptions

Aparece en gris porque **solo está disponible en el runtime preview**. Para
habilitarlo, cambia el agente a ese runtime desde su configuración.

Vale la pena para el workshop: el runtime preview trae además NL2SQL avanzado,
generación de DAX avanzada, mejores uniones entre fuentes y hasta 1.000 filas
por consulta en vez de 25.

El costo es que es preview: comportamiento sujeto a cambios. Para producción,
el runtime estándar es el GA.

---

## Verificar

Preguntas para probar en el chat, que obligan a usar esta fuente y no otra:

1. ¿Qué órdenes llevan más de 4 horas detenidas?
2. What's the most common pause reason this week?
3. ¿Cuántos hallazgos no rutinarios se levantaron hoy en ANV-SAL?

Si el agente responde con totales históricos en vez de datos en vivo, está
enrutando al modelo semántico: refuerza en las instrucciones del agente cuándo
usar cada fuente.
