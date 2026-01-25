import uuid
from io import BytesIO
from datetime import timedelta

from miniopy_async import Minio

from bot.storage.base import StorageBackend, StoredFile


class S3Storage(StorageBackend):
    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = True,
        public_url: str | None = None,
    ):
        self.client = Minio(endpoint, access_key, secret_key, secure=secure)
        self.bucket = bucket
        self.public_url = public_url

    async def ensure_bucket(self) -> None:
        if not await self.client.bucket_exists(self.bucket):
            await self.client.make_bucket(self.bucket)

    def _generate_key(self, filename: str) -> str:
        ext = filename.rsplit('.', 1)[-1] if '.' in filename else 'jpg'
        return f"{uuid.uuid4().hex}.{ext}"

    async def upload(self, data: bytes, filename: str) -> StoredFile:
        key = self._generate_key(filename)
        await self.client.put_object(
            self.bucket, key, BytesIO(data), len(data),
            content_type="image/jpeg"
        )
        url = await self.get_url(key)
        return StoredFile(key=key, size=len(data), url=url)

    async def download(self, key: str) -> bytes:
        response = await self.client.get_object(self.bucket, key)
        return await response.read()

    async def get_url(self, key: str) -> str:
        if self.public_url:
            return f"{self.public_url.rstrip('/')}/{key}"
        return await self.client.presigned_get_object(
            self.bucket, key, expires=timedelta(days=7)
        )

    async def delete(self, key: str) -> None:
        await self.client.remove_object(self.bucket, key)
