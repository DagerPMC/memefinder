import easyocr
from aiogram import (
    F,
    Router
)
from aiogram.types import Message
from sqlalchemy.orm import selectinload
from anyio.to_thread import run_sync

from bot.bl.meme import process_single_meme
from bot.db.models import (
    Chat,
    Meme
)
from bot.db.session import s

router = Router()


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

    ocr, image_to_text = await run_sync(process_single_meme, file, reader)
    image_to_text = f'{message.caption or ""} {image_to_text}'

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
