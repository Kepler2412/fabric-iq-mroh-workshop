# Workshop de Fabric IQ — Rendimiento y costo de agentes

Material para la sesión práctica. Todos trabajamos sobre el mismo set de datos
sintético, cada quien en su propio workspace.

**Duración:** 90 minutos · **Formato:** guiado, se sigue paso a paso

---

## Qué vamos a construir

Un agente de datos sobre un dominio MRO, de punta a punta:

```
CSV ──────► Lakehouse ────┬──► Modelo semántico ──┐
                          │                       ├──► Data agent ──► M365 Copilot
Eventos ──► Eventhouse ───┴──► Ontología ─────────┘
                 │
                 └──► Activator (alertas)
```

Y sobre esa base medimos qué consume, qué tarda y qué palancas existen.

## El dataset

**AeroNova MRO Group**, un grupo ficticio con 4 sitios. Ningún dato proviene de
un cliente real: todo se genera con `scripts/generate_data.py`.

| Tabla | Filas | Contenido |
|---|---|---|
| `opco` | 4 | Sitios en SV, US, MX y CO |
| `date` | 1.096 | Dimensión de fecha, 2024 a 2026 |
| `aircraft` | 120 | A320, A321, A320neo, B737, B757, E190, A330 |
| `visit` | 502 | Visitas con TAT planeado y real |
| `work_order` | 29.260 | 22 % no rutinarias |
| `engineering_authorization` | 1.800 | 157 son corrosión en ala (ATA 57) |
| `part_consumption` | 52.201 | Consumo de materiales |
| `work_order_events` | 36.982 | Eventos del hangar, para tiempo real |

El vocabulario es **bilingüe**: hay columnas `_es` y `_en`. Es a propósito, para
probar que el agente responda en el idioma de quien pregunta.

---

## Antes de la sesión

Revisa [`PRERREQUISITOS.md`](PRERREQUISITOS.md). Resumen:

- Workspace de Fabric con capacidad asignada (F2 alcanza; F8 o más va más cómodo)
- Copilot y AI habilitados en el tenant, y procesamiento entre regiones si aplica
- Permiso de colaborador en el workspace para todos los participantes
- Fabric IQ visible en el selector de workloads

---

## Paso a paso

### 1. Cargar los datos (12 min)

1. Crea un Lakehouse llamado `lh_mroh_workshop`.
2. Importa `notebooks/01_cargar_datos.ipynb` al workspace.
3. Adjunta el Lakehouse al notebook y ejecútalo completo.

Deja 7 tablas Delta listas y compactadas. Si tu tenant bloquea la salida a
GitHub, pon `USAR_URL = False` y sube los CSV a `Files/raw/` a mano.

### 2. Construir el modelo semántico (16 min)

Sigue [`semantic-model/MODELO-SEMANTICO.md`](semantic-model/MODELO-SEMANTICO.md):
modelo Direct Lake, relaciones, medidas DAX y configuración de Prep for AI.

Después, `notebooks/02_enriquecer_modelo.ipynb` aplica por código las
descripciones de las 76 columnas, los formatos y el orden de los meses.

Va primero por dos razones: es el bloque que más mueve la aguja en rendimiento,
y sus medidas son las que luego viajan a la ontología como métricas.

### 3. Construir la ontología (16 min)

El diseño está en [`ontology/ONTOLOGIA.md`](ontology/ONTOLOGIA.md): 5 entidades,
5 relaciones y los enlaces de datos al Lakehouse.

Se construye con el **agente de ontología**, siguiendo
[`ontology/CREAR-CON-AGENTE.md`](ontology/CREAR-CON-AGENTE.md). Son las 5
entidades de una vez, en una conversación, en vez de 3 a mano en el canvas.

Después, [`ontology/ENRIQUECER-ONTOLOGIA.md`](ontology/ENRIQUECER-ONTOLOGIA.md):
sinónimos bilingües, reglas de negocio y las métricas del modelo semántico.

Aquí se ven **las dos rutas**: construirla desde cero sobre el Lakehouse, que es
lo que haremos, o generarla desde el modelo semántico que acabamos de armar.

### 4. Crear el data agent (12 min)

Sigue [`agent/instructions.md`](agent/instructions.md): descripción,
instrucciones, consultas de ejemplo y las preguntas de prueba.

Se conectan **las dos fuentes**: la ontología para el significado y el modelo
semántico para los números validados.

### 5. Tiempo real (10 min)

1. Crea un Eventhouse llamado `eh_mroh_workshop`.
2. Ejecuta `kql/01_eventhouse_setup.kql` en el queryset.
3. Crea un Eventstream con endpoint personalizado y apúntalo a la tabla.
4. Quien conduce la sesión arranca el simulador:
   ```bash
   export EVENTSTREAM_URL="https://..."
   python3 scripts/stream_events.py --rate 8 --minutes 45
   ```
5. Enlaza la serie de tiempo a la entidad **WorkOrder** y pregúntale al agente
   por lo que está pasando ahora.

### 6. Rendimiento y costo (13 min)

Ver [`PALANCAS.md`](PALANCAS.md): dónde mirar en la Capacity Metrics app, qué
mueve la aguja y qué no.

### 7. Fabric por MCP (5 min)

Ver [`CLAUDE-FABRIC.md`](CLAUDE-FABRIC.md): los servidores MCP que publica
Microsoft, qué puede crear cada uno y cómo no cambia el gobierno.

### 8. Preguntas (5 min)

---

## Estructura del repositorio

```
data/batch/        CSV de las tablas históricas
data/realtime/     CSV de eventos del hangar
notebooks/         Notebooks de carga y de enriquecimiento del modelo
ontology/          Diseño de la ontología, cómo crearla y cómo enriquecerla
semantic-model/    Modelo Direct Lake, medidas DAX y Prep for AI
agent/             Instrucciones y consultas de ejemplo del agente
kql/               Scripts del Eventhouse
scripts/           Generador de datos y simulador de eventos
mcp/               Configuración de ejemplo para clientes MCP
PALANCAS.md        Rendimiento y costo
PRERREQUISITOS.md  Checklist previo
CLAUDE-FABRIC.md   Conectar Fabric a un cliente MCP
```

## Regenerar los datos

```bash
python3 scripts/generate_data.py
```

La semilla es fija, así que el resultado es reproducible.

---

*Preparado por Nimble Gravity. Los datos son sintéticos y no representan a
ninguna organización real.*
