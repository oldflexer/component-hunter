"""add change_log table

Revision ID: a1b2c3d4e5f6
Revises: 6e61dd39b084
Create Date: 2026-12-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '6e61dd39b084'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('change_log',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('table_name', sa.String(length=50), nullable=False),
    sa.Column('record_id', sa.Integer(), nullable=False),
    sa.Column('action', sa.String(length=10), nullable=False),
    sa.Column('old_values', sa.Text(), nullable=True),
    sa.Column('new_values', sa.Text(), nullable=True),
    sa.Column('changed_at', sa.DateTime(), nullable=True),
    sa.Column('changed_by', sa.String(length=100), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_change_log_changed_at'), 'change_log', ['changed_at'], unique=False)
    op.create_index(op.f('ix_change_log_record_id'), 'change_log', ['record_id'], unique=False)
    op.create_index(op.f('ix_change_log_table_name'), 'change_log', ['table_name'], unique=False)
    op.create_index(op.f('ix_change_log_action'), 'change_log', ['action'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_change_log_action'), table_name='change_log')
    op.drop_index(op.f('ix_change_log_table_name'), table_name='change_log')
    op.drop_index(op.f('ix_change_log_record_id'), table_name='change_log')
    op.drop_index(op.f('ix_change_log_changed_at'), table_name='change_log')
    op.drop_table('change_log')
