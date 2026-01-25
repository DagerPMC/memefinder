import typing as t
from enum import (
    StrEnum,
    auto
)

from pydantic import BaseModel


class UpdateStrategy(StrEnum):
    polling = auto()
    webhook = auto()


class VisionProviderType(StrEnum):
    gemini = auto()
    anthropic = auto()
    openai = auto()


class VisionConfig(BaseModel):
    provider: VisionProviderType = VisionProviderType.gemini
    api_key: str
    model: str | None = None
    rate_limit: int | None = None


class S3StorageConfig(BaseModel):
    endpoint: str
    access_key: str
    secret_key: str
    bucket: str
    secure: bool = True
    public_url: str | None = None


class Settings(BaseModel):
    token: str
    vision: VisionConfig
    updates_strategy: UpdateStrategy
    database_dns: str
    storage: S3StorageConfig


class Config(BaseModel):
    c: t.ClassVar[Settings]
