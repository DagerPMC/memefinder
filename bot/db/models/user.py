import typing as t

from sqlalchemy import BIGINT
from sqlalchemy.orm import (
    Mapped,
    relationship,
    mapped_column
)

from bot.db.base import Base
from bot.db.mixin import CreatedUpdatedAtMixin
from bot.db.types import int_pk
from bot.ext.sqlalchemy.lazy import lazy

if t.TYPE_CHECKING:
    from bot.db.models import MemeGroup


class User(Base, CreatedUpdatedAtMixin):
    __tablename__ = 'users'

    id: Mapped[int_pk] = mapped_column(BIGINT)
    username: Mapped[str | None]
    first_name: Mapped[str]
    last_name: Mapped[str | None]

    memegroups: Mapped[list['MemeGroup']] = relationship(
        secondary='memegroup__users'
    )

    @lazy(memegroups)
    async def get_memegroups(self) -> list['MemeGroup']: pass
