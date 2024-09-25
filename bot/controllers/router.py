from aiogram import Router

from bot.controllers.tesseract.handlers import router as tesseract_router

router = Router()
router.include_router(tesseract_router)
