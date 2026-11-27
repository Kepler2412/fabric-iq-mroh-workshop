# Prerrequisitos

Checklist para completar **antes** del workshop. Si algo de esto falta, se pierde
la sesión resolviéndolo.

Quien administre el tenant debe revisar los puntos 1 y 2; el resto lo puede hacer
cualquier participante.

---

## 1. Tenant

| | Ajuste | Dónde |
|---|---|---|
| ☐ | **Copilot y características de AI** habilitadas | Portal de administración › Configuración del tenant › Copilot |
| ☐ | **Procesamiento de datos fuera de la región geográfica**, si la capacidad está en una región sin Azure OpenAI | Mismo lugar |
| ☐ | **Fabric IQ / ontología** visible en el selector de workloads | Portal de administración |
| ☐ | **Crear elementos de Fabric** permitido para los participantes | Configuración del tenant |

> El procesamiento entre regiones es el que más sorprende: sin él, el agente
> simplemente no responde y el mensaje de error no es evidente.

## 2. Capacidad

| | Punto | Nota |
|---|---|---|
| ☐ | Workspace con **capacidad Fabric asignada** | F2 alcanza para el ejercicio. F8 o más va más cómodo con 8 personas en paralelo |
| ☐ | La capacidad **no está pausada** | |
| ☐ | Región de la capacidad identificada | Hace falta para el punto anterior |
| ☐ | Capacidad **de desarrollo**, no de producción | Vamos a generar consumo de IA |

> Con 8 personas ejecutando el mismo notebook a la vez, una F2 se puede saturar.
> Si es la única opción, conviene que la carga se haga escalonada o que una sola
> persona cargue y comparta el Lakehouse.

## 3. Workspace

| | Punto |
|---|---|
| ☐ | Workspace dedicado al workshop, por ejemplo `ws-mroh-fabric-iq` |
| ☐ | Todos los participantes con rol **Colaborador** |
| ☐ | Capacidad asignada al workspace |

## 4. Cada participante

| | Punto |
|---|---|
| ☐ | Acceso al workspace, verificado entrando |
| ☐ | Acceso al repositorio del workshop |
| ☐ | Teams funcionando, para seguir la pantalla compartida |

## 5. Verificación previa, 10 minutos

Vale la pena que una persona haga esto completo antes de la sesión:

1. Entrar al workspace y crear un Lakehouse de prueba.
2. Importar y ejecutar `notebooks/01_cargar_datos.ipynb`. **Es el paso con más
   riesgo**: si el tenant bloquea la salida a GitHub, hay que usar el modo manual.
3. Crear una ontología vacía, para confirmar que el workload está disponible.
4. Crear un data agent vacío, para confirmar que Copilot está habilitado.

Si los cuatro pasos funcionan, la sesión va a fluir.

---

## Si algo falla

| Síntoma | Causa probable |
|---|---|
| El notebook no descarga los CSV | Salida a GitHub bloqueada. Usar `USAR_URL = False` y subir a `Files/raw/` |
| No aparece la opción de crear ontología | Workload de Fabric IQ no habilitado en el tenant |
| El data agent no responde | Copilot deshabilitado, o falta el procesamiento entre regiones |
| "Capacity limit exceeded" | Capacidad saturada o pausada. Escalar temporalmente o espaciar las ejecuciones |
| El agente no ve un cambio de la ontología | Normal: puede tardar hasta 10 minutos |
