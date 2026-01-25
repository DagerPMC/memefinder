"""add s3 storage

Revision ID: b1c2d3e4f5g6
Revises: aa56c35f3f1c
Create Date: 2026-01-25 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'b1c2d3e4f5g6'
down_revision = 'aa56c35f3f1c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('meme', sa.Column('storage_key', sa.String(), nullable=True))
    op.add_column('meme', sa.Column('storage_url', sa.String(), nullable=True))

    op.alter_column('meme', 'chat_id', nullable=True)
    op.alter_column('meme', 'message_id', nullable=True)

    op.drop_constraint('meme_chat_id_fkey', 'meme', type_='foreignkey')

    op.create_index('ix_meme_storage_key', 'meme', ['storage_key'])


def downgrade() -> None:
    op.drop_index('ix_meme_storage_key', table_name='meme')

    op.create_foreign_key(
        'meme_chat_id_fkey', 'meme', 'chat',
        ['chat_id'], ['id'], ondelete='CASCADE'
    )

    op.alter_column('meme', 'message_id', nullable=False)
    op.alter_column('meme', 'chat_id', nullable=False)

    op.drop_column('meme', 'storage_url')
    op.drop_column('meme', 'storage_key')
