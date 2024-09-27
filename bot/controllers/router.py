from aiogram import Router

from bot.controllers.search.handlers import router as search_router
from bot.controllers.consumption.handlers import router as consumption_router

router = Router()
router.include_router(consumption_router)
router.include_router(search_router)
