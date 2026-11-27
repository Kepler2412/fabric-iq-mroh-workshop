# Rendimiento y costo de agentes en Fabric

El tema de fondo del workshop. Está organizado por las preguntas que suelen
aparecer, no por producto.

> Las tarifas cambian y la ontología sigue en preview. Verifica los valores
> vigentes antes de llevar cifras a una decisión de presupuesto.

---

## 1. Dónde se va el consumo

Una pregunta a un agente no consume en un solo lugar. Consume en tres, y los tres
se facturan distinto:

| Qué | Cómo se mide | Operación en la Capacity Metrics app |
|---|---|---|
| El razonamiento del agente | Tokens: **100 CU-s** por 1.000 de entrada, **400 CU-s** por 1.000 de salida, **10 CU-s** por 1.000 de entrada en caché | `AI Query` |
| La ontología | Al ritmo de su elemento hijo: grafo o eventhouse | `Ontology Logic and Operations – <operación>` |
| **La consulta que el agente genera** | La cobra el motor que la ejecuta | `SQL Query`, `KQL Query`, Spark |

La tercera línea es la que sorprende. El agente traduce la pregunta a SQL o KQL,
y **esa consulta se factura aparte**, contra el Lakehouse, el Warehouse o el
Eventhouse. Un modelo mal compactado hace lenta y cara cada pregunta, aunque el
agente esté perfectamente afinado.

Orden de diagnóstico: mira primero `SQL Query` y `KQL Query`, no `AI Query`.

### Qué tan caro es, en concreto

Microsoft lo plantea así: una consulta de 2.000 tokens de entrada y 500 de salida
cuesta `(2.000 × 100 + 500 × 400) / 1.000 = 400 CU-segundos`, o sea 6,67 CU-minutos.

Como la actividad de IA se clasifica como **trabajo en segundo plano**, el consumo
se suaviza en una ventana de 24 horas. En una F64 eso da del orden de 13.800
consultas diarias antes de agotar la capacidad.

Dos consecuencias prácticas:

- Un pico de pruebas **no se ve de inmediato**. Aparece repartido en el día siguiente.
- Cuando la capacidad se agota, **se frena todo el workspace**, no sólo el agente.

---

## 2. Por qué tarda 28 segundos, o más de 60

En orden de impacto, por experiencia:

**Los archivos pequeños del Lakehouse.** Es la causa más común y la más barata de
arreglar. `OPTIMIZE` sobre las tablas que consulta el agente. Si hay escrituras
frecuentes, programarlo.

**El contexto que viaja en cada pregunta.** Las instrucciones del agente, las
instrucciones por fuente, las consultas de ejemplo y el historial de la
conversación entran como tokens de entrada **en cada consulta**. Instrucciones de
dos páginas se pagan mil veces al día. Conviene acortarlas y reiniciar las
conversaciones largas.

**Demasiadas fuentes o tablas.** Un agente admite hasta cinco fuentes. Cada una
amplía el espacio donde el modelo tiene que decidir. Menos fuentes y sólo las
tablas relevantes.

**Fuentes sin filtro temporal.** Sobre un Eventhouse grande, una pregunta sin
ventana de tiempo escanea todo. Decirlo en las instrucciones y dejarlo en los
ejemplos.

**La región.** Si la capacidad, los datos y el modelo de Azure OpenAI están en
regiones distintas, se paga latencia de red en cada llamada. Vale la pena
confirmar la región de la capacidad.

**La ontología frente al modelo semántico.** Una ontología sobre un Lakehouse
resuelve "qué significa esto y con qué se relaciona". Un modelo semántico en
memoria resuelve "cuánto da este cálculo" más rápido, porque las medidas ya están
definidas. Comparaciones mes contra mes o trimestre contra trimestre son caras de
reconstruir en una ontología y baratas en un modelo semántico.

Por eso conviene **combinar las dos fuentes** en un mismo agente, en vez de elegir.

---

## 3. Fabric IQ por MCP, o Foundry

| | Agente de datos en Fabric | MCP server de Fabric IQ | Foundry |
|---|---|---|---|
| Estado | GA | **GA** | **Preview** |
| Para quién | Analistas y negocio | Clientes MCP y herramientas propias | Desarrolladores |
| Consola de feedback | No hay | No aplica | Sí |
| Herramientas y orquestación | Limitada | Según el cliente | Completa |
| Autenticación | Identidad del usuario | Usuario o entidad de servicio | Delegación de usuario u OAuth |

