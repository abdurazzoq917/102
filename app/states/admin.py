"""Admin holatlari."""

from aiogram.fsm.state import State, StatesGroup


class AdminStates(StatesGroup):
    waiting_search = State()
