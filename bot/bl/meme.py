import time
import typing as t
from io import BytesIO
from threading import Thread

import cv2
import numpy as np
from PIL import Image
from aiogram import Bot
from easyocr import Reader
from transformers import pipeline
from aiogram.types import BufferedInputFile
from anyio.from_thread import BlockingPortal
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import (
    Meme,
    MemeGroup
)

pipe = pipeline(
    "image-to-text", model="microsoft/git-large-coco", device="cuda:0"
)


def process_single_meme(
    image: bytes, reader: Reader
) -> tuple[str, str]:
    photo = cv2.imdecode(
        np.fromstring(image, dtype=np.uint8), cv2.IMREAD_COLOR  # type: ignore[call-overload]  # noqa: E501
    )

    ocr = ' '.join(
        reader.readtext(photo, paragraph=True, detail=0, text_threshold=0.55)
    )
    image_to_text = pipe(Image.open(BytesIO(image)))[0]["generated_text"]

    return ocr, image_to_text


class MemeFilesProcess(Thread):
    files_processed_count = 0

    def __init__(
        self,
        files: t.Iterable[bytes],
        reader: Reader,
        storages: t.Sequence[int],
        memegroups: t.Sequence[MemeGroup],
        bot: Bot,
        portal: BlockingPortal,
        session: AsyncSession,
    ):
        Thread.__init__(self)
        self.files = files
        self.reader = reader
        self.storages = storages
        self.memegroups = memegroups
        self.bot = bot
        self.portal = portal
        self.session = session

    def run(self) -> None:
        for file in self.files:
            ocr, image_to_text = process_single_meme(
                file, reader=self.reader
            )
            for storage in self.storages:
                # TG limits: 20 messages/minute per chat, so waiting 3.1 second
                start = time.perf_counter()
                sent = self.portal.call(
                    self.bot.send_photo,
                    storage,
                    BufferedInputFile(file, filename='smth.jpeg'),
                )
                time.sleep(min(3.5 - (time.perf_counter() - start), 0))
                if not sent.photo:
                    continue
                meme = Meme(
                    filename=sent.photo[-1].file_id,
                    file_id=sent.photo[-1].file_id,
                    size=sent.photo[-1].file_size,
                    chat_id=sent.chat.id,
                    message_id=sent.message_id,
                    ocr=ocr,
                    image_to_text=image_to_text
                )
                meme.memegroups = list(self.memegroups)
                self.session.add(meme)
            self.files_processed_count += 1
