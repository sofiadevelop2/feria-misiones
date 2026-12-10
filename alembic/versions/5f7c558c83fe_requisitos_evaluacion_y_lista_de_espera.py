"""requisitos, evaluacion del emprendimiento y lista de espera

Revision ID: 5f7c558c83fe
Revises: 9e32f691cd06
Create Date: 2026-12-05 19:52:56.313141

Generada con --autogenerate y revisada a mano:
- estado_evaluacion lleva server_default para no romper filas existentes.
- Se agregan los CHECK de las columnas de estado (autogenerate no los crea al cambiar el tipo).
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "5f7c558c83fe"
down_revision: str | Sequence[str] | None = "9e32f691cd06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# columna -> (tabla, nombre del CHECK, valores permitidos)
ESTADOS = {
    "rol": ("usuarios", "ck_usuarios_rol", ("organizador", "emprendedor")),
    "estado_feria": ("ferias", "ck_ferias_estado", ("abierta", "cerrada")),
    "estado_participacion": (
        "participaciones",
        "ck_participaciones_estado",
        ("pendiente", "aprobada", "en_espera", "rechazada", "baja"),
    ),
}
COLUMNA = {"rol": "rol", "estado_feria": "estado", "estado_participacion": "estado"}


def _condicion(columna: str, valores: tuple[str, ...]) -> str:
    return f"{columna} IN ({', '.join(repr(v) for v in valores)})"


def upgrade() -> None:
    op.create_table(
        "requisitos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("es_obligatorio", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nombre"),
    )
    op.create_table(
        "presentaciones_requisito",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("emprendimiento_id", sa.Integer(), nullable=False),
        sa.Column("requisito_id", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(length=20), nullable=False),
        sa.Column("comentario", sa.Text(), nullable=True),
        sa.Column("observacion", sa.Text(), nullable=True),
        sa.CheckConstraint(
            _condicion("estado", ("presentado", "validado", "observado")),
            name="ck_presentaciones_estado",
        ),
        sa.ForeignKeyConstraint(
            ["emprendimiento_id"], ["emprendimientos.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["requisito_id"], ["requisitos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "emprendimiento_id", "requisito_id", name="uq_emprendimiento_requisito"
        ),
    )

    op.add_column(
        "emprendimientos",
        sa.Column(
            "estado_evaluacion",
            sa.String(length=20),
            nullable=False,
            server_default="pendiente",
        ),
    )
    op.add_column("emprendimientos", sa.Column("observacion_evaluacion", sa.Text()))
    op.create_check_constraint(
        "ck_emprendimientos_estado_evaluacion",
        "emprendimientos",
        _condicion("estado_evaluacion", ("pendiente", "aprobado", "rechazado")),
    )

    for clave, (tabla, nombre_check, valores) in ESTADOS.items():
        op.alter_column(tabla, COLUMNA[clave], type_=sa.String(length=20))
        op.create_check_constraint(nombre_check, tabla, _condicion(COLUMNA[clave], valores))


def downgrade() -> None:
    for clave, (tabla, nombre_check, _) in ESTADOS.items():
        op.drop_constraint(nombre_check, tabla, type_="check")
        op.alter_column(tabla, COLUMNA[clave], type_=sa.String(length=11))

    op.drop_constraint("ck_emprendimientos_estado_evaluacion", "emprendimientos", type_="check")
    op.drop_column("emprendimientos", "observacion_evaluacion")
    op.drop_column("emprendimientos", "estado_evaluacion")
    op.drop_table("presentaciones_requisito")
    op.drop_table("requisitos")
