import asyncio
import logging

from aiogram import (
    Bot,
    Dispatcher
)
from aiohttp import web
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
from bot.db.session import init_session
from bot.storage import init_storage, get_storage
from bot.vision import init_vision
from bot.utils.setup import init_config
from bot.middlewares.user import user_middleware
from bot.controllers.router import router
from bot.middlewares.session import session_middleware

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = web.Application()


async def on_startup(dispatcher: Dispatcher, bot: Bot) -> None:
    await bot.delete_webhook(drop_pending_updates=False)
    await get_storage().ensure_bucket()
    # if Config.c.updates_strategy is UpdateStrategy.webhook:
    #     await bot.set_webhook(f'https://{Config.c.host_url}/webhook/main')


def main() -> None:
    session = AiohttpSession()
    bot = Bot(
        token=Config.c.token,
        session=session,
        default=DefaultBotProperties(parse_mode='HTML')
    )

    dp = Dispatcher()
    dp.startup.register(on_startup)
    dp.update.outer_middleware(session_middleware)
    dp.update.outer_middleware(user_middleware)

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
        asyncio.run(dp.start_polling(bot))


if __name__ == '__main__':
    init_config()
    init_vision(Config.c.vision)
    init_session()
    init_storage(Config.c.storage)
    main()
