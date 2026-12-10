"""ajustes segun el SRS: requisitos al aprobar la postulacion, cancelar ferias y campos nuevos

Revision ID: b3a1c4d2e5f6
Revises: 5f7c558c83fe
Create Date: 2026-12-07 10:00:00

Escrita a mano a partir del SRS (secciones 2.2 y 4):
- Los requisitos se controlan al aprobar la POSTULACIÓN, no el emprendimiento:
  se quitan estado_evaluacion / observacion_evaluacion y requisitos.es_obligatorio.
- Ferias: nuevo estado "cancelada" (se reemplaza el CHECK).
- Campos nuevos: usuarios.activo, emprendimientos.localidad, productos.descripcion.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b3a1c4d2e5f6"
down_revision: str | Sequence[str] | None = "5f7c558c83fe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LOCALIDAD_PARA_FILAS_EXISTENTES = "Sin especificar"


def _condicion(columna: str, valores: tuple[str, ...]) -> str:
    return f"{columna} IN ({', '.join(repr(v) for v in valores)})"


def _reemplazar_check_de_ferias(valores: tuple[str, ...]) -> None:
    op.drop_constraint("ck_ferias_estado", "ferias", type_="check")
    op.create_check_constraint("ck_ferias_estado", "ferias", _condicion("estado", valores))


def upgrade() -> None:
    # Evaluación del emprendimiento: ya no existe (se evalúa cada postulación)
    op.drop_constraint("ck_emprendimientos_estado_evaluacion", "emprendimientos", type_="check")
    op.drop_column("emprendimientos", "observacion_evaluacion")
    op.drop_column("emprendimientos", "estado_evaluacion")
    op.drop_column("requisitos", "es_obligatorio")

    # Ferias canceladas
    _reemplazar_check_de_ferias(("abierta", "cerrada", "cancelada"))

    # Campos nuevos. localidad es obligatoria: las filas que ya existían reciben un
    # valor provisorio y después se quita el default (los nuevos la tienen que mandar).
    op.add_column(
        "usuarios",
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "emprendimientos",
        sa.Column(
            "localidad",
            sa.String(length=80),
            nullable=False,
            server_default=LOCALIDAD_PARA_FILAS_EXISTENTES,
        ),
    )
    op.alter_column("emprendimientos", "localidad", server_default=None)
    op.add_column("productos", sa.Column("descripcion", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("productos", "descripcion")
    op.drop_column("emprendimientos", "localidad")
    op.drop_column("usuarios", "activo")

    # Las ferias canceladas vuelven a "cerrada" para respetar el CHECK anterior
    op.execute("UPDATE ferias SET estado = 'cerrada' WHERE estado = 'cancelada'")
    _reemplazar_check_de_ferias(("abierta", "cerrada"))

    op.add_column(
        "requisitos",
        sa.Column("es_obligatorio", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "emprendimientos",
        sa.Column(
            "estado_evaluacion", sa.String(length=20), nullable=False, server_default="pendiente"
        ),
    )
    op.add_column("emprendimientos", sa.Column("observacion_evaluacion", sa.Text()))
    op.create_check_constraint(
        "ck_emprendimientos_estado_evaluacion",
        "emprendimientos",
        _condicion("estado_evaluacion", ("pendiente", "aprobado", "rechazado")),
    )
