# Requisitos funcionales

Numeración y texto según el **SRS** (sección 4). La última columna indica dónde se cumple cada uno y cómo se verifica.

| Código | Requisito (SRS) | Rol | Endpoints | Dónde está la regla |
|---|---|---|---|---|
| RF-01 | Registrarse como emprendedor e iniciar sesión. Las cuentas de organizador no se crean desde el registro público: se cargan por script. | Público | `POST /auth/registro`, `POST /auth/login` | `ServicioAutenticacion.registrar_emprendedor`, `app/arranque/crear_organizador_inicial.py` |
| RF-02 | Crear, editar y consultar sus emprendimientos, y gestionar los productos de cada uno. | Emprendedor | `POST`, `PUT`, `GET /emprendimientos...`; `POST`, `PUT`, `DELETE .../productos/{id}` | `Emprendimiento.actualizar`, `agregar_producto`, `quitar_producto` |
| RF-03 | Crear y editar ferias (nombre, lugar, fecha, cupo) y cerrarlas o cancelarlas. | Organizador | `POST /ferias`, `PUT /ferias/{id}`, `POST /ferias/{id}/cerrar` y `/cancelar` | `Feria.actualizar`, `cerrar`, `cancelar` |
| RF-04 | Gestionar el catálogo de requisitos. | Organizador | `GET`, `POST /requisitos`; `PUT`, `DELETE /requisitos/{id}` | `ServicioRequisitos` (no se borra uno ya presentado) |
| RF-05 | Presentar un requisito para un emprendimiento propio, y que el organizador lo valide u observe. | Ambos | `POST`, `PUT /emprendimientos/{id}/requisitos...`; `.../validar` y `.../observar` | `Emprendimiento.presentar_requisito`, `PresentacionRequisito.validar` y `observar` |
| RF-06 | Postular un emprendimiento propio a una feria abierta, una sola vez por feria. Queda pendiente. | Emprendedor | `POST /ferias/{id}/postulaciones` | `Feria.recibir_postulacion` + `UNIQUE (emprendimiento_id, feria_id)` |
| RF-07 | Rechazar una postulación, o aprobarla solo si el emprendimiento tiene todos los requisitos validados. | Organizador | `POST /postulaciones/{id}/aprobar` y `/rechazar` | `Feria.aprobar_postulacion` → `Emprendimiento.verificar_requisitos_validados` |
| RF-08 | Al aprobar, controlar el cupo: si hay lugar queda aprobada; si no, en espera, sin superar nunca el cupo. | Organizador | `POST /postulaciones/{id}/aprobar` | `Feria.tiene_cupo_libre` + `SELECT ... FOR UPDATE` |
| RF-09 | Darse de baja de una feria. Si tenía lugar aprobado, se libera y se aprueba automáticamente la postulación en espera más antigua. | Emprendedor | `POST /postulaciones/{id}/baja` | `Feria.dar_de_baja` → `_completar_cupo_desde_espera` |
| RF-10 | Ver el estado de sus postulaciones (emprendedor) y las de sus ferias filtradas por estado (organizador). | Ambos | `GET /emprendimientos/{id}/postulaciones`, `GET /ferias/{id}/postulaciones?estado=en_espera` | `ServicioFerias.listar_postulaciones` |

Todos se recorren de punta a punta con `python scripts/verificar_flujo.py` contra la API levantada.

## Roles y pertenencia (SRS 2.1)

- Además del rol, cada ruta verifica que el recurso **pertenezca** a quien lo pide:
  - un emprendedor solo ve y modifica **sus** emprendimientos, productos y postulaciones (si no, 404: un recurso ajeno, para él, no existe);
  - un organizador solo gestiona **sus** ferias y sus postulaciones (404 si no, por el mismo motivo).
- El organizador no puede crear emprendimientos ni postularse; el emprendedor no puede tocar ferias, validar requisitos ni aprobar postulaciones (`SoloOrganizador` y `SoloEmprendedor`).
- Un usuario con `activo = false` no puede iniciar sesión y su token deja de servir.

## Fuera de alcance (SRS 1.2)

Pagos o cobro de stands, mapa de puestos, subida de documentos (los requisitos se registran solo por su estado), notificaciones por correo o WhatsApp y reportes.
