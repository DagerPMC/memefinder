import cv2
import numpy as np
import easyocr
from aiogram import Router
from aiogram.types import Message
from transformers import pipeline
from PIL import Image

router = Router()

pipe = pipeline("image-to-text", model="microsoft/git-large-coco", device="cuda:0")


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

    test = 'OCR: ' + ' '.join(
        reader.readtext(photo, paragraph=True, detail=0, text_threshold=0.85)
    )
    test += f'\nImage to text: {pipe(Image.open(file))[0]["generated_text"]}'

    await message.answer(text=test)
