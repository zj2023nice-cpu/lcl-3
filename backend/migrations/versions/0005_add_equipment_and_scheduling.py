"""add equipment table and scheduling fields

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


equipment_type_enum = sa.Enum(
    'fermenter', 'bright_tank', 'brew_house', 'keg', 'other',
    name='equipmenttypeenum'
)

equipment_status_enum = sa.Enum(
    'available', 'in_use', 'maintenance', 'cleaning',
    name='equipmentstatusenum'
)


def upgrade() -> None:
    op.create_table(
        'equipment',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('brewery_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('type', equipment_type_enum, nullable=False, default='fermenter'),
        sa.Column('capacity_liters', sa.Float(), nullable=False),
        sa.Column('status', equipment_status_enum, nullable=False, default='available'),
        sa.Column('location', sa.String(length=128), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['brewery_id'], ['breweries.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        'ix_equipment_brewery_id', 'equipment', ['brewery_id'],
    )
    op.create_index(
        'ix_equipment_type', 'equipment', ['type'],
    )
    op.create_index(
        'ix_equipment_status', 'equipment', ['status'],
    )

    with op.batch_alter_table('batches') as batch_op:
        batch_op.add_column(sa.Column('equipment_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('scheduled_start', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('scheduled_end', sa.DateTime(), nullable=True))
        batch_op.create_foreign_key(
            'fk_batches_equipment_id',
            'equipment', ['equipment_id'], ['id'],
        )

    with op.batch_alter_table('recipe_versions') as batch_op:
        batch_op.add_column(sa.Column('fermentation_days', sa.Integer(), nullable=True, default=14))
        batch_op.add_column(sa.Column('conditioning_days', sa.Integer(), nullable=True, default=7))


def downgrade() -> None:
    with op.batch_alter_table('recipe_versions') as batch_op:
        batch_op.drop_column('conditioning_days')
        batch_op.drop_column('fermentation_days')

    with op.batch_alter_table('batches') as batch_op:
        batch_op.drop_constraint('fk_batches_equipment_id', type_='foreignkey')
        batch_op.drop_column('scheduled_end')
        batch_op.drop_column('scheduled_start')
        batch_op.drop_column('equipment_id')

    op.drop_index('ix_equipment_status', table_name='equipment')
    op.drop_index('ix_equipment_type', table_name='equipment')
    op.drop_index('ix_equipment_brewery_id', table_name='equipment')
    op.drop_table('equipment')

    op.execute('DROP TYPE IF EXISTS equipmentstatusenum')
    op.execute('DROP TYPE IF EXISTS equipmenttypeenum')
