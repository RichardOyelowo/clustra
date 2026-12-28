"""activity model_name

Revision ID: 3f1c2b9d8a47
Revises: 7c0c8516f585
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa

revision = "3f1c2b9d8a47"
down_revision = "7c0c8516f585"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("activities", sa.Column("model_name", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("activities", "model_name")
