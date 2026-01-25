import typing as t

from sqlalchemy import (
    BIGINT,
    Index,
    text
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from bot.db.base import Base
from bot.db.mixin import CreatedUpdatedAtMixin
from bot.db.types import int_pk, chat_fk
from bot.ext.sqlalchemy.lazy import lazy

if t.TYPE_CHECKING:
    from bot.db.models import MemeGroup


class Meme(Base, CreatedUpdatedAtMixin):
    __tablename__ = 'meme'
    __table_args__ = (
        Index(
            'tgrm_ix_meme_combined_v2',
            text("(ocr || ' ' || image_to_text) gist_trgm_ops(siglen=64)"),
            postgresql_using='gist'
        ),
        Index('ix_meme_storage_key', 'storage_key'),
    )

    id: Mapped[int_pk]
    filename: Mapped[str]
    size: Mapped[float]

    # Source info (where meme came from) - nullable for archive uploads
    file_id: Mapped[str | None]
    chat_id: Mapped[chat_fk | None]
    message_id: Mapped[int | None]

    # Storage info (where meme is saved in S3)
    storage_key: Mapped[str]
    storage_url: Mapped[str]

    ocr: Mapped[str]
    image_to_text: Mapped[str]

    memegroups: Mapped[list['MemeGroup']] = relationship(
        secondary='memegroup__meme'
    )

    @lazy(memegroups)
    async def get_memegroups(self) -> list['MemeGroup']: pass
