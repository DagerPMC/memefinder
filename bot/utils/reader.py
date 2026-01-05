import logging

from easyocr import Reader

from bot.config import Config

log = logging.getLogger(__name__)


class ReaderML:
    reader: Reader = None


def init_reader() -> None:
    pass
    # log.info('Loading OCR model')
    # ReaderML.reader = Reader(Config.c.reader.languages)
    # log.info('OCR Model loaded')
