# Conectar Fabric a Claude por MCP

Microsoft publicó una familia de servidores MCP para Fabric. Son endpoints HTTP
con autenticación de Entra ID, así que **cualquier cliente MCP compatible** se
conecta: Claude, VS Code, GitHub Copilot CLI o un agente propio.

No hay integración exclusiva ni SDK por cliente. El estándar es el contrato.

> La documentación de Microsoft lista explícitamente a **Claude Sonnet 4.5**
> entre los orquestadores disponibles en modo agente para el MCP de ontología.

---

## Los servidores disponibles

| Servidor | Para qué sirve | Escribe | Estado |
|---|---|---|---|
| **Fabric Core** | Workspaces, items, carpetas, shortcuts de OneLake, roles y permisos | **Sí** | GA |
| **Fabric IQ** | Descubrir reportes y modelos semánticos, inspeccionar metadatos, ejecutar DAX | No | **GA** |
| **Ontology** | Entidades, relaciones y definiciones; consultas en lenguaje natural | No | Preview |
| **Data agent** | Preguntar a un agente publicado, con sus fuentes | No | — |
| **Eventhouse** | Descubrir esquemas y ejecutar KQL | No | — |
| **Data Warehouse** | Ejecutar T-SQL contra un warehouse | No | — |
| **Activator** | Crear y administrar reglas de monitoreo | **Sí** | — |
| **Operations agent** | Instrucciones, playbooks y monitoreo | **Sí** | — |
| **Power BI Authoring** | Crear modelos semánticos | **Sí** | — |
| **Fabric MCP (local)** | Documentación de API, archivos de OneLake, definiciones de items | **Sí** | — |

La distinción que importa: **Fabric IQ es de solo lectura**. El que crea
artefactos es **Fabric Core**.

---

## Endpoints

```
Fabric Core      https://api.fabric.microsoft.com/v1/mcp/core
Fabric IQ        https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq
                 (con private links: https://api.fabric.microsoft.com/v1/mcp/fabriciq)
Data agent       https://api.fabric.microsoft.com/v1/mcp/workspaces/{WorkspaceId}/dataagents/{DataAgentId}/agent
```

El del data agent sólo responde **después de publicar** el agente. Si no está
publicado devuelve error aunque la URL sea correcta.

---

## Qué puede crear Fabric Core

Las herramientas corresponden una a una con las REST API públicas de Fabric:

| Herramienta | Qué hace | Lectura |
|---|---|---|
| `list_items` | Lista los items de un workspace | Sí |
| `get_item` | Metadatos de un item | Sí |
| `create_item` | **Crea un item** | No |
| `update_item` | Cambia nombre o descripción | No |
| `delete_item` | Elimina un item | No |
| `get_item_definition` | Obtiene la definición | Sí |
| `update_item_definition` | **Reemplaza la definición** | No |
| `bulk_move_items` | Mueve varios items a una carpeta | No |

Más: crear y eliminar workspaces, asignar roles, administrar shortcuts de OneLake
y roles de acceso a datos, y buscar en el catálogo de OneLake entre workspaces.

En la práctica esto alcanza para **levantar el ambiente del workshop completo**
desde una conversación: workspace, lakehouse, notebook con su definición y los
permisos de los participantes.

---

## Conectarlo, paso a paso

Entra ID **no soporta registro dinámico de clientes (DCR)** ni documentos de
metadatos de cliente (CIMD), que son las dos formas en que Claude se registra
solo. Así que hay que registrar una aplicación de Entra propia. Es el paso que
toma tiempo: calcula 20 a 30 minutos la primera vez.

### 1. Registrar la aplicación en Entra

En el centro de administración de Microsoft Entra, **App registrations → New
registration**:

1. Nombre, por ejemplo `Claude - Fabric MCP`.
2. **Accounts in this organizational directory only** (un solo inquilino).
3. Crear.

Luego, en **Authentication → Add a platform**, agregar las URI de redirección
según dónde vayas a usarlo:

| Superficie | Plataforma | URI de redirección |
|---|---|---|
| claude.ai, escritorio, móvil | Web | `https://claude.ai/api/mcp/auth_callback` |
| Claude Code | Mobile and desktop applications | `http://localhost/callback` y `http://127.0.0.1/callback` |

Claude Code usa un puerto efímero distinto en cada sesión, así que la
coincidencia tiene que ignorar el puerto.

### 2. Agregar los permisos

En **API permissions → Add a permission → APIs my organization uses → Power BI
Service → Delegated permissions**:

| Servidor | Permisos |
|---|---|
| Fabric Core | `Catalog.Read.All`, `Workspace.ReadWrite.All`, `Item.ReadWrite.All`, `Capacity.Read.All`, `OneLake.ReadWrite.All` |
| Fabric IQ | `Item.Read.All`, `Item.Execute.All` |

Los dos de Fabric IQ no requieren consentimiento de administrador por defecto.
**Los de escritura sí lo suelen requerir**, así que hay que prever a quién
pedírselo.

Copiar el **Application (client) ID**. No hace falta secreto: Claude lo trata
como cliente público si se deja en blanco.

### 3. Agregar el conector en Claude

