from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class StoredFile:
    key: str
    size: int
    url: str


class StorageBackend(ABC):
    async def ensure_bucket(self) -> None:
        pass

    @abstractmethod
    async def upload(self, data: bytes, filename: str) -> StoredFile: ...

    @abstractmethod
    async def download(self, key: str) -> bytes: ...

    @abstractmethod
    async def delete(self, key: str) -> None: ...

    @abstractmethod
    async def get_url(self, key: str) -> str: ...
