"""add missing indexes for performance

Revision ID: 119d0a9c06b1
Revises: 4062289d7bc0
Create Date: 2026-11-30 19:13:19.264601

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '119d0a9c06b1'
down_revision: Union[str, Sequence[str], None] = '4062289d7bc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_attribute_values_product_id', 'attribute_values', ['product_id'])
    op.create_index('ix_attribute_values_attribute_id', 'attribute_values', ['attribute_id'])
    op.create_index('ix_products_type_id', 'products', ['type_id'])
    op.create_index('ix_products_model_id', 'products', ['model_id'])
    op.create_index('ix_models_type_id', 'models', ['type_id'])
    op.create_index('ix_model_scores_model_id', 'model_scores', ['model_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_attribute_values_product_id', 'attribute_values')
    op.drop_index('ix_attribute_values_attribute_id', 'attribute_values')
    op.drop_index('ix_products_type_id', 'products')
    op.drop_index('ix_products_model_id', 'products')
    op.drop_index('ix_models_type_id', 'models')
    op.drop_index('ix_model_scores_model_id', 'model_scores')
