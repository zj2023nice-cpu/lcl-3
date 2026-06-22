"""add recipe advanced search fields and recipe views

Revision ID: 0006
Revises: 0005
Create Date: 2026-06-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0006'
down_revision: Union[str, None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('recipes') as batch_op:
        batch_op.add_column(sa.Column('name_pinyin', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('tags', sa.JSON(), nullable=True))

    op.create_table(
        'recipe_views',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('filters', sa.JSON(), nullable=False),
        sa.Column('sort_by', sa.String(length=64), nullable=True),
        sa.Column('sort_order', sa.String(length=8), nullable=True, default='desc'),
        sa.Column('is_default', sa.Integer(), nullable=False, default=0),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        'ix_recipe_views_user_id', 'recipe_views', ['user_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_recipe_views_user_id', table_name='recipe_views')
    op.drop_table('recipe_views')

    with op.batch_alter_table('recipes') as batch_op:
        batch_op.drop_column('tags')
        batch_op.drop_column('name_pinyin')
