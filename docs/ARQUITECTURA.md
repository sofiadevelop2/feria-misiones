# Arquitectura y principios de código limpio

## Capas

```
Pedido HTTP
   │
   ▼
app/api/rutas/        ← Recibe el pedido, valida la entrada (Pydantic) y devuelve la respuesta.
   │                    No tiene reglas de negocio.
   ▼
app/servicios/        ← Coordina un caso de uso: busca los datos, llama a las entidades y guarda.
   │
   ▼
app/repositorios/     ← Única capa que escribe consultas a la base (SQLAlchemy).
   │
   ▼
app/models/           ← Entidades con sus reglas de negocio (dominio rico).
   │                    "¿Hay cupo?", "¿se puede aprobar?" se responden acá.
   ▼
PostgreSQL            ← Persistencia (SQLAlchemy + migraciones con Alembic).
```

Las dependencias van **hacia abajo**: una ruta conoce a un servicio, un servicio conoce a las entidades. Las entidades no conocen a nadie de arriba (ni FastAPI ni HTTP).

## Principios aplicados

### SRP · Responsabilidad única
Cada módulo tiene un solo motivo para cambiar:

| Módulo | Única responsabilidad |
|---|---|
| `core/config.py` | Leer la configuración del entorno |
| `core/database.py` | Conectarse a la base |
| `core/logging.py` | Configurar los logs |
| `core/manejo_errores.py` | Traducir errores a respuestas HTTP |
| `dominio/errores.py` | Definir los errores del negocio |
| `core/seguridad.py` | Hashear contraseñas y crear/leer tokens JWT |
| `core/limitador.py` | Rate limiting |
| `api/dependencias.py` | Construir servicios y verificar usuario/rol |
| `schemas/*.py` | Contratos de entrada y salida de la API |
| `repositorios/*.py` | Consultas a la base |
| `servicios/*.py` | Un caso de uso por método (registrar, iniciar sesión...) |
| `models/*.py` | Una entidad por archivo, con sus reglas |
| `main.py` | Armar la aplicación juntando las piezas (no tiene lógica) |

### Eliminación de *feature envy*
*Feature envy* es cuando una función usa más los datos de **otro** objeto que los propios. La regla vive en la entidad dueña de los datos.

```python
# Mal (feature envy): el servicio "le revisa las tripas" a la feria
aprobadas = [p for p in feria.participaciones if p.estado == "aprobada"]
if len(aprobadas) < feria.cupo_puestos and feria.estado == "abierta":
    ...

# Bien: se le pregunta a la feria, que es la dueña de esos datos
if feria.tiene_cupo_libre:
    ...
```

Ejemplos en el código: `Feria.tiene_cupo_libre`, `Feria.lista_de_espera()`, `Emprendimiento.verificar_requisitos_validados()`, `Emprendimiento.pertenece_a()`.

Al aprobar una postulación, la feria no revisa una por una las presentaciones del emprendimiento: le **pide** al emprendimiento que verifique sus propios requisitos (`participacion.emprendimiento.verificar_requisitos_validados(catalogo)`). Cada entidad responde por sus datos.

### *Tell, don't ask* (decí, no preguntes)
En lugar de leer el estado y cambiarlo desde afuera, se le **pide** a la entidad que haga la acción, y ella valida si puede:

```python
# Mal:  participacion.estado = "aprobada"   (cualquiera la puede dejar en un estado inválido)
# Bien: participacion.aprobar()             (valida la transición o lanza un error)
```

### Máquina de estados en vez de código espagueti
Las transiciones permitidas de una postulación están en **una tabla** (`TRANSICIONES_PERMITIDAS` en `models/participacion.py`), no en una cadena de `if/elif`. Para agregar un estado se cambia una línea.

```
pendiente ──► aprobada ──► baja
    │  ▲          ▲
    │  │          │ (se libera un puesto)
    ▼  │          │
en_espera ────────┘
    │
    ▼
rechazada
```

