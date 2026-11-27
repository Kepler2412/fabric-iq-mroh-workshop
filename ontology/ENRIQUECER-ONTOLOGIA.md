# Enriquecer la ontología

Mismo ejercicio que con el modelo semántico, pero aquí hay más con qué trabajar.
Y un contraste que vale explicar en la sesión.

---

## Lo que la ontología tiene y el modelo semántico no

| Enriquecimiento | Modelo semántico | Ontología |
|---|---|---|
| Descripciones | Sí | Sí |
| **Sinónimos** | Vía Q&A, **que se retira** | **Nativos, no se retiran** |
| **Reglas de negocio** | No existen | **Sí, en lenguaje natural** |
| **Métricas** | Son las medidas | Importadas del modelo semántico, con enlace al origen |
| Anotaciones clave-valor | Limitado | Sí |

Dos consecuencias prácticas:

**El vocabulario bilingüe va en sinónimos, no en la descripción.** Al revés de lo
que hicimos en el modelo semántico. Allá tuvimos que meterlo en la descripción
porque Q&A se retira; aquí los sinónimos son parte de la definición y están para
quedarse.

**Las reglas de negocio son lo que nadie configura.** Son requisitos escritos en
lenguaje natural que se enlazan a entidades, propiedades y relaciones, y los
agentes las usan para fundamentar sus respuestas. No tienen equivalente en el
modelo semántico.

---

## Sinónimos

Un `synonym` por línea en la definición. Aquí es donde vive el vocabulario de
taller, en los dos idiomas.

| Entidad | Sinónimos |
|---|---|
| `OpCo` | sitio, planta, estación, operating company, site, station, facility |
| `Aircraft` | aeronave, avión, equipo, matrícula, aircraft, tail, registration |
| `Visit` | visita, chequeo, evento, input, maintenance visit, check, event |
| `WorkOrder` | orden de trabajo, OT, tarjeta, task card, work order, WO, job card |
| `EngineeringAuthorization` | EA, autorización de ingeniería, disposición técnica, engineering authorization, repair approval |

Y en las propiedades que más se preguntan:

| Propiedad | Sinónimos |
|---|---|
| `Visit.tat_variance_days` | desvío, atraso, retraso, variance, slip, delay |
| `Visit.check_type` | tipo de chequeo, tipo de evento, check type, visit type |
| `WorkOrder.ata_chapter` | capítulo, capítulo ATA, ATA, chapter, sistema |
| `WorkOrder.wo_type` | rutinaria, no rutinaria, routine, non-routine, NRC |
| `WorkOrder.actual_labor_hours` | horas, horas hombre, HH, man-hours, MH, labor |
| `EngineeringAuthorization.finding_type_en` | hallazgo, daño, finding, damage, discrepancy |
| `EngineeringAuthorization.disposition_en` | disposición, acción, reparación, disposition, repair action |

> Cuidado con repetir el mismo sinónimo en dos sitios: introduce ambigüedad y el
> agente tiene que adivinar cuál quiso decir quien pregunta.

---

## Reglas de negocio

Esto es lo que hace que el agente responda como un ingeniero y no como una
consulta SQL. Son los supuestos del dominio que nadie escribe porque "todo el
mundo los sabe".

| Enlazada a | Regla |
|---|---|
| `EngineeringAuthorization` | Una EA con estado `Superseded` fue reemplazada por otra y no debe presentarse como precedente vigente. Si aparece en los resultados, hay que advertirlo. |
| `EngineeringAuthorization` | Una EA con estado `Draft` todavía no está aprobada y no autoriza ninguna reparación. |
| `EngineeringAuthorization` | El capítulo ATA 57 corresponde a la estructura del ala. Las preguntas sobre corrosión en ala se filtran por ese capítulo. |
| `EngineeringAuthorization` | Un nivel de corrosión `Level 3` exige disposición de ingeniería antes de cualquier trabajo. |
| `EngineeringAuthorization` | Un precedente de un tipo de aeronave distinto puede no aplicar. Hay que señalar el tipo al presentarlo. |
| `Visit` | Un `tat_variance_days` positivo significa que la visita cerró después de lo planeado. |
| `Visit` | Una visita sin `actual_end_date` sigue abierta y sus horas no son definitivas. |
| `WorkOrder` | El trabajo `Non-Routine` es el que aparece al abrir la aeronave, fuera del plan. Es el principal motor del desvío de TAT. |
| `WorkOrder` | Las horas se expresan en horas hombre. |
| Modelo | El vocabulario de negocio existe en español e inglés. Responder en el idioma de quien pregunta, conservando los identificadores tal como están almacenados. |

La primera y la segunda son las que más valen: evitan que el agente recomiende
una reparación basada en un documento que ya no está vigente.

---

## Métricas desde el modelo semántico

Las medidas DAX del modelo semántico se pueden traer a la ontología como
**métricas**, y conservan el enlace a su origen: la ontología no copia la
fórmula, la referencia.

Eso cierra el círculo del workshop. Las 16 medidas (`Desvío TAT promedio`,
`Horas no rutinarias %`, `EA de corrosión en ala` y las demás) quedan
disponibles bajo la entidad que les corresponde, con una sola definición
mantenida en un solo lugar.

| Entidad | Métricas que le corresponden |
|---|---|
| `Visit` | Visitas completadas, TAT real promedio, Desvío TAT promedio, Visitas a tiempo % |
| `WorkOrder` | Horas reales, Horas no rutinarias, Horas no rutinarias %, Desvío de horas % |
| `EngineeringAuthorization` | EA emitidas, EA de corrosión, EA de corrosión en ala, Horas de reparación estimadas |

---

