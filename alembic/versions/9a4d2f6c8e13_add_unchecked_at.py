"""add unchecked_at to posts and comments

Revision ID: 9a4d2f6c8e13
Revises: 7c3e9a1b2f40
Create Date: 2026-12-27 14:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "9a4d2f6c8e13"
down_revision: Union[str, None] = "7c3e9a1b2f40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ("posts", "comments")


def upgrade() -> None:
    for table in TABLES:
        op.add_column(table, sa.Column("unchecked_at", sa.DateTime(timezone=True), nullable=True))
        op.create_index(
            f"ix_{table}_unchecked",
            table,
            ["unchecked_at"],
            postgresql_where=sa.text("unchecked_at IS NOT NULL"),
        )


def downgrade() -> None:
    for table in TABLES:
        op.drop_index(f"ix_{table}_unchecked", table_name=table)
        op.drop_column(table, "unchecked_at")
