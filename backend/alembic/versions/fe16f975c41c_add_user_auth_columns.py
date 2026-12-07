"""add user auth columns

Revision ID: fe16f975c41c
Revises: 4781d6a6fbc4
Create Date: 2026-11-30 18:54:41.792550

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "fe16f975c41c"
down_revision: str | Sequence[str] | None = "4781d6a6fbc4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # batch mode: SQLite can't ALTER-add NOT NULL columns or unique constraints in place.
    # No user can be created yet (UserService.create_user is unimplemented), so the
    # table is empty and the NOT NULL username/password_hash columns need no backfill.
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("username", sa.String(length=16), nullable=False))
        batch_op.add_column(sa.Column("password_hash", sa.String(length=255), nullable=False))
        batch_op.add_column(
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.add_column(
            sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.add_column(sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_unique_constraint("uq_users_username", ["username"])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("uq_users_username", type_="unique")
        batch_op.drop_column("updated_at")
        batch_op.drop_column("is_admin")
        batch_op.drop_column("is_active")
        batch_op.drop_column("password_hash")
        batch_op.drop_column("username")
