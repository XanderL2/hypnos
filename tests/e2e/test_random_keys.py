"""Monkey testing: random keys must never close the app or block the keyboard."""

import random

import pytest
from helpers import footer_mode, unlock, wait

# No keys that quit, and no `tab`: it has its own test in test_keyboard.py
KEYS = [
    "j",
    "k",
    "g",
    "G",
    "slash",
    "colon",
    "n",
    "N",
    "q",
    "question_mark",
    "o",
    "i",
    "y",
    "Y",
    "v",
    "V",
    "d",
    "O",
    "a",
    "w",
    "x",
    "r",
    "h",
    "l",
    "1",
    "space",
    "enter",
    "enter",
    "enter",
    "escape",
    "escape",
    "ctrl+l",
    "ctrl+g",
    "backspace",
    "up",
    "down",
    "left",
    "right",
]


@pytest.mark.parametrize("seed", range(6))
async def test_random_keys_never_break_the_app(app, empty_vault, seed):
    choose = random.Random(seed).choice
    async with app.run_test(size=(140, 45)) as pilot:
        if seed % 2:
            await unlock(pilot, empty_vault)
        for _ in range(50):
            await pilot.press(choose(KEYS))
            assert len(app.screen_stack) >= 2

        await pilot.press("escape", "escape", "escape")
        await wait(pilot)
        if len(app.screen_stack) == 2:
            assert footer_mode(app) == "NORMAL"

        await pilot.press("question_mark", "escape")  # the keyboard still answers
        assert app.is_running
