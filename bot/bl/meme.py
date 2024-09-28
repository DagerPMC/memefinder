from functools import partial
from threading import Thread
from typing import BinaryIO

import cv2
from PIL import Image
from anyio.to_thread import run_sync
from easyocr import Reader
from transformers import pipeline

from bot.db.models import Chat, MemeGroup, Meme


pipe = pipeline(
    "image-to-text", model="microsoft/git-large-coco", device="cuda:0"
)


def process_single_meme(
    image: BinaryIO, reader: Reader
) -> tuple[str, str]:
    photo = cv2.imdecode(
        np.fromstring(file.read(), dtype=np.uint8), cv2.IMREAD_COLOR  # type: ignore[call-overload]  # noqa: E501
    )

    ocr = ' '.join(
        reader.readtext(photo, paragraph=True, detail=0, text_threshold=0.85)
    )
    image_to_text = pipe(Image.open(image))[0]["generated_text"]

    return ocr, image_to_text


class MemeFilesProcess(Thread):
    files_processed_count = 0

    def __init__(self, *files: BinaryIO):
        Thread.__init__(self)
        self.files = files

        # ...

    def run(self):
        for file in self.files:
            self.files_processed_count += 1
