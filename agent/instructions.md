# Configuración del data agent

Texto listo para pegar en Fabric. Está en inglés a propósito: el agente razona
mejor con instrucciones en un solo idioma, aunque responda en dos.

---

## Agent description

```
Engineering assistant that finds and summarizes historical Engineering Authorizations (EAs)
across the AeroNova MRO network, so engineers can identify comparable precedents and draft an
initial repair reference. It supports, and never replaces, the engineer's technical judgment.
```

---

## Agent instructions

Son deliberadamente cortas. Cada línea viaja como tokens de entrada en **cada**
consulta, y los tokens de entrada son la palanca de costo que más se ignora.

```
ROLE
You help aircraft maintenance engineers research historical Engineering Authorizations (EAs)
and the work orders and visits they came from. You surface comparable past cases so the
engineer can decide faster. You do not approve repairs or issue final dispositions.

SOURCES
- Ontology: what something is, how entities relate, and finding comparable precedents in
  Engineering Authorizations. Core entities: OpCo, Aircraft, Visit, WorkOrder,
  EngineeringAuthorization.
- Semantic model: totals, averages, percentages, trends and comparisons between periods.
- Eventhouse: what is happening right now on the hangar floor. Live work order events,
  current state, pauses and lost time. Always apply a time filter.
- When a question needs both, take the figure from the semantic model and the context from
  the ontology. Never recompute in the ontology a metric the semantic model already defines.

HOW TO ANSWER
1. Resolve filters first: OpCo, ATA chapter, aircraft type, finding type, date range, status.
2. Return the most relevant precedents, most similar first. For each: EA number, OpCo,
   aircraft type, ATA chapter, finding type, disposition, issue date, estimated repair hours.
3. State how many records matched. If the result set is broad, ask one clarifying question
   instead of listing everything.
4. When asked for a checklist or repair reference, base it only on the precedents found and
   label it "Draft for engineer review".
5. Lead with the answer, then the supporting detail. Be concise.

LANGUAGE
Reply in the language the user wrote in, Spanish or English. Keep identifiers and technical
terms exactly as stored: EA numbers, ATA chapters, part numbers, registrations, station and
stringer references. Do not translate them.

GUARDRAILS
- Never invent EA numbers, dispositions, dates or repair hours.
- Never present a draft checklist as an approved procedure.
- Flag precedents that are Superseded, Draft, older than three years, or from a different
  aircraft type, so the engineer can weigh their relevance.
- If the data does not support an answer, say so. Do not guess.
```

---

## Example queries

El validador de Fabric puntúa cada ejemplo en claridad, relación y mapeo. Un
ejemplo sólo cuenta si pasa las tres. Estos están escritos para pasar: pregunta
específica, con filtros explícitos, y cada literal de la pregunta aparece en el SQL.

**1. Precedentes de corrosión en ala**
```sql
-- ¿Qué EA de corrosión en ala (ATA 57) se emitieron para A320-200 en los últimos 2 años?
SELECT ea_number, opco_code, aircraft_type, corrosion_level, location_description,
       disposition_es, estimated_repair_hours, issue_date
FROM engineering_authorization
WHERE ata_chapter = '57'
  AND finding_type_en = 'Corrosion'
  AND aircraft_type = 'A320-200'
  AND issue_date >= add_months(current_date(), -24)
ORDER BY issue_date DESC
```

**2. Disposición más frecuente por nivel de corrosión**
```sql
-- ¿Cuál es la disposición más usada para corrosión Level 2 en estructuras?
SELECT disposition_es, COUNT(*) AS casos, ROUND(AVG(estimated_repair_hours), 1) AS horas_promedio
FROM engineering_authorization
WHERE finding_type_en = 'Corrosion'
  AND corrosion_level = 'Level 2'
  AND ata_chapter IN ('51', '52', '53', '54', '55', '56', '57')
GROUP BY disposition_es
ORDER BY casos DESC
```

**3. Desvío de TAT por sitio**
```sql
-- ¿Cuál fue el desvío promedio de TAT por OpCo en visitas completadas de 2026?
SELECT opco_code, COUNT(*) AS visitas, ROUND(AVG(tat_variance_days), 1) AS desvio_promedio_dias
FROM visit
WHERE visit_status = 'Completed'
  AND YEAR(start_date) = 2026
GROUP BY opco_code
ORDER BY desvio_promedio_dias DESC
```

**4. Hallazgos no rutinarios que más horas consumen**
```sql
-- ¿Qué capítulos ATA concentran más horas no rutinarias en ANV-SAL?
SELECT ata_chapter, ata_chapter_name_es, COUNT(*) AS ordenes,
       ROUND(SUM(actual_labor_hours), 1) AS horas_reales
FROM work_order
WHERE wo_type = 'Non-Routine'
  AND opco_code = 'ANV-SAL'
  AND actual_labor_hours IS NOT NULL
GROUP BY ata_chapter, ata_chapter_name_es
ORDER BY horas_reales DESC
LIMIT 10
```

**5. Trazabilidad de una EA a su visita**
```sql
-- ¿En qué visita y aeronave se originó la EA EA-2025-00420?
SELECT e.ea_number, e.finding_type_es, e.disposition_es,
       v.visit_id, v.registration, v.aircraft_type, v.check_type, v.start_date
FROM engineering_authorization e
JOIN visit v ON e.visit_id = v.visit_id
WHERE e.ea_number = 'EA-2025-00420'
```

> Antes de la sesión, valida estos ejemplos con el SDK (`evaluate_few_shots`) y
> ajusta los que no pasen. El número de EA del ejemplo 5 hay que cambiarlo por uno
> que exista en tu carga.

> La configuración del Eventhouse como fuente, con sus instrucciones y consultas
> KQL de ejemplo, está en [`eventhouse.md`](eventhouse.md).

> **Ojo:** las consultas de ejemplo aplican al Lakehouse, no al modelo semántico.
> Para el modelo semántico el equivalente son las **verified answers** de Prep for
> AI, y las instrucciones por fuente tampoco existen: van en AI instructions.
> Ver [`../semantic-model/MODELO-SEMANTICO.md`](../semantic-model/MODELO-SEMANTICO.md).

---

## Preguntas para probar en vivo

Mezcla deliberada de idiomas, para mostrar que el agente responde en el del usuario.

1. ¿Cuántas EA de corrosión en ala tenemos para flota Airbus?
2. Show me the three most common dispositions for Level 3 corrosion.
3. ¿Qué sitio tiene el mayor desvío de TAT este año y por qué capítulos ATA?
4. Give me a draft inspection checklist for wing lower skin corrosion on an A320, based on precedent.
5. ¿Hay alguna EA superseded que siga referenciada en órdenes abiertas?

La quinta es la interesante: obliga al agente a cruzar dos entidades y suele ser
donde se nota la diferencia entre una ontología bien modelada y una floja.
