"""add tags

Revision ID: d4f4a1b4c001
Revises: c9b2edd051a6

Created for homework 04. Equivalent to Alembic autogenerate for Tag/event_tags;
reviewed to ensure downgrade drops only the new tables.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "d4f4a1b4c001"
down_revision: Union[str, Sequence[str], None] = "c9b2edd051a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tags",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="tags_pkey"),
        sa.UniqueConstraint("name", name="tags_name_key"),
    )
    op.create_table(
        "event_tags",
        sa.Column("event_id", sa.BigInteger(), nullable=False),
        sa.Column("tag_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], name="event_tags_event_id_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name="event_tags_tag_id_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id", "tag_id", name="event_tags_pkey"),
    )


def downgrade() -> None:
    op.drop_table("event_tags")
    op.drop_table("tags")
