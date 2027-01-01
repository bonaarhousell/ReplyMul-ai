"""enforce channel connection uniqueness

Revision ID: fe44ed163f95
Revises: 13a173a63cd8
Create Date: 2027-01-02 05:18:36.547243

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fe44ed163f95'
down_revision: Union[str, Sequence[str], None] = '13a173a63cd8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        "uq_channel_connection_active_tenant_channel",
        "channel_connections",
        ["id_tenant", "id_channel"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )
    op.create_unique_constraint(
        "uq_channel_connection_external_account",
        "channel_connections",
        ["external_account_id"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "uq_channel_connection_external_account",
        "channel_connections",
        type_="unique",
    )
    op.drop_index(
        "uq_channel_connection_active_tenant_channel",
        table_name="channel_connections",
    )
