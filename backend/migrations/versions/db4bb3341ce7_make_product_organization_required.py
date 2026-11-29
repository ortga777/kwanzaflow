
"""make product organization required

Revision ID: db4bb3341ce7
Revises: 4322580050c1
"""

from alembic import op
import sqlalchemy as sa


revision = "db4bb3341ce7"
down_revision = "4322580050c1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()

    orphan_count = connection.execute(
        sa.text(
            "SELECT COUNT(*) FROM products "
            "WHERE organization_id IS NULL"
        )
    ).scalar_one()

    if orphan_count:
        raise RuntimeError(
            f"Migração interrompida: existem {orphan_count} "
            "produtos sem empresa associada. "
            "Atribui-os explicitamente antes de continuar."
        )

    with op.batch_alter_table("products") as batch_op:
        batch_op.alter_column(
            "organization_id",
            existing_type=sa.Integer(),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("products") as batch_op:
        batch_op.alter_column(
            "organization_id",
            existing_type=sa.Integer(),
            nullable=True,
        )