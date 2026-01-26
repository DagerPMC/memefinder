import logging
import time
import typing as t
import uuid
from threading import Thread

from anyio.from_thread import BlockingPortal
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import (
    Meme,
    MemeGroup
)
from bot.storage.base import StorageBackend
from bot.vision import get_vision_provider
from bot.vision.base import VisionError

log = logging.getLogger(__name__)


async def process_single_meme(image: bytes) -> tuple[str, str]:
    provider = get_vision_provider()
    result = await provider.analyze_image(image)
    return result.ocr, result.description


async def process_memes_batched(
    images: t.Iterable[bytes],
) -> list[tuple[str, str]]:
    provider = get_vision_provider()
    results = await provider.analyze_images_batch(list(images))
    return [(r.ocr, r.description) for r in results]


class MemeFilesProcess(Thread):
    files_processed_count = 0

    def __init__(
        self,
        files: t.Sequence[bytes],
        memegroups: t.Sequence[MemeGroup],
        storage: StorageBackend,
        portal: BlockingPortal,
        session: AsyncSession,
    ):
        Thread.__init__(self)
        self.files = files
        self.memegroups = memegroups
        self.storage = storage
        self.portal = portal
        self.session = session

    def run(self) -> None:
        i = 0
        batch_size = 5
        while i < len(self.files):
            files = self.files[i:i + batch_size]

            max_retries = 3
            files_data = None
            for attempt in range(max_retries):
                try:
                    files_data = self.portal.call(process_memes_batched, files)
                    break
                except VisionError:
                    if attempt == max_retries - 1:
                        log.exception(f'Vision processing failed after {max_retries} attempts, skipping batch')
                    else:
                        log.warning(f'Vision processing attempt {attempt + 1} failed, retrying...')

            if files_data is None:
                i += batch_size
                continue

            for file_bytes, (ocr, image_to_text) in zip(files, files_data):
                try:
                    stored = self.portal.call(
                        self.storage.upload,
                        file_bytes,
                        f"batch_{uuid.uuid4().hex}.jpg"
                    )
                except Exception:
                    log.exception('Error during upload to storage')
                    continue

                meme = Meme(
                    filename=stored.key,
                    size=stored.size,
                    file_id=None,
                    chat_id=None,
                    message_id=None,
                    storage_key=stored.key,
                    storage_url=stored.url,
                    ocr=ocr,
                    image_to_text=image_to_text,
                )
                meme.memegroups = list(self.memegroups)
                self.session.add(meme)

            self.files_processed_count += batch_size
            i += batch_size

            if i < len(self.files):
                log.info('Waiting 60 seconds before next batch...')
                time.sleep(60)
