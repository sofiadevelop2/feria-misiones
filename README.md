# FeriaMisiones

API REST (con una interfaz web simple) para gestionar **ferias de emprendedores de Misiones**. Los organizadores publican ferias con un cupo de puestos y arman el catálogo de requisitos; los emprendedores registran su emprendimiento y sus productos, presentan los requisitos y se postulan a las ferias. El organizador aprueba una postulación solo si el emprendimiento tiene todos los requisitos validados; si no hay cupo, queda en lista de espera.

**Stack:** FastAPI · PostgreSQL · SQLAlchemy · Alembic · JWT + bcrypt · slowapi · Docker Compose · HTML + JavaScript (sin frameworks) servido con nginx

## Cómo correrlo (con Docker) — un solo comando

Requisito: tener Docker Desktop abierto.

```bash
docker compose up -d --build
```

Esto levanta, en orden:
1. **db**: PostgreSQL 16.
2. **migracion**: aplica las migraciones de Alembic (`alembic upgrade head`) y termina.
3. **api**: la API en http://localhost:8000. La documentación está en http://localhost:8000/docs.
4. **front**: la interfaz web en **http://localhost:8080** (entrá por acá).

Para comprobar que todo anda: http://localhost:8000/salud debe responder `{"api": "ok", "base_de_datos": "ok"}`.

Para apagarlo:

```bash
docker compose down
```

### Usuarios para probar

Al levantar el sistema se crea un **organizador**:
- email: `organizador@feriamisiones.com`
- contraseña: `organizador123` (cambiala con `ORGANIZADOR_INICIAL_PASSWORD` en el `.env`)

Los **emprendedores** se registran solos desde la pantalla de inicio (o con `POST /auth/registro`).

Con la base vacía, lo primero que tiene que hacer el organizador es cargar los **requisitos** (pestaña *Catálogo*).

Para usar las rutas protegidas en `/docs`: botón **Authorize**, en *username* poné el email y en *password* la contraseña.

## Interfaz web

| Pantalla | Quién | Qué se puede hacer |
|---|---|---|
| Acceso | Todos | Iniciar sesión o crear una cuenta de emprendedor (pestañas *Iniciar sesión* / *Crear cuenta*) |
| Emprendedor | Emprendedor | Ver un resumen (emprendimientos, postulaciones activas y aprobadas, ferias abiertas), registrar y editar emprendimientos, gestionar productos, presentar requisitos (y presentar nuevamente los observados), postularse a ferias abiertas y darse de baja |
| Organizador · Revisión | Organizador | Validar u observar los requisitos presentados |
| Organizador · Mis ferias | Organizador | Crear, editar, cerrar y cancelar ferias; aprobar o rechazar postulaciones; filtrarlas por estado (lista de espera) |
| Organizador · Catálogo | Organizador | Crear, editar y eliminar requisitos |

## Endpoints

A través del front, la API también responde en `http://localhost:8080/api/...` (nginx la reenvía).

| Método | Ruta | Quién | Descripción |
|---|---|---|---|
| GET | `/salud` | Público | Estado de la API y la base |
| POST | `/auth/registro` | Público (5/min) | Registrarse como emprendedor |
| POST | `/auth/login` | Público (5/min) | Obtener el token JWT |
| GET | `/auth/yo` | Logueado | Ver mis datos |
| GET | `/requisitos` | Logueado | Listar el catálogo de requisitos |
| POST | `/requisitos` | Organizador | Crear requisito |
| PUT | `/requisitos/{id}` | Organizador | Editar requisito |
| DELETE | `/requisitos/{id}` | Organizador | Borrar requisito (si nadie lo presentó) |
| POST | `/emprendimientos` | Emprendedor | Registrar mi emprendimiento |
| PUT | `/emprendimientos/{id}` | Dueño | Editar mi emprendimiento |
| GET | `/emprendimientos/mios` | Emprendedor | Ver mis emprendimientos |
| GET | `/emprendimientos` | Organizador | Listar todos (para revisar requisitos) |
| GET | `/emprendimientos/{id}` | Dueño u organizador | Ver un emprendimiento |
| GET | `/emprendimientos/{id}/productos` | Logueado | Ver productos |
| POST | `/emprendimientos/{id}/productos` | Dueño | Agregar producto |
| PUT | `/emprendimientos/{id}/productos/{prod}` | Dueño | Editar producto |
| DELETE | `/emprendimientos/{id}/productos/{prod}` | Dueño | Quitar producto |
| GET | `/emprendimientos/{id}/postulaciones` | Dueño u organizador | Ver sus postulaciones y su estado |
| POST | `/emprendimientos/{id}/requisitos` | Dueño | Presentar un requisito |
| GET | `/emprendimientos/{id}/requisitos` | Dueño u organizador | Ver requisitos presentados |
| PUT | `/emprendimientos/{id}/requisitos/{req}` | Dueño | Volver a presentar uno observado |
| POST | `/emprendimientos/{id}/requisitos/{req}/validar` | Organizador | Validar requisito |
| POST | `/emprendimientos/{id}/requisitos/{req}/observar` | Organizador | Observar requisito (con motivo) |
| GET | `/ferias?estado=abierta` | Logueado | Listar ferias |
| GET | `/ferias/{id}` | Logueado | Ver feria (con puestos ocupados) |
| POST | `/ferias` | Organizador | Crear feria |
| PUT | `/ferias/{id}` | Su organizador | Editar feria (si se agranda el cupo, suben los primeros en espera) |
| POST | `/ferias/{id}/cerrar` | Su organizador | Cerrar inscripción |
| POST | `/ferias/{id}/cancelar` | Su organizador | Cancelar la feria |
| POST | `/ferias/{id}/postulaciones` | Emprendedor (dueño) | Postularse (una vez por feria, queda pendiente) |
| GET | `/ferias/{id}/postulaciones?estado=en_espera` | Su organizador | Ver postulaciones, filtradas por estado |
| POST | `/postulaciones/{id}/aprobar` | Organizador de la feria | Aprobar (exige todos los requisitos validados; sin cupo → en espera) |
| POST | `/postulaciones/{id}/rechazar` | Organizador de la feria | Rechazar |
| POST | `/postulaciones/{id}/baja` | Dueño u organizador | Dar de baja (sube el primero en espera) |

