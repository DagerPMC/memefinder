import typing as t

from aiogram.types import TelegramObject

from bot.utils.reader import ReaderML


async def reader_middleware(
    handler: t.Callable[[
        TelegramObject, dict[str, t.Any]], t.Awaitable[t.Any]
    ],
    event: TelegramObject,
    data: dict[str, t.Any]
) -> None:
    data['reader'] = ReaderML.reader
    await handler(event, data)