### OCP · Abierto/cerrado
`core/manejo_errores.py` usa un diccionario `error → código HTTP`. Para agregar un tipo de error nuevo se agrega una línea en el diccionario, sin modificar la función que maneja los errores.

### DIP · Inversión de dependencias
El dominio no depende del framework: las entidades lanzan `ReglaDeNegocioVioladaError`, no `HTTPException`. Solo `core/manejo_errores.py` sabe que eso se traduce en un 400. Por eso las reglas de negocio se pueden testear sin levantar el servidor.

Lo mismo pasa con los repositorios: `ServicioAutenticacion` recibe un `RepositorioUsuarios` (un *contrato*, definido con `Protocol`), no una sesión de SQLAlchemy. En producción se le pasa `RepositorioUsuariosSQL`; en los tests, `RepositorioUsuariosEnMemoria`. El servicio no se entera de la diferencia.

### Seguridad
- Contraseñas con **bcrypt** (hash con sal aleatoria). Nunca se guardan ni se devuelven en texto plano: `UsuarioRespuesta` no incluye `password_hash`.
- **JWT** firmado, con vencimiento. La clave tiene que tener 32 caracteres o más, si no la app no arranca.
- El **registro público solo crea emprendedores**: nadie puede autoasignarse el rol organizador. El organizador inicial se crea al levantar el sistema.
- Login fallido: el **mismo mensaje** si el email no existe o la contraseña es incorrecta, para no revelar qué emails están registrados.
- **Rate limiting** de 5 pedidos por minuto por IP en `/auth/login` y `/auth/registro` (responde 429).
- Los permisos por rol se verifican con una dependencia reutilizable (`SoloOrganizador`, `SoloEmprendedor`), no repitiendo `if` en cada ruta.
- **Un recurso ajeno responde 404, no 403.** Si Ana pide el emprendimiento de Beto, la API contesta lo mismo que si ese id no existiera. Así nadie puede recorrer ids para averiguar qué existe.

### Códigos de respuesta
| Código | Cuándo | Error de dominio |
|---|---|---|
| 400 | La acción va contra una regla del negocio (aprobar sin requisitos, cupo lleno, feria cerrada) | `ReglaDeNegocioVioladaError` |
| 401 | Falta el token, es inválido, o el email/contraseña no coinciden | `NoAutenticadoError` |
| 403 | El rol no permite la acción (un emprendedor crea una feria), o la cuenta está desactivada | `PermisoDenegadoError` |
| 404 | El recurso no existe, **o es de otro usuario** | `RecursoNoEncontradoError` |
| 409 | El dato ya existe: email repetido, postularse dos veces, requisito con el mismo nombre | `ConflictoError` |
| 422 | El pedido tiene mal la forma (falta un campo, tipo equivocado): lo responde Pydantic solo | — |

Regla para recordar: **422 es forma, 400 es negocio, 409 es duplicado.**

### DRY · No repetirse
`repositorios/base.py` tiene, una sola vez, lo que todos los repositorios necesitan: `obtener` (con 404 automático), `agregar` y `guardar`. Cada repositorio concreto solo agrega sus consultas propias.

### Concurrencia: dos pedidos a la vez
Al aprobar o dar de baja una postulación, o al editar el cupo de una feria, la feria se carga con `SELECT ... FOR UPDATE` (`RepositorioFeriasSQL.obtener_para_modificar`). Si dos organizadores aprueban al mismo tiempo el último puesto, el segundo espera a que termine el primero y ve el cupo actualizado: la feria nunca supera su cupo. Aprobar, dar de baja y subir de la lista de espera pasan en **una sola transacción** (un solo `commit`), como recomienda el SRS.

Las combinaciones únicas (emprendimiento + feria, emprendimiento + requisito) se cuidan en el código **y también en la base** (`UNIQUE`). Si dos pedidos iguales llegan a la vez y los dos pasan el chequeo del código, la base rechaza el segundo y `core/manejo_errores.py` lo traduce a un 409 en lugar de un error 500.

