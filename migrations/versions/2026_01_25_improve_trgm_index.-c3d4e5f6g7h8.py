"""improve trgm index

Revision ID: c3d4e5f6g7h8
Revises: b1c2d3e4f5g6
Create Date: 2026-01-25 14:00:00.000000

"""
from alembic import op

revision = 'c3d4e5f6g7h8'
down_revision = 'b1c2d3e4f5g6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create new index concurrently (no table lock)
    # Note: CONCURRENTLY cannot run inside a transaction, so we need to commit first
    op.execute("COMMIT")
    op.execute("""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS tgrm_ix_meme_combined_v2
        ON meme USING gist ((ocr || ' ' || image_to_text) gist_trgm_ops(siglen=64))
    """)
    op.execute("DROP INDEX IF EXISTS tgrm_ix_meme_ocr_image_to_text")


def downgrade() -> None:
    op.execute("COMMIT")
    op.execute("""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS tgrm_ix_meme_ocr_image_to_text
        ON meme USING gist ((ocr || image_to_text) gist_trgm_ops(siglen=32))
    """)
    op.execute("DROP INDEX IF EXISTS tgrm_ix_meme_combined_v2")