**En plan Pro o Max**, en *Customize → Connectors → Add custom connector*.

**En plan Team o Enterprise**, lo agrega un Owner en *Organization settings →
Connectors → Add → Custom → Web*, y después cada miembro entra a
*Customize → Connectors* y pulsa **Connect**. Un miembro sin ese rol no puede
agregarlo por su cuenta.

En el diálogo:

| Campo | Valor |
|---|---|
| Nombre | `Fabric Core` |
| MCP server URL | `https://api.fabric.microsoft.com/v1/mcp/core` |
| Authentication | Sign in now |
| OAuth client | **Use your own OAuth client** |
| Client ID | El Application (client) ID del paso 1 |
| Client secret | En blanco |

Para Fabric IQ, lo mismo con
`https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq`.

Los ajustes de autenticación **no se pueden editar después**. Para cambiarlos
hay que eliminar el conector y volver a agregarlo.

### 4. Probarlo

Activar el conector en el chat desde el botón **+ → Connectors**, y pedir algo
de solo lectura primero:

```
Lista mis workspaces de Fabric
```

Si responde, la cadena completa funciona: autenticación, permisos y
descubrimiento de herramientas.

### En Claude Code

```bash
claude mcp add --transport http fabric-core https://api.fabric.microsoft.com/v1/mcp/core
```

El flujo OAuth se abre en el navegador la primera vez. Necesita igual la
aplicación de Entra con las URI de loopback del paso 1.

### Si falla

| Síntoma | Causa probable |
|---|---|
| "Couldn't reach the MCP server" | URL mal escrita, o el tenant no expone el workload |
| Falla la autorización | Faltan los permisos delegados, o falta el consentimiento de administrador |
| Error de redirección | La URI de redirección no coincide con la del paso 1 |
| Falla sin razón aparente | Acceso condicional: el tráfico sale de la nube de Anthropic, no de tu equipo |

**El acceso condicional es el que más sorprende.** Claude se conecta desde la
infraestructura de Anthropic, cuyo rango de salida es `160.79.104.0/21`. Si hay
políticas por ubicación o por dispositivo conforme, hay que permitir ese rango.
Y si el tenant usa private links para Fabric, el endpoint público no aplica.

---

### Permisos, en detalle

**Fabric Core** acepta el token del recurso `https://api.fabric.microsoft.com`.
Alcances delegados para cubrir todas las herramientas:

```
Catalog.Read.All
Workspace.ReadWrite.All
Item.ReadWrite.All
Capacity.Read.All
OneLake.ReadWrite.All
```

**Fabric IQ** usa la API de Power BI Service y pide sólo `Item.Read.All` e
`Item.Execute.All`. No admite entidad de servicio: sólo usuario delegado.

Si tu cliente MCP no trae una aplicación de Entra preregistrada, hay que
registrar una de un solo inquilino y agregarle esos permisos delegados.

---

## Gobierno: lo que no cambia

Vale la pena decirlo explícitamente en una conversación con cliente, porque es
la primera objeción que aparece:

- **El servidor aplica los permisos del usuario que firma.** Conectarse por MCP
  no otorga acceso a nada que esa persona no pudiera ver de todos modos.
- **RLS y OLS de Power BI siguen restringiendo** lo que vuelve en la respuesta.
- **Las entidades de servicio requieren el ajuste del tenant** que permite llamar
  a las REST API públicas de Fabric. Si el administrador lo bloquea, el servidor
  rechaza esas peticiones.
- **Fabric IQ MCP no se activa ni se desactiva** con el ajuste de "endpoints MCP
  de Power BI": ese controla otra cosa.
- Dónde corre el servidor **no determina** dónde el cliente procesa los datos.
  Esa es una conversación aparte, y es la que de verdad importa para una política
  de datos.

---

## Para el workshop

Dos demostraciones posibles, en orden de impacto:

**1. Levantar el ambiente desde una conversación.** Pedirle a Claude que cree el
workspace, el lakehouse y el notebook del ejercicio. Muestra `create_item` y
`update_item_definition` en acción, y conecta con lo que ya hacen por CI/CD.

**2. Preguntar a la ontología desde fuera de Fabric.** Conectar el MCP de
ontología o el del data agent publicado, y hacer la misma pregunta que se hizo
dentro de Fabric. El punto no es que responda, sino que **la definición de
negocio viaja con el dato**: el agente externo hereda el vocabulario sin que
nadie lo reescriba.

La segunda es la que deja el mensaje de fondo del workshop: la ontología es la
inversión que sobrevive al cambio de herramienta.

---

## Fuentes

- [Servidores MCP de Microsoft Fabric](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list)
- [Fabric Core MCP Server](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/overview-core-mcp-server)
- [Herramientas de Fabric Core MCP](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/tools-core-mcp-server)
- [Autenticación y permisos de Fabric Core MCP](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/permissions-core-mcp-server)
- [Fabric IQ MCP server](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp)
- [Data agent como servidor MCP](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server)
- [Consumir la ontología como servidor MCP](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server)
- [Fabric IQ Ontology MCP en Copilot Studio](https://learn.microsoft.com/microsoft-copilot-studio/mcp-fabric-iq-ontology)
