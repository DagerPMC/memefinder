from aiogram.fsm.state import (
    State,
    StatesGroup
)


class ConsumeArchiveState(StatesGroup):
    storage = State()
    memegroups = State()
    waiting = State()
