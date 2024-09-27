import typing as t

from sqlalchemy import (
    BIGINT,
    false
)
from sqlalchemy.orm import (
    Mapped,
    relationship,
    mapped_column
)

from bot.db.base import Base
from bot.db.mixin import CreatedUpdatedAtMixin
from bot.db.types import (
    int_pk,
    chat_fk,
    user_fk
)
from bot.ext.sqlalchemy.lazy import lazy

if t.TYPE_CHECKING:
    from bot.db.models import MemeGroup


class Chat(Base, CreatedUpdatedAtMixin):
    __tablename__ = 'chat'

    id: Mapped[int_pk] = mapped_column(BIGINT)
    added_by: Mapped[user_fk | None]
    is_storage: Mapped[bool] = mapped_column(server_default=false())

    sources: Mapped[list['Chat']] = relationship(
        secondary='source__storage',
        secondaryjoin='Chat.id == Source2Storage.source_id',
        primaryjoin='Chat.id == Source2Storage.storage_id',
        remote_side=id,
        back_populates='storages'
    )

    storages: Mapped[list['Chat']] = relationship(
        secondary='source__storage',
        secondaryjoin='Chat.id == Source2Storage.storage_id',
        primaryjoin='Chat.id == Source2Storage.source_id',
        remote_side=id,
        back_populates='sources'
    )

    memegroups: Mapped[list['MemeGroup']] = relationship(
        secondary='memegroup__chat'
    )

    @lazy(sources)
    async def get_sources(self) -> list['Chat']: pass

    @lazy(storages)
    async def get_storages(self) -> list['Chat']: pass

    @lazy(memegroups)
    async def get_memegroups(self) -> list['MemeGroup']: pass


class Source2Storage(Base):
    __tablename__ = 'source__storage'

    source_id: Mapped[chat_fk] = mapped_column(primary_key=True)
    storage_id: Mapped[chat_fk] = mapped_column(primary_key=True)