La documentación de Microsoft compara cinco opciones: agente de operaciones,
agente de datos, agente de Foundry IQ, agente de Copilot Studio y agentes propios
contra el MCP server de la ontología.

**Para este caso, mi lectura:**

Foundry no es automáticamente más rápido. Lo que aporta es **control**:
orquestación de herramientas, trazas y la consola de feedback que hoy falta en
Fabric. Si el problema son los 28 a 60 segundos, Foundry no lo resuelve por sí
solo, porque la consulta de fondo sigue ejecutándose en el mismo motor.

Antes de migrar conviene medir dónde se va el tiempo. Si está en `SQL Query`, el
problema es el modelo de datos y cambiar de plataforma de agente no cambia nada.

El argumento real a favor de Foundry es otro: poder saber si las respuestas son
buenas. Sin consola de feedback no hay forma de mejorar el agente con evidencia,
y eso importa más a mediano plazo que unos segundos.

---

## 4. Copilot Studio y Fabric se pagan por separado

Esta es la confusión que vale la pena despejar primero, porque son dos bolsillos
distintos:

- **Copilot en Fabric y el agente de datos** consumen **CU de la capacidad de
  Fabric**. No requieren licencia adicional por usuario.
- **Copilot Studio** consume **mensajes de Copilot Studio**, que se facturan por
  Power Platform, con paquetes prepagados o pago por uso.

Un agente de Copilot Studio que consulta Fabric IQ **gasta de los dos**: mensajes
de Copilot Studio por la conversación, y CU de Fabric por la consulta que termina
ejecutándose. Si sólo se mira la Capacity Metrics app, la mitad del costo queda
invisible.

Dónde mirar cada uno:

| | Herramienta |
|---|---|
| CU de Fabric | Fabric Capacity Metrics app |
| Mensajes de Copilot Studio | Centro de administración de Power Platform |

---

## 5. Qué hacer, en orden

**Primero, medir.** Instala la Capacity Metrics app y filtra por `AI Query`,
`SQL Query`, `KQL Query` y `Ontology Logic and Operations`. Toma 20 preguntas
representativas y calcula un costo por pregunta. Extrapolar eso es mucho más
confiable que estimar.

**Segundo, lo barato.** `OPTIMIZE` en las tablas del agente. Acortar las
instrucciones. Podar las consultas de ejemplo a las que realmente aportan. En el
Eventhouse, ajustar la política de caché caliente a la ventana que de verdad se
consulta.

**Tercero, separar cargas.** No sólo por ambiente, también por tipo de trabajo:
la ingeniería de datos en una capacidad y el consumo analítico con IA en otra.
Así un pico de experimentación no frena los pipelines de producción. La estrategia
de capacidad dedicada a Copilot que documenta Microsoft requiere dos F64 o más, lo
que no siempre es viable; separar workspaces por carga sí lo es.

**Cuarto, pausar.** Una capacidad de desarrollo pausada no consume. Es lo más
simple y lo que más se olvida.

**Quinto, recién ahí, cambiar de plataforma.**

---

## Fuentes

- [Consumo del agente de datos en Fabric](https://learn.microsoft.com/fabric/fundamentals/data-agent-consumption)
- [Facturación y uso de capacidad de la ontología](https://learn.microsoft.com/fabric/iq/ontology/resources-capacity-usage)
- [Cómo funciona Copilot en Fabric y su costo](https://learn.microsoft.com/fabric/fundamentals/how-copilot-works)
- [Opciones de integración de agentes con la ontología](https://learn.microsoft.com/fabric/iq/ontology/old-experience/concepts-agent-integration)
- [Integraciones de Fabric IQ y su estado](https://learn.microsoft.com/fabric/iq/connectors/overview)
- [Conectar agentes de Foundry con Fabric IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq)
- [Proceso iterativo para mejorar un agente de datos](https://learn.microsoft.com/fabric/data-science/develop-iterative-process-data-agent)
- [Consultas de ejemplo y su validador](https://learn.microsoft.com/fabric/data-science/data-agent-example-queries)
- [Limitación y carryforward](https://learn.microsoft.com/fabric/enterprise/throttling)
