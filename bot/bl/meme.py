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

log = logging.getLogger(__name__)


async def process_single_meme(image: bytes) -> tuple[str, str]:
    provider = get_vision_provider()
    result = await provider.analyze_image(image)
    return result.ocr, result.description


async def process_memes_batched(
    images: t.Iterable[bytes],
) -> list[tuple[str, str] | None]:
    provider = get_vision_provider()
    results = await provider.analyze_images_batch(list(images))
    output = []
    for idx, r in enumerate(results):
        if isinstance(r, Exception):
            log.error(f'Failed to process image {idx}: {r}')
            output.append(None)
        else:
            output.append((r.ocr, r.description))
    return output


class MemeFilesProcess(Thread):
    files_processed_count = 0

    def __init__(
        self,
        files: t.Sequence[bytes],
        filenames: t.Sequence[str],
        memegroups: t.Sequence[MemeGroup],
        storage: StorageBackend,
        portal: BlockingPortal,
        session: AsyncSession,
    ):
        Thread.__init__(self)
        self.files = files
        self.filenames = filenames
        self.memegroups = memegroups
        self.storage = storage
        self.portal = portal
        self.session = session

    def run(self) -> None:
        i = 0
        batch_size = 10
        while i < len(self.files):
            files = self.files[i:i + batch_size]
            filenames = self.filenames[i:i + batch_size]
            files_data = self.portal.call(process_memes_batched, files)

            for file_bytes, filename, data in zip(files, filenames, files_data):
                if data is None:
                    log.warning(f'Skipping failed image: {filename}')
                    continue

                ocr, image_to_text = data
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
                log.info('Waiting 30 seconds before next batch...')
                time.sleep(30)
