from enum import (
    StrEnum,
    auto
)

from sqlalchemy import String
from sqlalchemy.orm import (
    Mapped,
    mapped_column
)
from sqlalchemy_utils import ChoiceType

from bot.db.base import Base
from bot.db.mixin import CreatedUpdatedAtMixin
from bot.db.types import (
    str50,
    int_pk,
    chat_fk,
    meme_fk,
    user_fk,
    memegroup_fk
)


class MemeGroupStatus(StrEnum):
    active = auto()
    deleted = auto()


class MemeGroup(Base, CreatedUpdatedAtMixin):
    __tablename__ = 'memegroup'

    id: Mapped[int_pk]
    name: Mapped[str50]
    status: Mapped[MemeGroupStatus] = mapped_column(
        ChoiceType(MemeGroupStatus, impl=String(20)),
        default=MemeGroupStatus.active
    )


class MemeGroup2Meme(Base):
    __tablename__ = 'memegroup__meme'

    memegroup_id: Mapped[memegroup_fk] = mapped_column(primary_key=True)
    meme_id: Mapped[meme_fk] = mapped_column(primary_key=True)


class MemeGroup2Chat(Base):
    __tablename__ = 'memegroup__chat'

    memegroup_id: Mapped[memegroup_fk] = mapped_column(primary_key=True)
    chat: Mapped[chat_fk] = mapped_column(primary_key=True)


class MemeGroup2UserPurpose(StrEnum):
    default = auto()
    search = auto()
    full = auto()


class MemeGroup2User(Base):
    __tablename__ = 'memegroup__users'

    memegroup_id: Mapped[memegroup_fk] = mapped_column(primary_key=True)
    user_id: Mapped[user_fk] = mapped_column(primary_key=True)
    purpose: Mapped[MemeGroup2UserPurpose] = mapped_column(
        ChoiceType(MemeGroup2UserPurpose, impl=String(20)),
        default=MemeGroup2UserPurpose.default
    )
