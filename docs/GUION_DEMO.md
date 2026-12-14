# Guion de la demo (7 minutos)

## Antes de empezar (preparación, no se muestra)

```bash
docker compose down -v          # base limpia
docker compose up -d --build    # todo con un comando
```

Tené abierto:
- **Una ventana normal** del navegador en http://localhost:8080 → organizador.
- **Una ventana de incógnito** en http://localhost:8080 → emprendedores. Como el token se guarda en el navegador, así podés tener las dos sesiones a la vez, una al lado de la otra.
- http://localhost:8000/docs, el repositorio de GitHub y la terminal de VS Code.

Si querés ir rápido, antes de la demo dejá cargado a **Beto** con su emprendimiento *Chipá Beto* y todos sus requisitos ya validados, usando las mismas pantallas.

---

## 1. El problema (30 segundos)

> "En Misiones, para entrar a una feria de emprendedores te piden un montón de requisitos, los revisan y después esperás a que haya lugar. Hoy todo eso se hace con planillas, Google Forms o WhatsApp. FeriaMisiones es una API que digitaliza ese proceso: requisitos, postulaciones, cupos y lista de espera."

## 2. Cómo está armado (1 minuto)

Mostrá el DER en GitHub (`docs/DER.md`, se ve como diagrama):

> "Hay dos roles: organizador y emprendedor. Las relaciones 1 a N son usuario–emprendimientos y emprendimiento–productos. Hay dos relaciones N a M: emprendimiento–feria, a través de **Participación**, que guarda el estado de la postulación; y emprendimiento–requisito, a través de **PresentaciónRequisito**."

Mostrá la terminal:

> "Todo levanta con `docker compose up -d --build`: PostgreSQL, después las migraciones de Alembic, después la API y el front. El front es HTML y JavaScript sin frameworks, servido con nginx, que también le reenvía los pedidos a la API."

```bash
docker compose ps -a
```

## 3. La demo del flujo (3 minutos)

