import html
import logging
import time
import typing as t
from io import BytesIO
from threading import Thread

import cv2
import numpy as np
from PIL import Image
import torch
from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from easyocr import Reader
from transformers import pipeline
from aiogram.types import (
    InputMediaPhoto,
    BufferedInputFile
)
from anyio.from_thread import BlockingPortal
from sqlalchemy.ext.asyncio import AsyncSession

from bot.utils.tg import TG_CAPTION_LENGTH_LIMIT
from bot.db.models import (
    Meme,
    MemeGroup
)
from diffusers import ZImagePipeline

# 1. Load the pipeline
# Use bfloat16 for optimal performance on supported GPUs
pipe = ZImagePipeline.from_pretrained(
    "Tongyi-MAI/Z-Image-Turbo",
    torch_dtype=torch.bfloat16,
    low_cpu_mem_usage=False,
)
pipe.to("cuda")
log = logging.getLogger(__name__)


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


def process_memes_batched(
    images: t.Iterable[bytes], reader: Reader
) -> list[tuple[str, str]]:
    photos = [
        cv2.imdecode(
            np.fromstring(image, dtype=np.uint8), cv2.IMREAD_COLOR  # type: ignore[call-overload]  # noqa: E501
        )
        for image in images
    ]

    ocr = [
        ' '.join(reader.readtext(photo, detail=False))
        for photo in photos
    ]
    image_to_text = [
        res[0]["generated_text"]
        for res in
        pipe([Image.open(BytesIO(image)) for image in images], batch_size=4)
    ]

    return list(zip(ocr, image_to_text))


class MemeFilesProcess(Thread):
    files_processed_count = 0

    def __init__(
        self,
        files: t.Sequence[bytes],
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
        i = 0
        batch_size = 10
        while i < len(self.files):
            start = time.perf_counter()
            files = self.files[i:i + batch_size]
            files_data = process_memes_batched(files, reader=self.reader)

            for storage in self.storages:
                # Waiting 20 sec for each sending cause of tg limit
                sent = None
                while sent is None:
                    try:
                        sent = self.portal.call(  # type: ignore[call-arg]
                            self.bot.send_media_group,  # type: ignore[arg-type]
                            storage,
                            [
                                InputMediaPhoto(
                                    media=BufferedInputFile(file, filename='smth.jpeg'),  # noqa: E501
                                    caption=html.escape(f'{data[0]} ||| {data[1]}'[:TG_CAPTION_LENGTH_LIMIT])  # noqa: E501
                                )
                                for file, data in zip(files, files_data)
                            ],
                        )
                    except TelegramAPIError:
                        log.exception('Error during saving to storage')
                        time.sleep(30)
                time.sleep(max(0, (45 - (time.perf_counter() - start))))
                for message, data in zip(sent, files_data):
                    if not message.photo:
                        continue
                    ocr, image_to_text = data
                    meme = Meme(
                        filename=message.photo[-1].file_id,
                        file_id=message.photo[-1].file_id,
                        size=message.photo[-1].file_size,
                        chat_id=message.chat.id,
                        message_id=message.message_id,
                        ocr=ocr,
                        image_to_text=image_to_text
                    )
                    meme.memegroups = list(self.memegroups)
                    self.session.add(meme)
            self.files_processed_count += batch_size
            i += batch_size
