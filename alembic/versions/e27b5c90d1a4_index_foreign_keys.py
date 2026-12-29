"""index the foreign keys of posts and comments

Revision ID: e27b5c90d1a4
Revises: 9a4d2f6c8e13
Create Date: 2026-12-29 15:30:00.000000

"""

from typing import Sequence, Union

from alembic import op

revision: str = "e27b5c90d1a4"
down_revision: Union[str, None] = "9a4d2f6c8e13"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FOREIGN_KEYS = (("posts", "owner_id"), ("comments", "owner_id"), ("comments", "post_id"))


def upgrade() -> None:
    for table, column in FOREIGN_KEYS:
        op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade() -> None:
    for table, column in reversed(FOREIGN_KEYS):
        op.drop_index(f"ix_{table}_{column}", table_name=table)