Todo desde el front (http://localhost:8080). Cada paso es un requisito funcional del SRS:

1. **Organizador** (ventana normal): entrá con `organizador@feriamisiones.com` / `organizador123` → pestaña **Catálogo** → creá *Constancia de monotributo* y *Carnet de manipulación de alimentos*. **(RF-04)**
2. **Organizador** → **Mis ferias** → **Nueva feria** → creá *Feria Costanera* con **cupo 1**. **(RF-03)**
3. **Ana** (incógnito): pestaña **Crear cuenta** → entra sola **(RF-01)**. Registrá **Yerba Ana** con un producto **(RF-02)**. Los cuadraditos grises dicen *0 de 2 requisitos validados*.
4. **Ana** toca **Postular** en la feria → queda **Pendiente**. **(RF-06)**
5. **Organizador** → **Mis ferias** → **Aprobar** la postulación de Ana → aviso rojo: *"'Yerba Ana' todavía no tiene validados estos requisitos: …"* (la API responde **400**: es una regla de negocio) **(RF-07)**
   > "No deja aprobar y dice qué falta. Esa regla está en el backend, no en el front."
6. **Ana** presenta los dos requisitos: los cuadraditos se ponen amarillos. **(RF-05)**
7. **Organizador** → pestaña **Revisión** → **Observar** uno con el motivo *"La constancia está vencida"* y **Validar** el otro.
8. **Ana** recarga: ve la observación y el botón **Presentar nuevamente**.
   > "Esto antes era un ida y vuelta por WhatsApp."
9. **Organizador** valida el que faltaba → **Mis ferias** → **Aprobar** → **Aprobada**. La barra de cupo se llena: *1 de 1*.

**La parte que más se luce: el cupo y la lista de espera.**

10. **Beto** (ya preparado) se postula → el organizador la aprueba → aviso azul *"No hay cupo disponible. La postulación pasó a lista de espera."* **(RF-08)**
11. Filtro **En lista de espera** → aparece Beto. **(RF-10)**
    > "La feria tiene 1 puesto: el resto espera, por orden de llegada. Y nunca se supera el cupo, aunque dos aprueben a la vez: la fila de la feria se bloquea."
12. **Ana** toca **Dar de baja** → Beto recarga y ve su postulación **Aprobada**. **(RF-09)**
    > "Se liberó el puesto y subió automáticamente el más antiguo de la lista de espera."
13. Si sobra tiempo: **Editar feria** y **Cancelar feria**. **(RF-03)**

Si te preguntan si el front es "de verdad" o solo pinta: abrí F12 → *Network* y mostrá los pedidos a `/api/...`.

Como respaldo, el mismo flujo se puede hacer en http://localhost:8000/docs, o correr `python scripts/verificar_flujo.py`, que lo recorre entero y muestra cada paso.

## 4. Seguridad (1 minuto)

- Registrá un emprendedor con el nombre `<script>alert(1)</script>` → se muestra como texto, no se ejecuta.
  > "Todo lo que se muestra pasa por una función que escapa el HTML. Eso evita XSS."
- Mostrá en la terminal que las contraseñas están hasheadas:
  ```bash
  docker compose exec db psql -U feria -d feria_db -c "select email, rol, password_hash from usuarios;"
  ```
  > "bcrypt, nunca en texto plano. Y el registro público solo crea emprendedores: nadie se puede autoasignar organizador."
- Entrá 6 veces con una clave mala en el login del front → *"Demasiados intentos. Esperá un minuto y probá de nuevo."* (**429**).
  > "Rate limiting: 5 intentos por minuto."

## 5. Calidad (1 minuto)

```bash
ruff check .
pytest
python scripts/verificar_flujo.py
```

> "Ruff está configurado con un límite de complejidad para evitar código espagueti. Hay 32 tests de las reglas de negocio que no necesitan base de datos, y un script que recorre todo el flujo contra la API real."

Si queda tiempo, abrí `app/models/participacion.py` y mostrá `TRANSICIONES_PERMITIDAS`:

> "Los estados de una postulación son una tabla, no una cadena de if. La regla del cupo está en la entidad Feria, no desparramada en las rutas."

---

## Preguntas que te pueden hacer

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué no `create_all()`? | Porque no versiona los cambios. Con Alembic cada cambio es una migración con historia; se puede ir hacia adelante y hacia atrás, y no se pierden datos. |
| ¿Qué pasa si dos aprueban el último puesto a la vez? | La feria se bloquea con `SELECT ... FOR UPDATE`: el segundo espera y ve el cupo actualizado. |
| ¿Por qué el login da el mismo error si el email no existe? | Para no revelar qué emails están registrados. |
| ¿Por qué la clave JWT tiene que tener 32 caracteres o más? | Con una más corta es más fácil falsificar tokens. Si es corta, la app no arranca. |
| ¿Dónde se controla que tenga los requisitos? | En `Feria.aprobar_postulacion`, que le pide al emprendimiento `verificar_requisitos_validados(catalogo)`. Postularse se puede siempre (queda pendiente), como pide el RF-06. |
| ¿Por qué no se puede volver a postular después de darse de baja? | El SRS dice "una sola vez por feria". Además hay un `UNIQUE (emprendimiento_id, feria_id)` en la base. |
| ¿Qué pasa si agrando el cupo de una feria con gente en espera? | Suben automáticamente los primeros de la lista de espera, hasta llenar el cupo nuevo. |
| ¿Dónde está la regla del cupo? | En `Feria.aprobar_postulacion` y `Feria.tiene_cupo_libre`, la entidad dueña de esos datos (anti *feature envy*). |
| ¿Cómo se cumple SOLID? | Ver `docs/ARQUITECTURA.md`: capas con una responsabilidad cada una, errores de dominio que no conocen HTTP, servicios que dependen de contratos (`Protocol`) y no de SQLAlchemy. |
| ¿Por qué los tests no necesitan base de datos? | Porque las reglas están en las entidades y los servicios reciben repositorios por contrato; en los tests se usa uno en memoria. |
| ¿Por qué el front no usa React? | Es un MVP: con JavaScript sin frameworks alcanza, no hay que compilar nada y se entiende cada línea. Igual está separado en módulos con una responsabilidad cada uno (api, sesión, ui, vistas). |
| ¿Y si alguien saltea el front y llama a la API directo? | No pasa nada: todas las reglas y permisos se validan en la API. El front solo es una cara amigable. |
| ¿Por qué no hay que configurar CORS? | Porque nginx sirve el front y reenvía `/api` a la API: para el navegador es todo la misma dirección. |
| ¿Cuándo responde 400, 409 o 422? | 422 es **forma** (falta un campo o el tipo está mal, lo responde Pydantic solo). 400 es **negocio** (aprobar sin requisitos, feria cerrada). 409 es **duplicado** (email repetido, postularse dos veces). |
| ¿Por qué 404 y no 403 si pido algo de otro usuario? | Para quien no es el dueño, ese recurso no existe. Con un 403 sabría que el id existe y podría recorrer ids para averiguar qué hay. El 403 queda solo para el rol equivocado. |
| ¿Cómo se crea el organizador? | El servicio `migracion` corre un script idempotente después de `alembic upgrade head`. Los datos salen de las variables de entorno. |
