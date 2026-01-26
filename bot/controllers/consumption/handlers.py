import uuid
from io import BytesIO
from asyncio import sleep
from zipfile import ZipFile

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
from anyio.from_thread import BlockingPortal
from aiogram.fsm.context import FSMContext

from bot.bl.meme import (
    MemeFilesProcess,
    process_single_meme
)
from bot.db.models import (
    Chat,
    Meme,
    MemeGroup,
)
from bot.db.models.memegroup import MemeGroup2Chat
from bot.db.session import s
from bot.storage import get_storage
from bot.utils.query import fetch_entities_by_ids
from bot.controllers.consumption.state import ConsumeArchiveState

router = Router()


@router.channel_post(F.photo)
@router.message(F.photo)
async def consume_meme(message: Message) -> None:
    if not message.photo or not message.bot:
        return
    file = await message.bot.download(message.photo[-1].file_id)
    if not file:
        return
    file_data = file.read()

    chat = await s.session.get(
        Chat, message.chat.id,
        options=[selectinload(Chat.memegroups)]
    )
    if not chat:
        chat = Chat(id=message.chat.id)
        s.session.add(chat)
        await s.session.flush()

    memegroups = await chat.get_memegroups()
    if not memegroups:
        default_group = MemeGroup(name=f"chat_{message.chat.id}")
        s.session.add(default_group)
        await s.session.flush()
        s.session.add(MemeGroup2Chat(memegroup_id=default_group.id, chat=chat.id))
        memegroups = [default_group]

    ocr, image_to_text = await process_single_meme(file_data)
    image_to_text = f'{message.caption or ""} {image_to_text}'
    storage = get_storage()
    stored = await storage.upload(file_data, f"{uuid.uuid4().hex}.jpg")

    meme = Meme(
        filename=stored.key,
        size=stored.size,
        file_id=message.photo[-1].file_id,
        chat_id=message.chat.id,
        message_id=message.message_id,
        storage_key=stored.key,
        storage_url=stored.url,
        ocr=ocr,
        image_to_text=image_to_text,
    )
    meme.memegroups = memegroups
    s.session.add(meme)


@router.message(Command('archive'))
async def archive_start_handler(
    message: Message, state: FSMContext, command: CommandObject
) -> None:
    if not message.bot or not message.text or not command.args:
        return

    await state.set_state(ConsumeArchiveState.memegroups)
    try:
        async with ClientSession() as session:
            archive = BytesIO(await (await session.get(command.args)).read())
    except Exception:
        await message.answer('Something went wrong')
        return
    await state.set_data(dict(archive=archive))
    await message.answer('Pass memegroup ids -- "1,2,3, ..."')


@router.message(ConsumeArchiveState.memegroups)
async def archive_memegroups_handler(
    message: Message, state: FSMContext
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
    await state.set_state(ConsumeArchiveState.waiting)

    with ZipFile(archive, 'r') as zf:
        filenames = zf.namelist()
        images = [zf.read(name) for name in filenames]
        async with BlockingPortal() as portal:
            thread = MemeFilesProcess(
                files=images,
                filenames=filenames,
                memegroups=memegroups,
                storage=get_storage(),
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
