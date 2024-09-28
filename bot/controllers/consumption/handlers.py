from io import BytesIO
from asyncio import sleep
from zipfile import ZipFile

import easyocr
from aiogram import (
    F,
    Router
)
from aiohttp import ClientSession
from aiogram.types import Message
from sqlalchemy.orm import selectinload
from aiogram.filters import (
    Command,
    CommandObject
)
from anyio.to_thread import run_sync
from anyio.from_thread import BlockingPortal
from aiogram.fsm.context import FSMContext

from bot.bl.meme import (
    MemeFilesProcess,
    process_single_meme
)
from bot.db.models import (
    Chat,
    Meme,
    MemeGroup
)
from bot.db.session import s
from bot.utils.query import fetch_entities_by_ids
from bot.controllers.consumption.state import ConsumeArchiveState

router = Router()


@router.message(F.photo)
async def consume_meme(message: Message, reader: easyocr.Reader) -> None:
    if not message.photo or not message.bot:
        return
    file = await message.bot.download(message.photo[-1].file_id)
    if not file:
        return
    chat = await s.session.get(
        Chat, message.chat.id,
        options=[selectinload(Chat.storages, Chat.memegroups)]
    )
    if not chat:
        return

    ocr, image_to_text = await run_sync(
        process_single_meme, file.read(), reader
    )
    image_to_text = f'{message.caption or ""} {image_to_text}'

    for storage in await chat.get_storages():
        forwarded = await message.bot.forward_message(
            storage.id, message.chat.id, message.message_id
        )
        meme = Meme(
            filename=message.photo[-1].file_id,
            file_id=message.photo[-1].file_id,
            size=message.photo[-1].file_size,
            chat_id=forwarded.chat.id,
            message_id=forwarded.message_id,
            ocr=ocr,
            image_to_text=image_to_text
        )
        meme.memegroups = await chat.get_memegroups()
        s.session.add(meme)


@router.message(Command('archive'))
async def archive_start_handler(
    message: Message, state: FSMContext, command: CommandObject
) -> None:
    if not message.bot or not message.text or not command.args:
        return

    await state.set_state(ConsumeArchiveState.storage)
    try:
        async with ClientSession() as session:
            archive = BytesIO(await (await session.get(command.args)).read())
    except Exception:
        await message.answer('Something went wrong')
        return
    await state.set_data(dict(archive=archive))
    await message.answer('Pass storages ids -- "1415125,1626126, ..."')


@router.message(ConsumeArchiveState.storage)
async def archive_storage_handler(message: Message, state: FSMContext) -> None:
    if not message.bot or not message.text:
        return
    ids = list(map(int, [id for id in message.text.split(',') if id]))

    try:
        await fetch_entities_by_ids(ids, Chat)
    except Exception:
        await message.answer('Wrong ids')
        return
    await state.set_state(ConsumeArchiveState.memegroups)
    await message.answer('Pass memegroup ids')
    data = await state.get_data()
    data['storages'] = ids
    await state.set_data(data)


@router.message(ConsumeArchiveState.memegroups)
async def archive_memegroups_handler(
    message: Message, state: FSMContext, reader: easyocr.Reader
) -> None:
    if not message.bot or not message.text:
        return
    ids = list(map(int, [id for id in message.text.split(',') if id]))

    try:
        memegroups = await fetch_entities_by_ids(ids, MemeGroup)
    except Exception:
        await message.answer('Wrong ids')
        return
    data = await state.get_data()
    archive = data['archive']
    storages = data['storages']
    await state.set_state(ConsumeArchiveState.waiting)

    with ZipFile(archive, 'r') as zf:
        images = [zf.read(name) for name in zf.namelist()]
        async with BlockingPortal() as portal:
            thread = MemeFilesProcess(
                files=images,
                reader=reader,
                bot=message.bot,
                storages=storages,
                memegroups=memegroups,
                portal=portal,
                session=s.session,
            )
            thread.start()
            result = await message.answer(f'Finished 0 / {len(zf.namelist())}')
            finished = 0
            while thread.is_alive():
                await sleep(30)
                if thread.files_processed_count != finished:
                    finished = thread.files_processed_count
                    await result.edit_text(
                        f'Finished {finished} / {len(zf.namelist())}'
                    )
    await state.clear()
