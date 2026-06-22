"""add brew photos and gravity readings tables

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-22 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ocr_status_enum = sa.Enum(
    'pending', 'processing', 'success', 'failed', 'corrected',
    name='ocrstatusenum'
)


def upgrade() -> None:
    op.create_table(
        'brew_photos',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('batch_id', sa.Integer(), nullable=False),
        sa.Column('log_entry_id', sa.Integer(), nullable=True),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('stored_filename', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=512), nullable=False),
        sa.Column('thumbnail_path', sa.String(length=512), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('compressed_size', sa.Integer(), nullable=True),
        sa.Column('width', sa.Integer(), nullable=True),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('taken_at', sa.DateTime(), nullable=True),
        sa.Column('uploader_id', sa.Integer(), nullable=True),
        sa.Column('has_watermark', sa.Boolean(), nullable=True, default=False),
        sa.Column('ocr_status', ocr_status_enum, nullable=True, default='pending'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id'], ),
        sa.ForeignKeyConstraint(['log_entry_id'], ['brew_log_entries.id'], ),
        sa.ForeignKeyConstraint(['uploader_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        'ix_brew_photos_batch_id', 'brew_photos', ['batch_id'],
    )
    op.create_index(
        'ix_brew_photos_log_entry_id', 'brew_photos', ['log_entry_id'],
    )
    op.create_index(
        'ix_brew_photos_ocr_status', 'brew_photos', ['ocr_status'],
    )

    op.create_table(
        'gravity_readings',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('photo_id', sa.Integer(), nullable=False),
        sa.Column('raw_text', sa.Text(), nullable=True),
        sa.Column('extracted_gravity', sa.Float(), nullable=True),
        sa.Column('extracted_temperature', sa.Float(), nullable=True),
        sa.Column('extracted_ph', sa.Float(), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('is_corrected', sa.Boolean(), nullable=True, default=False),
        sa.Column('corrected_by', sa.Integer(), nullable=True),
        sa.Column('corrected_at', sa.DateTime(), nullable=True),
        sa.Column('correction_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['photo_id'], ['brew_photos.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['corrected_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        'ix_gravity_readings_photo_id', 'gravity_readings', ['photo_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_gravity_readings_photo_id', table_name='gravity_readings')
    op.drop_table('gravity_readings')

    op.drop_index('ix_brew_photos_ocr_status', table_name='brew_photos')
    op.drop_index('ix_brew_photos_log_entry_id', table_name='brew_photos')
    op.drop_index('ix_brew_photos_batch_id', table_name='brew_photos')
    op.drop_table('brew_photos')

    op.execute('DROP TYPE IF EXISTS ocrstatusenum')
