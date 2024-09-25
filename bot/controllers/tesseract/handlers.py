from aiogram import Router
from aiogram.types import Message, BufferedInputFile
from pytesseract import pytesseract, Output
import cv2
import numpy as np

router = Router()


@router.message()
async def image_to_str(message: Message) -> None:
    if not message.photo:
        return
    file = await message.bot.download(message.photo[-1])
    config = '--psm 1'
    photo = cv2.imdecode(np.fromstring(file.read(), dtype=np.uint8), cv2.IMREAD_COLOR)
    # photo = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
    # photo = cv2.GaussianBlur(photo, (3,3), 0)
    # photo = cv2.threshold(photo, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    # kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
    # photo = cv2.morphologyEx(photo, cv2.MORPH_OPEN, kernel, iterations=1)
    # photo = 255 - photo

    await message.answer_photo(BufferedInputFile(cv2.imencode('.png', photo)[1].tobytes(), filename='test'))
    test = pytesseract.image_to_string(photo, config=config)
    await message.answer(text=test)
