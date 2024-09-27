from aiogram import Router
from sqlalchemy import select
from aiogram.types import (
    InlineQuery,
    InlineQueryResultPhoto
)

from bot.db.models import Meme
from bot.db.session import s

router = Router()


@router.inline_query()
async def handle_inline_query_search(query: InlineQuery) -> None:
    memes = (await s.session.scalars(
        select(Meme)
        .limit(50)
        .offset(int(query.offset or 0))
        .distinct(Meme.ocr.op('||')(' ').op('||')(Meme.image_to_text))
        .where(
            Meme.ocr
            .op('||')(' ')
            .op('||')(Meme.image_to_text)
            .op('<->>')(query.query)
            .op('<')(0.6)
        )
    )).all()

    offset = None if len(memes) < 50 else str(50 + int(query.offset or 0))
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