### Variables de entorno

Funciona sin configurar nada (usa valores por defecto). Para cambiarlos, copiá `.env.example` como `.env` y editá los valores. **El `.env` nunca se sube a GitHub.**

## Cómo correrlo local (sin Docker para la API)

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # Linux/Mac: cp .env.example .env
docker compose up -d db          # solo la base de datos
alembic upgrade head
uvicorn app.main:app --reload
```

## Migraciones

Cada cambio en `app/models/` se acompaña de una migración nueva:

```bash
alembic revision --autogenerate -m "descripcion del cambio"
alembic upgrade head
```

## Calidad y diagnóstico

```bash
pip install -r requirements-dev.txt
ruff check .        # estilo, nombres, complejidad (código espagueti)
pytest              # tests de reglas de negocio y manejo de errores
alembic check       # modelos y base sincronizados (con la base levantada)
```

Verificación de punta a punta del flujo completo, contra la API levantada (solo usa la biblioteca estándar):

```bash
python scripts/verificar_flujo.py
```

## Documentación

- [docs/DER.md](docs/DER.md): modelo de datos y flujo del negocio.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md): capas y principios de código limpio aplicados.
- [docs/GUION_DEMO.md](docs/GUION_DEMO.md): guion de la demo y preguntas frecuentes.
- [docs/REQUISITOS_FUNCIONALES.md](docs/REQUISITOS_FUNCIONALES.md): los RF-01 a RF-10 del SRS y dónde se cumple cada uno.

## Estructura

```
app/
  main.py               # arma la aplicación (sin lógica de negocio)
  api/rutas/            # endpoints (finos: reciben y responden)
  api/dependencias.py   # usuario actual, roles y servicios
  core/                 # configuración, base, logs, errores, seguridad, rate limiting
  dominio/errores.py    # errores del negocio (no saben nada de HTTP)
  schemas/              # contratos de entrada y salida (Pydantic)
  servicios/            # casos de uso
  repositorios/         # consultas a la base
  models/               # una entidad por archivo, con sus reglas de negocio
  arranque/             # tareas de arranque: crear el organizador inicial
alembic/versions/       # migraciones versionadas
tests/                  # tests de reglas de negocio
scripts/                # verificación de punta a punta del flujo (la corrés vos)
docs/                   # DER y arquitectura
frontend/               # interfaz web (HTML + JS sin frameworks) + nginx
  index.html
  css/estilos.css       # variables de diseño (colores, radios) y componentes
  fuentes/              # tipografía Plus Jakarta Sans (licencia OFL), funciona sin internet
  img/logo.svg          # logo y favicon
  img/feria.svg         # ilustración de la pantalla de acceso
  js/app.js             # enrutador: decide qué vista mostrar según #/ruta
  js/api.js             # único módulo que hace fetch
  js/sesion.js          # único módulo que usa localStorage (token)
  js/ui.js              # HTML seguro (anti XSS), avisos, confirmaciones, acciones
  js/iconos.js          # íconos SVG (en lugar de emojis)
  js/componentes.js     # piezas visuales compartidas: fecha, barra de cupo, progreso
  js/vistas/            # acceso, emprendedor, organizador
  nginx.conf            # sirve el front y reenvía /api a la API
pyproject.toml          # configuración de ruff y pytest
```
