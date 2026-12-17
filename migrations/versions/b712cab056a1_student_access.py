"""Preserve existing users and allow revocation of student sessions."""
from alembic import op
import sqlalchemy as sa

revision = "b712cab056a1"
down_revision = "ea623d82ceaa"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("session_version", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("users", "session_version")
    op.drop_column("users", "is_active")
