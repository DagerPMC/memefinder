import typing as t

from bot.storage.base import StorageBackend, StoredFile
from bot.storage.s3 import S3Storage

if t.TYPE_CHECKING:
    from bot.config import S3StorageConfig

__all__ = ['StorageBackend', 'StoredFile', 'S3Storage', 'get_storage', 'init_storage']

_storage: StorageBackend | None = None


def get_storage() -> StorageBackend:
    if _storage is None:
        raise RuntimeError("Storage not initialized")
    return _storage


def init_storage(config: 'S3StorageConfig') -> None:
    global _storage
    _storage = S3Storage(
        endpoint=config.endpoint,
        access_key=config.access_key,
        secret_key=config.secret_key,
        bucket=config.bucket,
        secure=config.secure,
        public_url=config.public_url,
    )
