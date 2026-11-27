# Crear la ontología con el agente de ontología

Construir 5 entidades, 5 relaciones y sus enlaces de datos a mano en el canvas no
cabe en 16 minutos. El agente de ontología lo hace en una conversación, y de paso
muestra algo que al cliente le interesa ver funcionando.

El agente trabaja con **propuesta primero**: descubre, redacta, valida y te
muestra todo antes de tocar nada. Solo aplica cuando tú se lo permites.

---

## Antes de empezar

| | Punto | Por qué |
|---|---|---|
| ☐ | Rol **Colaborador** o superior en el workspace | Con Visor solo se puede consultar, no crear |
| ☐ | El Lakehouse `lh_mroh_workshop` ya cargado | El agente muestrea filas para fundamentar su propuesta |
| ☐ | El modelo semántico `sm_mroh_workshop` ya creado | Lo lee por XMLA y aprovecha sus medidas y relaciones |
| ☐ | Workspace sin elementos ajenos | Un workspace enfocado ayuda al agente a identificar el dominio |
| ☐ | Procesamiento fuera de la región geográfica habilitado | Si la capacidad no está en EE. UU. ni en la UE, el agente viene **deshabilitado por defecto** |

Ese último punto es el mismo prerrequisito de tenant del correo. Aquí vuelve a
morder: fuera de EE. UU. y la UE, el agente de ontología no aparece hasta que un
administrador habilita el ajuste.

El agente usa **tu identidad**: solo ve y cambia lo que tú puedes ver y cambiar.

---

## El flujo

Cuatro pasos, y solo el último modifica algo:

| Paso | Qué hace |
|---|---|
| **Discover** | Explora los elementos del workspace y muestrea unas filas por tabla |
| **Draft** | Propone entidades, relaciones, enlaces de datos y contextualizaciones |
| **Validate** | Corre verificaciones estructurales y de fundamento, y muestra avisos o errores |
| **Apply** | Escribe la definición y la publica. **Solo en modo Act** |

**Modo Plan** es el predeterminado y es seguro: descubre, redacta, valida,
consulta y previsualiza, pero no cambia nada. **Modo Act** es el que aplica. El
interruptor está al final del cuadro de chat.

---

## Paso a paso

### 1. Crear el elemento

En el workspace: **+ Nuevo elemento → Ontology (preview)**. Nómbralo
`ont_mroh_workshop`.

La primera vez el canvas muestra una página **Get started** con tres tarjetas.
Elige **Start with Ontology agent**. El panel de chat se abre a la derecha.

> Para agregar conceptos a mano, el menú **+ Add** de la pestaña **Home** tiene
> Entity type, Relationship type, Namespace y **Rule**.

### 2. Adjuntar el diccionario

Este es el paso que marca la diferencia y casi nadie usa. Con el botón de
adjuntos del chat, **sube `ONTOLOGIA.md`** de este repositorio.

Acepta hasta 10 archivos de 5 MB cada uno, y lee texto, PDF e imágenes. Con el
diccionario a la vista, el agente propone *nuestro* diseño en vez de inventar uno
a partir de los nombres de las tablas.

Si subes el archivo, menciónalo por su nombre en el mensaje. El agente no lo usa
solo porque esté adjunto.

### 3. La indicación

Pégala en el chat, **con el modo Plan activo**:

```
Adjunté ONTOLOGIA.md, que es el diseño que quiero construir. Síguelo.

ALCANCE
Modela solo el dominio de mantenimiento aeronáutico del Lakehouse
lh_mroh_workshop. Ignora la tabla part_consumption y la tabla date: la
primera no aporta al caso y la segunda pertenece al modelo semántico.

ENTIDADES
Crea cinco entidades, enlazadas a las tablas del Lakehouse del mismo nombre:
- OpCo, llave opco_code
- Aircraft, llave aircraft_id
- Visit, llave visit_id
- WorkOrder, llave work_order_id
- EngineeringAuthorization, llave ea_number

Incluye todas las propiedades de cada tabla, con sus tipos. Las columnas _es
y _en son el vocabulario bilingüe del negocio: consérvalas ambas.

RELACIONES
- OpCo opera Visit
- Visit se realiza sobre Aircraft
- Visit contiene WorkOrder
- WorkOrder está autorizada por EngineeringAuthorization
- OpCo emite EngineeringAuthorization

Usa nombres de relación en lenguaje de negocio, no rel_01.

CONTEXTO DEL DOMINIO
Es un grupo MRO: mantenimiento, reparación y overhaul de fuselaje. Una Visit
es la unidad de producción: una aeronave entra al hangar, se trabaja y sale.
Una WorkOrder es una tarea dentro de la visita, clasificada por capítulo ATA.
Una EngineeringAuthorization aprueba cómo reparar un hallazgo estructural.

Muéstrame la propuesta antes de aplicar nada.
```

