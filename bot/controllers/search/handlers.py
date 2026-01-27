from aiogram import Router
from sqlalchemy import select, asc
from aiogram.types import (
    InlineQuery,
    InlineQueryResultPhoto
)

from bot.db.models import Meme
from bot.db.session import s
from bot.storage import get_storage

router = Router()

MIN_QUERY_LENGTH = 3
MAX_QUERY_LENGTH = 100
DISTANCE_THRESHOLD = 0.4
RESULTS_PER_PAGE = 25


@router.inline_query()
async def handle_inline_query_search(query: InlineQuery) -> None:
    if not query.bot:
        return

    search_query = query.query.strip()

    # Validate minimum length - trigrams need at least 3 chars
    if len(search_query) < MIN_QUERY_LENGTH:
        await query.answer(results=[], is_personal=True, cache_time=30)
        return

    if len(search_query) > MAX_QUERY_LENGTH:
        search_query = search_query[:MAX_QUERY_LENGTH]

    # Match the index expression: (ocr || ' ' || image_to_text)
    combined_text = Meme.ocr + ' ' + Meme.image_to_text

    # Calculate distance once with label to avoid duplicate computation
    distance = combined_text.op('<->>')(search_query)

    stmt = (
        select(Meme, distance.label('dist'))
        .where(distance < DISTANCE_THRESHOLD)
        .order_by(asc('dist'))
        .limit(RESULTS_PER_PAGE)
        .offset(int(query.offset or 0))
    )

    result = await s.session.execute(stmt)
    rows = result.all()

    offset = None if len(rows) < RESULTS_PER_PAGE else str(
        RESULTS_PER_PAGE + int(query.offset or 0)
    )

    storage = get_storage()
    results = []
    for meme, dist in rows:
        url = meme.file_id or await storage.get_url(meme.storage_key)
        if url:
            results.append(InlineQueryResultPhoto(
                id=str(hash(meme.id)),
                title=f'{meme.ocr} {meme.image_to_text}',
                description=f'{meme.ocr} {meme.image_to_text}',
                photo_url=url,
                thumbnail_url=url,
                photo_width=300,
                photo_height=300,
            ))

    await query.answer(results=results, is_personal=True, next_offset=offset)
