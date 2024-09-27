from aiogram import Router
from sqlalchemy import select
from aiogram.types import (
    InlineQuery,
    InlineQueryResultPhoto
)
from sqlalchemy.orm import joinedload
from aiogram.exceptions import TelegramBadRequest

from bot.db.models import (
    Chat,
    Meme
)
from bot.db.session import s

router = Router()


@router.inline_query()
async def handle_inline_query_search(query: InlineQuery) -> None:
    if not query.bot:
        return
    memes = list((await s.session.scalars(
        select(Meme)
        .limit(50)
        .offset(int(query.offset or 0))
        # .distinct(Meme.ocr.op('||')(' ').op('||')(Meme.image_to_text))
        .distinct(Meme.ocr)
        .where(
            Meme.ocr
            .op('||')(' ')
            .op('||')(Meme.image_to_text)
            .op('<->>')(query.query)
            .op('<')(0.6)
        )
        .options(joinedload(Meme.storage).selectinload(Chat.storages))
    )).all())

    offset = None if len(memes) < 50 else str(50 + int(query.offset or 0))
    try:
        await query.answer(
            results=[
                InlineQueryResultPhoto(
                    id=str(hash(meme.id)),
                    title=f'{meme.ocr} {meme.image_to_text}',
                    description=f'{meme.ocr} {meme.image_to_text}',
                    photo_url=str(meme.file_id),
                    thumbnail_url=str(meme.file_id),
                    photo_width=300,
                    photo_height=300,
                )
                for meme in memes
            ],
            is_personal=True,
            next_offset=offset,
        )
    except TelegramBadRequest:
        for meme in memes.copy():
            storage = await meme.get_storage()
            try:
                msg = await query.bot.forward_message(
                    storage.id, storage.id, meme.message_id
                )
            except TelegramBadRequest:
                memes.remove(meme)
                await s.session.delete(meme)
            else:
                if msg.photo:
                    meme.file_id = msg.photo[-1].file_id
                else:
                    memes.remove(meme)
                    await s.session.delete(meme)
                await query.bot.delete_message(msg.chat.id, msg.message_id)
    await query.answer(
        results=[
            InlineQueryResultPhoto(
                id=str(hash(meme.id)),
                title=f'{meme.ocr} {meme.image_to_text}',
                description=f'{meme.ocr} {meme.image_to_text}',
                photo_url=str(meme.file_id),
                thumbnail_url=str(meme.file_id),
                photo_width=300,
                photo_height=300,
            )
            for meme in memes
        ],
        is_personal=True,
        next_offset=offset,
    )
