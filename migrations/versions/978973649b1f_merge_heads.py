"""merge heads

Revision ID: 978973649b1f
Revises: 119d0a9c06b1, 7a1b2c3d4e5f
Create Date: 2026-12-15 21:58:23.199167

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '978973649b1f'
down_revision: Union[str, Sequence[str], None] = ('119d0a9c06b1', '7a1b2c3d4e5f')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