### 4. Revisar antes de aplicar

Cuando termine el borrador, el agente publica una **acción de previsualización**
en su respuesta. Ábrela: el canvas muestra la ontología propuesta completa, de
solo lectura, con entidades, propiedades, enlaces y relaciones.

Qué revisar, en este orden:

1. **Las llaves.** Que cada entidad use la que pediste y no una columna parecida.
2. **Los enlaces de datos.** Que apunten a la tabla correcta del Lakehouse.
3. **Las relaciones.** Que la dirección y la cardinalidad tengan sentido, y
   sobre todo **que tengan enlace de datos**. Es lo más común que quede a medias:
   la relación aparece pero sin las columnas que unen las dos entidades. El paso
   6 lo resuelve.
4. **Las propiedades bilingües.** Que no haya descartado las columnas `_es` o `_en`
   por parecerle redundantes.

Si algo está mal, **dilo en el chat con precisión**: qué entidad, qué propiedad y
por qué. El agente produce un borrador revisado y una previsualización nueva. La
previsualización es de solo lectura, no se edita ahí.

### 5. Aplicar

Cambia el interruptor a **modo Act** y pídele que aplique. Escribe la definición
y la publica. Las entidades y relaciones aparecen en el **Explorer** y el canvas
muestra la ontología.

El agente suele ofrecer **Test the ontology**. Acéptalo, o pídele que genere
preguntas representativas y las responda contra los datos enlazados.

### 6. Completar el enlace de las relaciones

**Esto casi siempre hay que hacerlo a mano, aunque el agente haya creado las
relaciones.** No es una falla: un tipo de relación puede existir sin enlace de
datos, y mientras no lo tenga no genera instancias, no se visualiza en el detalle
de la entidad y el agente no puede recorrerla.

Dicho de otro modo: la relación está declarada, pero no sabe **por qué columnas**
unir las dos entidades.

Para cada una de las 5 relaciones:

1. Selecciónala en el canvas para abrir su configuración.
2. Deja **Use mapping table** apagado. En nuestro modelo las llaves foráneas ya
   viven en la tabla hija, así que la relación une una columna de la entidad
   origen con una de la entidad destino, sin tabla intermedia.
3. En **Origin entity type**, despliega **Property 1** y elige la columna.
4. En **Target entity type**, despliega **Property 1** y elige la columna.
5. **Save**. Aparece un aviso de que la ontología se actualizó.

Las cinco, con sus columnas:

| Relación | Origen | Propiedad origen | Destino | Propiedad destino |
|---|---|---|---|---|
| opera | `OpCo` | `opco_code` | `Visit` | `opco_code` |
| se realiza sobre | `Visit` | `aircraft_id` | `Aircraft` | `aircraft_id` |
| contiene | `Visit` | `visit_id` | `WorkOrder` | `visit_id` |
| autorizada por | `WorkOrder` | `work_order_id` | `EngineeringAuthorization` | `work_order_id` |
| emite | `OpCo` | `opco_code` | `EngineeringAuthorization` | `opco_code` |

> Si alguna de esas propiedades no existe en la entidad, el agente la descartó
> por parecerle redundante. Agrégala primero desde **Bind data → Properties**,
> y después enlaza la relación.

**Al terminar, refresca el modelo de grafo.** Los cambios de datos no se reflejan
solos: hay que refrescar el elemento de ontología para que las instancias de
relación aparezcan.

