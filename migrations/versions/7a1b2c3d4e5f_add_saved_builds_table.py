"""add saved_builds table

Revision ID: 7a1b2c3d4e5f
Revises: 4062289d7bc0
Create Date: 2026-11-30 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7a1b2c3d4e5f'
down_revision: Union[str, Sequence[str], None] = '4062289d7bc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('saved_builds',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('total_price', sa.Float(), nullable=False, default=0),
    sa.Column('total_benefit', sa.Float(), nullable=False, default=0),
    sa.Column('total_tdp', sa.Integer(), nullable=False, default=0),
    sa.Column('recommended_psu_power', sa.Integer(), nullable=False, default=0),
    sa.Column('components_json', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('saved_builds')