### Nombres legibles
- Funciones con verbo: `recibir_postulacion`, `dar_de_baja`, `requisitos_sin_validar`.
- Booleanos que se leen como pregunta: `esta_abierta`, `tiene_cupo_libre`, `es_organizador`.
- Errores con sufijo `Error`: `ConflictoError`, `PermisoDenegadoError`.
- Sin abreviaturas crípticas (`p`, `tmp`, `data2`), salvo en comprensiones cortas.

## Frontend

HTML, CSS y JavaScript **sin frameworks** (módulos ES), servido por **nginx** en el servicio `front` de Docker Compose.

```
navegador ──► nginx :8080 ──┬── /          → archivos del front (index.html, css, js)
                            └── /api/...   → api:8000/...  (FastAPI)
```

Front y API quedan en la **misma dirección**, así que no hace falta configurar CORS.

Los mismos principios que en el backend, en chico:

| Módulo | Única responsabilidad |
|---|---|
| `js/api.js` | Hablar con la API. Es el **único** que hace `fetch`; las vistas llaman `api.ferias.crear(datos)` y nunca arman URLs ni encabezados. Si el token vence (401), cierra la sesión. |
| `js/sesion.js` | Guardar el token. Es el **único** que toca `localStorage`. |
| `js/ui.js` | Utilidades compartidas: HTML seguro, avisos, formateo de fechas y precios, delegación de eventos. |
| `js/componentes.js` | Piezas visuales que usan las dos vistas (fecha en bloque, barra de cupo, progreso de requisitos, recuadros de resumen). Se escriben una vez y se reutilizan (DRY). |
| `js/app.js` | Enrutador: según `#/ruta` y el rol del usuario, monta una vista. Un emprendedor que escribe `#/organizador` es redirigido. |
| `js/vistas/*.js` | Una vista por pantalla: cargan datos, arman el HTML y declaran sus acciones. |

- **Anti XSS:** todo el HTML se arma con la plantilla `` html`...` `` de `ui.js`, que **escapa cada valor** automáticamente. Si alguien se registra con el nombre `<script>alert(1)</script>`, se muestra como texto y no se ejecuta.
- **Delegación de eventos:** los botones y formularios tienen `data-accion="aprobar"` y cada vista declara un objeto `{ aprobar: ..., rechazar: ... }`. Un solo listener por vista en lugar de uno por botón, y sin cadenas de `if`.
- **Las reglas siguen en el backend.** El front solo oculta botones que no corresponden (por comodidad), pero la API valida todo: si se fuerza un pedido, responde 400/403/404/409 y el front muestra el mensaje en un aviso.
- **La seguridad del rol no depende del front:** ocultar la pantalla de organizador es solo UX; los permisos reales los chequea la API con `SoloOrganizador`.
- **Rate limiting detrás de nginx:** nginx reemplaza `X-Forwarded-For` con la IP real del cliente y uvicorn corre con `--proxy-headers`, así el límite de 5 intentos por minuto cuenta **por persona** y no por nginx. Se reemplaza (no se agrega) para que un cliente no pueda inventarse otra IP.
- **Token en `localStorage`:** es lo más simple para un MVP. La alternativa más segura (cookie `HttpOnly`) queda como mejora futura; el riesgo de XSS se mitiga con el escapado de todo el HTML.

## Diagnóstico

| Herramienta | Qué detecta | Comando |
|---|---|---|
| **ruff** | Errores, estilo, nombres, imports, **complejidad ciclomática > 8** (código espagueti), funciones con demasiados argumentos o ramas, números mágicos | `ruff check .` |
| **pytest** | Que las reglas de negocio y el manejo de errores funcionen | `pytest` |
| **alembic check** | Que los modelos y la base estén sincronizados | `alembic check` |
| **`GET /salud`** | Que la API esté viva y conectada a PostgreSQL | navegador o curl |
| **Consola del navegador (F12)** | Errores de JavaScript y pedidos fallidos del front | pestañas *Console* y *Network* |
| **logs** | Cada error inesperado se registra con su traceback; al cliente solo se le devuelve "Error interno del servidor" | `docker compose logs api` |

La configuración de ruff está en `pyproject.toml`.
