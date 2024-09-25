import typing as t
import asyncio
import logging

import easyocr
from aiogram import (
    Bot,
    Dispatcher
)
from aiohttp import web
from aiogram.types import TelegramObject
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application
)

from bot.config import (
    Config,
    UpdateStrategy
)
from bot.utils.setup import init_config
from bot.controllers.router import router

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = web.Application()


log.info('Loading OCR model')
reader = easyocr.Reader(['uk', 'en', 'ru'])
log.info('OCR Model loaded')


async def on_startup(dispatcher: Dispatcher, bot: Bot) -> None:
    await bot.delete_webhook(drop_pending_updates=True)
    # if Config.c.updates_strategy is UpdateStrategy.webhook:
    #     await bot.set_webhook(f'https://{Config.c.host_url}/webhook/main')


dp = Dispatcher()
dp.startup.register(on_startup)


@dp.update.outer_middleware
async def reader_middleware(
    handler: t.Callable,
    event: TelegramObject,
    data: dict
) -> t.Any:
    data['reader'] = reader
    return await handler(event, data)


def main() -> None:
    session = AiohttpSession()
    bot = Bot(
        token=Config.c.token,
        session=session,
        default=DefaultBotProperties(parse_mode='HTML')
    )

    dp.include_router(router)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    if Config.c.updates_strategy is UpdateStrategy.webhook:
        SimpleRequestHandler(dispatcher=dp, bot=bot).register(
            app, path='/webhook/main'
        )
        setup_application(app, dp, bot=bot)
        web.run_app(app, host='0.0.0.0', port=8080)
    elif Config.c.updates_strategy is UpdateStrategy.polling:
        loop.run_until_complete(dp.start_polling(bot))


if __name__ == '__main__':
    init_config()
    main()
