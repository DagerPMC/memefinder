from functools import partial

import cv2
import numpy as np
import easyocr
from PIL import Image
from aiogram import (
    F,
    Router
)
from transformers import pipeline
from aiogram.types import Message
from sqlalchemy.orm import selectinload
from anyio.to_thread import run_sync

from bot.db.models import (
    Chat,
    Meme
)
from bot.db.session import s

router = Router()

pipe = pipeline(
    "image-to-text", model="microsoft/git-large-coco", device="cuda:0"
)


@router.message(F.photo)
async def consume_meme(message: Message, reader: easyocr.Reader) -> None:
    if not message.photo or not message.bot:
        return
    file = await message.bot.download(message.photo[-1].file_id)
    if not file:
        return
    chat = await s.session.get(
        Chat, message.chat.id,
        options=[selectinload(Chat.storages, Chat.memegroups)]
    )
    if not chat:
        return

    photo = cv2.imdecode(
        np.fromstring(file.read(), dtype=np.uint8), cv2.IMREAD_COLOR  # type: ignore[call-overload]  # noqa: E501
    )

    ocr = ' '.join(await run_sync(
        partial(
            reader.readtext, photo,
            paragraph=True, detail=0, text_threshold=0.85
        )
    ))
    image_to_text = (message.caption or '') + (
        await run_sync(pipe, Image.open(file))
    )[0]["generated_text"]

    for storage in await chat.get_storages():
        forwarded = await message.bot.forward_message(
            storage.id, message.chat.id, message.message_id
        )
        meme = Meme(
            filename=message.photo[-1].file_id,
            file_id=message.photo[-1].file_id,
            size=message.photo[-1].file_size,
            chat_id=forwarded.chat.id,
            message_id=forwarded.message_id,
            ocr=ocr,
            image_to_text=image_to_text
        )
        meme.memegroups = await chat.get_memegroups()
        s.session.add(meme)
