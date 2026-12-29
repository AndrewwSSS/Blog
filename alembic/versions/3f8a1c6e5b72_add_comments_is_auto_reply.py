"""add comments.is_auto_reply

Revision ID: 3f8a1c6e5b72
Revises: e27b5c90d1a4
Create Date: 2026-12-29 17:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "3f8a1c6e5b72"
down_revision: Union[str, None] = "e27b5c90d1a4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "comments",
        sa.Column("is_auto_reply", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("comments", "is_auto_reply")
