# DER — FeriaMisiones

```mermaid
erDiagram
    USUARIOS ||--o{ EMPRENDIMIENTOS : "tiene (1:N)"
    USUARIOS ||--o{ FERIAS : "organiza (1:N)"
    EMPRENDIMIENTOS ||--o{ PRODUCTOS : "vende (1:N)"
    EMPRENDIMIENTOS ||--o{ PARTICIPACIONES : "se postula"
    FERIAS ||--o{ PARTICIPACIONES : "recibe"
    EMPRENDIMIENTOS ||--o{ PRESENTACIONES_REQUISITO : "presenta"
    REQUISITOS ||--o{ PRESENTACIONES_REQUISITO : "es presentado"

    USUARIOS {
        int id PK
        string nombre
        string email UK
        string password_hash
        string rol "organizador | emprendedor"
        bool activo
        datetime creado_en
    }
    EMPRENDIMIENTOS {
        int id PK
        string nombre
        string rubro
        text descripcion
        string localidad
        int usuario_id FK
    }
    PRODUCTOS {
        int id PK
        string nombre
        text descripcion
        decimal precio
        int emprendimiento_id FK
    }
    FERIAS {
        int id PK
        string nombre
        string lugar
        date fecha
        int cupo_puestos
        string estado "abierta | cerrada | cancelada"
        int organizador_id FK
    }
    PARTICIPACIONES {
        int id PK
        int emprendimiento_id FK
        int feria_id FK
        string estado "pendiente | aprobada | en_espera | rechazada | baja"
        datetime fecha_solicitud
    }
    REQUISITOS {
        int id PK
        string nombre UK
        text descripcion
    }
    PRESENTACIONES_REQUISITO {
        int id PK
        int emprendimiento_id FK
        int requisito_id FK
        string estado "presentado | validado | observado"
        text comentario
        text observacion
    }
```

## Relaciones

| Tipo | Relación | Cómo se implementa |
|------|----------|--------------------|
| 1:N | Un **usuario** (emprendedor) tiene muchos **emprendimientos** | FK `emprendimientos.usuario_id` |
| 1:N | Un **usuario** (organizador) organiza muchas **ferias** | FK `ferias.organizador_id` |
| 1:N | Un **emprendimiento** tiene muchos **productos** | FK `productos.emprendimiento_id` |
| **N:M** | **Emprendimiento ↔ Feria** | Entidad asociativa **`participaciones`**, con el `estado` de la postulación y la `fecha_solicitud` (ordena la lista de espera) |
| **N:M** | **Emprendimiento ↔ Requisito** | Entidad asociativa **`presentaciones_requisito`**, con el `estado` de cada requisito presentado |

## Flujo del negocio (según el SRS)

1. El organizador arma el **catálogo de requisitos** (monotributo, carnet de manipulación de alimentos…).
2. El emprendedor registra su **emprendimiento** y sus **productos**.
3. Presenta cada **requisito**; el organizador lo **valida u observa** (y si lo observa, se vuelve a presentar).
4. El emprendedor **se postula** a una feria abierta, una sola vez por feria: la postulación queda `pendiente`.
5. El organizador **aprueba** la postulación solo si el emprendimiento tiene **todos** los requisitos validados (o la rechaza). Si hay cupo queda `aprobada`; si no, pasa a la **lista de espera** (`en_espera`).
6. Si alguien con lugar aprobado **se da de baja**, se aprueba automáticamente la postulación en espera más antigua.
7. El organizador puede **editar** la feria (si agranda el cupo, suben los primeros en espera), **cerrar** la inscripción o **cancelarla**.

## Reglas que cuida la base de datos

- `email` único y `requisitos.nombre` único.
- `UNIQUE (emprendimiento_id, feria_id)` y `UNIQUE (emprendimiento_id, requisito_id)`: no hay postulaciones ni presentaciones duplicadas.
- CHECK en `rol` y en todos los `estado`: solo aceptan los valores permitidos.
- Si dos pedidos iguales llegan a la vez y el código no alcanza a frenarlos, el `UNIQUE` de la base los rechaza y la API responde 409 (no 500).
- `ON DELETE CASCADE`: si se borra un emprendimiento, se borran sus productos, postulaciones y presentaciones.