Si prefieres pedírselo al agente, en **modo Act**:

```
Las relaciones existen pero no tienen enlace de datos. Enlázalas así, sin
usar tabla de mapeo, uniendo directamente las columnas de cada entidad:

- opera: OpCo.opco_code con Visit.opco_code
- se realiza sobre: Visit.aircraft_id con Aircraft.aircraft_id
- contiene: Visit.visit_id con WorkOrder.visit_id
- autorizada por: WorkOrder.work_order_id con EngineeringAuthorization.work_order_id
- emite: OpCo.opco_code con EngineeringAuthorization.opco_code

Si alguna de esas propiedades no existe en la entidad, agrégala primero desde
el binding de datos. Muéstrame qué vas a cambiar antes de aplicarlo.
```

### 7. Verificar que quedaron

Abre el detalle de una entidad: si la relación tiene enlace, aparece en la
sección **Relationships** con sus instancias. Si sigue sin verse, el enlace no
quedó.

Prueba rápida en el chat del agente:

```
¿Cuántas órdenes de trabajo tiene la visita con más horas no rutinarias?
```

Esa pregunta obliga a recorrer `Visit` → `WorkOrder`. Si responde, la relación
está enlazada. Si dice que no puede relacionarlas, falta el enlace.

### 8. Enriquecerla

Ya con la definición publicada, sigue con
[`ENRIQUECER-ONTOLOGIA.md`](ENRIQUECER-ONTOLOGIA.md): sinónimos bilingües,
reglas de negocio y las métricas del modelo semántico. Esa guía trae su propia
indicación para el agente.

---

## Tres advertencias para la sesión en vivo

**La conversación muere si se refresca la página.** Durante preview el estado vive
solo en la sesión del navegador: recargar o cerrar la pestaña termina la
conversación, y al volver a abrir el agente empieza de cero. Tampoco pasan de 24
horas. En un workshop compartiendo pantalla, es el accidente más fácil de cometer.

**No hay deshacer.** Aplicar un cambio escribe en el elemento. No existe undo por
operación: para volver atrás hay que restaurar desde el **historial de versiones**,
y eso reemplaza la definición entera. Por eso conviene revisar la
previsualización con calma antes de pasar a Act.

**Modo Plan hasta estar seguro.** Es el predeterminado por algo. En una demo es
fácil dejarlo en Act "para que sea más rápido" y terminar aplicando un borrador a
medio revisar.

---

## Lo que el agente hace con cada fuente

| Fuente | Qué hace |
|---|---|
| **Lakehouse** | Descubre tablas y columnas, muestrea filas, enlaza entidades y ejecuta SQL |
| **Eventhouse** | Lo mismo para KQL, **incluidos los enlaces de serie de tiempo** |
| **Modelo semántico** | Lee medidas, tablas, columnas y relaciones por XMLA, y ejecuta DAX |

La segunda fila es la que importa para el bloque 5: cuando llegues al Eventhouse,
el mismo agente puede crear el enlace de serie de tiempo a `WorkOrder`.

---

## Después, el agente sigue sirviendo

Con la ontología publicada, **Home → Ontology agent** en la cinta lo vuelve a abrir.
Tres cosas que vale mostrar si sobra tiempo:

- **Explicar la ontología.** Útil cuando se hereda una de otro equipo.
- **Consultarla en lenguaje natural.** Elige el motor según el enlace: KQL para
  eventhouse, SQL para lakehouse, DAX para modelo semántico y GQL para recorrer
  relaciones. Muestra la consulta que ejecutó. Si no hay filas, lo dice: no
  inventa datos.
- **Mejorarla.** Propone un *patch* que muestra lo cambiado y lo estable lado a
  lado, conservando los identificadores para que las integraciones no se rompan.

---

## Fuentes

- [Usar el agente de ontología (preview) en Fabric](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-agent)
- [Crear entidades en ontología (preview)](https://learn.microsoft.com/fabric/iq/ontology/how-to-create-entity-types)
- [Historial de versiones de la ontología](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-version-history)
- [Habilitar Copilot en Fabric](https://learn.microsoft.com/fabric/fundamentals/copilot-enable-fabric)
