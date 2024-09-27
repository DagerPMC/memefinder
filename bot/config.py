import typing as t
from enum import (
    StrEnum,
    auto
)

from pydantic import BaseModel


class UpdateStrategy(StrEnum):
    polling = auto()
    webhook = auto()


class ReaderModel(BaseModel):
    languages: list[str]


class Settings(BaseModel):
    token: str
    reader: ReaderModel
    updates_strategy: UpdateStrategy
    database_dns: str


class Config(BaseModel):
    c: t.ClassVar[Settings]
