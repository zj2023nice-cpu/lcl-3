"""initial migration

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'breweries',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('address', sa.String(length=512), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('username', sa.String(length=64), nullable=False),
        sa.Column('password_hash', sa.String(length=256), nullable=False),
        sa.Column('role', sa.Enum('super_admin', 'brewery_admin', 'brewer', 'operator', 'guest', name='roleenum'), nullable=False),
        sa.Column('brewery_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Integer(), nullable=False, default=1),
        sa.ForeignKeyConstraint(['brewery_id'], ['breweries.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username'),
    )

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('target_type', sa.String(length=64), nullable=True),
        sa.Column('target_id', sa.Integer(), nullable=True),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(length=64), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'login_attempts',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ip_address', sa.String(length=64), nullable=True),
        sa.Column('username', sa.String(length=64), nullable=True),
        sa.Column('success', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'inventory_items',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('brewery_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.Enum('malt', 'hop', 'yeast', 'adjunct', name='inventorytypeenum'), nullable=False),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('quantity', sa.Float(), nullable=False, default=0.0),
        sa.Column('unit', sa.String(length=16), nullable=True),
        sa.Column('potential_yield', sa.Float(), nullable=True),
        sa.Column('default_aa', sa.Float(), nullable=True),
        sa.Column('harvest_year', sa.Integer(), nullable=True),
        sa.Column('storage_temp', sa.Float(), nullable=True),
        sa.Column('opened_date', sa.DateTime(), nullable=True),
        sa.Column('expiry_date', sa.DateTime(), nullable=True),
        sa.Column('min_stock', sa.Float(), nullable=True, default=0.0),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['brewery_id'], ['breweries.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'recipes',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('brewery_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('current_version_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['brewery_id'], ['breweries.id'], ),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'recipe_versions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('recipe_id', sa.Integer(), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('target_volume_liters', sa.Float(), nullable=False, default=50.0),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'hop_schedule_items',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('version_id', sa.Integer(), nullable=False),
        sa.Column('inventory_item_id', sa.Integer(), nullable=True),
        sa.Column('weight_g', sa.Float(), nullable=False),
        sa.Column('aa_percent', sa.Float(), nullable=True),
        sa.Column('add_time_minutes', sa.Float(), nullable=True),
        sa.Column('addition_type', sa.Enum('boil_start', 'boil', 'whirlpool', 'dry_hop', name='additiontypeenum'), nullable=True),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], ),
        sa.ForeignKeyConstraint(['version_id'], ['recipe_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'malt_bill_items',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('version_id', sa.Integer(), nullable=False),
        sa.Column('inventory_item_id', sa.Integer(), nullable=True),
        sa.Column('weight_kg', sa.Float(), nullable=False),
        sa.Column('potential_yield', sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], ),
        sa.ForeignKeyConstraint(['version_id'], ['recipe_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'water_profiles',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('version_id', sa.Integer(), nullable=False),
        sa.Column('source_ca', sa.Float(), nullable=True),
        sa.Column('source_mg', sa.Float(), nullable=True),
        sa.Column('source_na', sa.Float(), nullable=True),
        sa.Column('source_so4', sa.Float(), nullable=True),
        sa.Column('source_cl', sa.Float(), nullable=True),
        sa.Column('source_hco3', sa.Float(), nullable=True),
        sa.Column('target_style', sa.String(length=64), nullable=True),
        sa.Column('adjustments', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['version_id'], ['recipe_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'yeast_selections',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('version_id', sa.Integer(), nullable=False),
        sa.Column('strain_name', sa.String(length=128), nullable=False),
        sa.Column('pitch_rate', sa.Float(), nullable=True),
        sa.Column('cell_count', sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(['version_id'], ['recipe_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'batches',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('recipe_version_id', sa.Integer(), nullable=False),
        sa.Column('batch_number', sa.String(length=32), nullable=False),
        sa.Column('target_volume_liters', sa.Float(), nullable=False, default=50.0),
        sa.Column('status', sa.Enum('planned', 'mashing', 'boiling', 'fermenting', 'conditioning', 'packaging', 'completed', 'archived', name='batchstatusenum'), nullable=False, default='planned'),
        sa.Column('assigned_to', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['assigned_to'], ['users.id'], ),
        sa.ForeignKeyConstraint(['recipe_version_id'], ['recipe_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('batch_number'),
    )

    op.create_table(
        'brew_log_entries',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('batch_id', sa.Integer(), nullable=False),
        sa.Column('stage', sa.Enum('mash', 'sparge', 'boil', 'whirlpool', 'chill', 'pitch', 'primary', 'dry_hop', 'cold_crash', 'package', name='brewstageenum'), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('temperature', sa.Float(), nullable=True),
        sa.Column('gravity', sa.Float(), nullable=True),
        sa.Column('ph', sa.Float(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('photo_url', sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'tasting_notes',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('batch_id', sa.Integer(), nullable=False),
        sa.Column('appearance', sa.Float(), nullable=True),
        sa.Column('aroma', sa.Float(), nullable=True),
        sa.Column('flavor', sa.Float(), nullable=True),
        sa.Column('mouthfeel', sa.Float(), nullable=True),
        sa.Column('overall', sa.Float(), nullable=True),
        sa.Column('flavor_tags', sa.JSON(), nullable=True),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('tasted_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id'], ),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_foreign_key('fk_recipes_current_version', 'recipes', 'recipe_versions', ['current_version_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint('fk_recipes_current_version', 'recipes', type_='foreignkey')
    op.drop_table('tasting_notes')
    op.drop_table('brew_log_entries')
    op.drop_table('batches')
    op.drop_table('yeast_selections')
    op.drop_table('water_profiles')
    op.drop_table('malt_bill_items')
    op.drop_table('hop_schedule_items')
    op.drop_table('recipe_versions')
    op.drop_table('recipes')
    op.drop_table('inventory_items')
    op.drop_table('login_attempts')
    op.drop_table('audit_logs')
    op.drop_table('users')
    op.drop_table('breweries')
    op.execute('DROP TYPE IF EXISTS roleenum')
    op.execute('DROP TYPE IF EXISTS inventorytypeenum')
    op.execute('DROP TYPE IF EXISTS additiontypeenum')
    op.execute('DROP TYPE IF EXISTS batchstatusenum')
    op.execute('DROP TYPE IF EXISTS brewstageenum')
