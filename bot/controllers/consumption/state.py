from aiogram.fsm.state import (
    State,
    StatesGroup
)


class ConsumeArchiveState(StatesGroup):
    memegroups = State()
    waiting = State()
