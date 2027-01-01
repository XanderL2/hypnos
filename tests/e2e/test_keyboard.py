"""Modes, shortcuts and the prompt."""

import pytest
from helpers import (
    PASSWORD_BOX,
    footer_mode,
    is_on_unlock_screen,
    messages,
    open_browser,
    press_button,
    prompt_is_open,
    unlock,
    wait,
    wait_until,
    write,
)

from features.help import HelpScreen
from features.vault_browser import VaultBrowserScreen
from main import HypnosApp


async def test_shortcuts_are_text_while_typing(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press(*"jkqGgnNdd", "question_mark", "colon", "slash")
        assert app.screen.query_one(PASSWORD_BOX).value == "jkqGgnNdd?:/"
        assert is_on_unlock_screen(app)


async def test_letters_do_not_write_in_normal_mode(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", *"xzx")
        assert app.screen.query_one(PASSWORD_BOX).value == ""


async def test_help_opens_once_and_its_filter_hides_the_other_shortcuts(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "question_mark", "question_mark")
        await wait(pilot)
        assert len([s for s in app.screen_stack if isinstance(s, HelpScreen)]) == 1

        await pilot.press("slash", *"LOCK")
        rows = [row.name for row in app.screen.query(".shortcut") if row.display]
        assert rows == ["^l lock vault"]

        await pilot.press("escape", "q")
        await wait(pilot, 0.7)
        assert is_on_unlock_screen(app)


async def test_search_jumps_to_the_first_match(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "slash", *"vault", "enter")
        assert app.focused.id == "vault"


async def test_the_first_screen_can_not_be_closed_with_q(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "q")
        await wait(pilot, 0.7)
        assert is_on_unlock_screen(app)


@pytest.mark.parametrize("key", ["backspace", "ctrl+u"])
async def test_keys_do_not_delete_text_in_normal_mode(app, key):
    async with app.run_test(size=(140, 45)) as pilot:
        await write(pilot, "#vault", "~/test.kdbx")
        await pilot.press("escape", key)
        assert app.screen.query_one("#vault").value == "~/test.kdbx"


async def test_leaving_the_prompt_with_tab_closes_it(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "colon", "tab", "escape")
        await wait(pilot)
        assert not prompt_is_open(app)


async def test_footer_says_if_you_can_type_after_locking(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, empty_vault)
        await pilot.press("enter", "ctrl+l")
        await wait(pilot)
        assert footer_mode(app) == "INSIDE"
        await pilot.press("x", "escape", "x")
        assert app.screen.query_one(PASSWORD_BOX).value == "x"
        assert footer_mode(app) == "NORMAL"


async def test_locking_from_the_prompt_forgets_the_prompt(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, empty_vault)
        await pilot.press("escape", "colon", "ctrl+l")
        await wait(pilot)
        await pilot.press("enter")
        await wait(pilot)
        assert app.is_typing()
        assert footer_mode(app) == "INSIDE"


async def test_q_then_escape_closes_only_the_help(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, empty_vault)
        await pilot.press("escape", "question_mark")
        await wait(pilot)
        await pilot.press("q", "escape")
        await wait(pilot, 0.8)
        assert isinstance(app.screen, VaultBrowserScreen)


async def test_q_is_not_lost_when_another_shortcut_follows(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "question_mark")
        await wait(pilot)
        await pilot.press("q", "G")
        await wait(pilot, 0.8)
        assert is_on_unlock_screen(app)


async def test_ctrl_l_does_not_break_the_new_vault_screen(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await press_button(pilot, "#new-vault")
        await pilot.press("ctrl+l")
        await wait(pilot)
        assert app.is_running
        assert messages(app) == ["Lock: not available here."]


async def test_keys_without_a_shortcut_do_nothing(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("a", "n", "N", "ctrl+g")
        await pilot.pause()
        assert messages(app) == []


async def test_q_waits_a_moment_for_another_key(empty_vault, monkeypatch):
    """With the real clock."""
    monkeypatch.setattr(HypnosApp, "SEQUENCE_TIMEOUT", 0.3)
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("q")
        await wait_until(lambda: app.vault_session is None)
        assert app.vault_session is None
