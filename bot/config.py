from enum import (
    StrEnum,
    auto
)

from pydantic import BaseModel


class UpdateStrategy(StrEnum):
    polling = auto()
    webhook = auto()


class Settings(BaseModel):
    token: str
    updates_strategy: UpdateStrategy


class Config(BaseModel):
    c: Settings
