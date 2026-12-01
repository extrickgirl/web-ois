"""Login failures and admin audit log for homework 05.

Revision ID: e5c10d0ab501
Revises: 7222c5e25ea9
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "e5c10d0ab501"
down_revision = "7222c5e25ea9"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "login_failures",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("login_failures_email_idx", "login_failures", ["email"])
    op.create_index("login_failures_attempted_at_idx", "login_failures", ["attempted_at"])
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("identity", sa.Text(), nullable=False),
        sa.Column("object_id", sa.Text(), nullable=True),
        sa.Column("changes", JSONB, nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("audit_log_created_at_idx", "audit_log", ["created_at"])


def downgrade():
    op.drop_index("audit_log_created_at_idx", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_index("login_failures_attempted_at_idx", table_name="login_failures")
    op.drop_index("login_failures_email_idx", table_name="login_failures")
    op.drop_table("login_failures")