> **Problema conocido.** Microsoft documenta que el data agent **no funciona con
> una ontología que use modelos semánticos para el enlace de datos**. Traer
> métricas podría caer en ese caso. Pruébalo antes de mostrarlo: si el agente
> empieza a fallar después de agregar métricas, es esto. La alternativa que no
> tiene el problema es la del workshop: conectar el modelo semántico como
> **fuente aparte del agente**, no como enlace de la ontología.

---

## Problemas conocidos

Vale tenerlos a mano durante la sesión.

| Síntoma | Causa y salida |
|---|---|
| El agente falla tras agregar métricas | El data agent no funciona con ontologías enlazadas a modelos semánticos. Conecta el modelo como fuente aparte |
| Errores en consultas en lenguaje natural | Nombres de relación duplicados. Los nuestros son únicos, pero si el agente los regeneró, revísalo |
| Los resultados no agregan bien | Agrega `Support group by in GQL` a las instrucciones del agente |
| Las primeras consultas fallan | El agente tarda en inicializarse. Espera unos minutos y repite |
| No aparece el tipo de elemento data agent | Falta el ajuste de tenant **Data agent item types (preview)** |

---

## Cómo aplicarlo

Tres caminos, de más práctico a más preciso.

### 1. El agente de ontología (recomendado para la sesión)

La ontología trae un agente Copilot que trabaja con un modelo de **propuesta
primero**: propone los cambios, uno los revisa, y al pasarlo a **modo Act**
escribe la definición y la publica.

Es el camino sensato para el workshop: no hay que pelear con TMDL en vivo y los
cambios se revisan antes de aplicarse.

Indicación lista para pegar:

```
Enriquece esta ontología sin cambiar entidades, relaciones ni data bindings.

SINÓNIMOS
Agrega a cada entidad y a las propiedades más consultadas sinónimos en español
e inglés, incluyendo los términos de taller:
- Visit: visita, chequeo, evento, input, maintenance visit, check
- WorkOrder: orden de trabajo, OT, tarjeta, task card, work order, WO
- EngineeringAuthorization: EA, autorización de ingeniería, disposición técnica
- tat_variance_days: desvío, atraso, variance, slip
- ata_chapter: capítulo, capítulo ATA, chapter
- actual_labor_hours: horas hombre, HH, man-hours, MH
No repitas un mismo sinónimo en dos objetos distintos.

DESCRIPCIONES
Describe cada entidad y cada propiedad en una o dos frases, explicando qué
representa en la operación de un MRO, no cómo está almacenada.

REGLAS DE NEGOCIO
Agrega estas reglas y enlázalas a la entidad que corresponda:
1. Una EA con estado Superseded no debe presentarse como precedente vigente.
2. Una EA con estado Draft no autoriza ninguna reparación.
3. El capítulo ATA 57 corresponde a la estructura del ala.
4. Una corrosión Level 3 exige disposición de ingeniería antes de trabajar.
5. Un tat_variance_days positivo significa que la visita cerró tarde.
6. El trabajo Non-Routine aparece al abrir la aeronave y es el principal
   motor del desvío de TAT.
7. Las horas se expresan en horas hombre.
8. El vocabulario existe en español e inglés: responder en el idioma de quien
   pregunta y conservar los identificadores tal como están almacenados.

Resume qué vas a cambiar antes de aplicarlo.
```

### 2. TMDL por definición de elemento

La ontología nueva usa **TMDL**, igual que el modelo semántico. Se puede leer y
escribir con `Get Item Definition` y `Update Item Definition`, o desde el
servidor MCP de Fabric Core con `get_item_definition` y `update_item_definition`.

Estructura:

```
definition/
├── entities/{nombre}.tmdl      entidades, propiedades, sinónimos
├── tables/{nombre}.tmdl        tablas de respaldo y métricas
├── relationships.tmdl
└── model.tmdl
```

Dos detalles de sintaxis que cuestan tiempo si no se saben:

- **La descripción es un comentario `///`** justo encima de la palabra clave, no
  una línea `description:`.
- **Cada sinónimo es su propia línea**: `synonym <valor>`, repetida.

```tmdl
/// Visita de mantenimiento. Una aeronave entra al hangar, se trabaja y sale.
/// Es la unidad de producción del sitio.
entity Visit
    keyProperty: visit_id
    synonym visita
    synonym chequeo
    synonym maintenance visit
    synonym check
    annotation dominio = Produccion
```

Es el camino preciso y versionable, y el que encaja con CI/CD. También es el que
más riesgo tiene hoy, porque la ontología sigue en preview.

### 3. A mano en el canvas

Viable para unas pocas entidades. Con 5 entidades y sus propiedades, no.

---

## Para la sesión

El mensaje que conviene dejar: **el enriquecimiento no es cosmético**. Las
descripciones y los sinónimos deciden si el agente encuentra el campo correcto, y
las reglas deciden si la respuesta es defendible ante un ingeniero.

Y el contraste entre las dos capas es real. En el modelo semántico el vocabulario
alterno hay que meterlo en la descripción porque Q&A se retira. En la ontología
los sinónimos son parte de la definición. Si el vocabulario de negocio es un
activo que se quiere mantener, la ontología es donde vive.

---

## Fuentes

- [¿Qué es ontología (preview)?](https://learn.microsoft.com/fabric/iq/ontology/overview)
- [Glosario de ontología](https://learn.microsoft.com/fabric/iq/ontology/resources-glossary)
- [Definición de ontología en TMDL](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/ontology-definition)
- [Usar el agente de ontología](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-agent)
- [Crear entidades en ontología](https://learn.microsoft.com/fabric/iq/ontology/how-to-create-entity-types)
- [Generar una ontología desde modelos semánticos](https://learn.microsoft.com/fabric/iq/ontology/how-to-generate-from-semantic-models)
