"""Murojaat yuborish holatlari."""

from aiogram.fsm.state import State, StatesGroup


class FeedbackStates(StatesGroup):
    waiting_description = State()
    waiting_confirmation = State()
