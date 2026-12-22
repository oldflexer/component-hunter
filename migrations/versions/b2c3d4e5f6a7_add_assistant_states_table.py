"""add assistant_states table

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'assistant_states',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('current_step', sa.String(length=50), nullable=True),
        sa.Column('selected_components', sa.Text(), nullable=False),
        sa.Column('total_price', sa.Float(), nullable=False),
        sa.Column('total_tdp', sa.Integer(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_assistant_states_session_id'), 'assistant_states', ['session_id'], unique=True)
    op.create_index(op.f('ix_assistant_states_updated_at'), 'assistant_states', ['updated_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_assistant_states_updated_at'), table_name='assistant_states')
    op.drop_index(op.f('ix_assistant_states_session_id'), table_name='assistant_states')
    op.drop_table('assistant_states')