"""Catálogo inicial: variables, sensores y su matriz (especificación §2.3)

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-18

Los rangos físicos y los valores centinela quedan sin definir (ver ``app/db/seed.py``).
"""

from alembic import op

from app.db.seed import seed_catalog

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    seed_catalog(op.get_bind())


def downgrade() -> None:
    op.execute("DELETE FROM sensor_variable")
    op.execute("DELETE FROM sensor_catalogo")
    op.execute("DELETE FROM variable")
