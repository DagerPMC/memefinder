import typing as t

from sqlalchemy import (
    Index,
    text
)
from sqlalchemy.orm import (
    Mapped,
    relationship
)

from bot.db.base import Base
from bot.db.mixin import CreatedUpdatedAtMixin
from bot.db.types import (
    int_pk,
    chat_fk
)
from bot.ext.sqlalchemy.lazy import lazy

if t.TYPE_CHECKING:
    from bot.db.models import (
        Chat,
        MemeGroup
    )


class Meme(Base, CreatedUpdatedAtMixin):
    __tablename__ = 'meme'
    __table_args__ = (
        Index(
            'tgrm_ix_meme_ocr_image_to_text',
            text('(ocr || image_to_text) gist_trgm_ops(siglen=32)'),
            postgresql_using='gist'
        ),
    )

    id: Mapped[int_pk]
    filename: Mapped[str]
    file_id: Mapped[str | None]
    size: Mapped[float]
    chat_id: Mapped[chat_fk]
    message_id: Mapped[int]

    ocr: Mapped[str]
    image_to_text: Mapped[str]

    storage: Mapped['Chat'] = relationship()

    memegroups: Mapped[list['MemeGroup']] = relationship(
        secondary='memegroup__meme'
    )

    @lazy(storage)
    async def get_storage(self) -> 'Chat': pass

    @lazy(memegroups)
    async def get_memegroups(self) -> list['MemeGroup']: pass
