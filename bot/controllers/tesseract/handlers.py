import cv2
import numpy as np
import easyocr
from aiogram import Router
from aiogram.types import Message

router = Router()


@router.message()
async def image_to_str(message: Message, reader: easyocr.Reader) -> None:
    if not message.photo or not message.bot:
        return
    file = await message.bot.download(message.photo[-1].file_id)
    if not file:
        return

    photo = cv2.imdecode(
        np.fromstring(file.read(), dtype=np.uint8), cv2.IMREAD_COLOR  # type: ignore[call-overload]  # noqa: E501
    )

    test = ' '.join(
        reader.readtext(photo, paragraph=True, detail=0, text_threshold=0.85)
    )

    await message.answer(text=test)
