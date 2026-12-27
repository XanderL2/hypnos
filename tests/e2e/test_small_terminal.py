"""The app in small terminals. 80x24 is the usual size when you open one."""

import pytest
from helpers import press_button, unlock, wait

USUAL_SIZE = (80, 24)


@pytest.mark.parametrize("size", [(1, 1), (20, 5), USUAL_SIZE])
async def test_every_screen_opens_in_a_small_terminal(app, empty_vault, size):
    async with app.run_test(size=size) as pilot:
        await pilot.press("escape", "question_mark")
        await wait(pilot)
        await pilot.press("q")
        await wait(pilot, 0.7)
        await press_button(pilot, "#choose")
        await press_button(pilot, "#cancel")
        await press_button(pilot, "#new-vault")
        await press_button(pilot, "#cancel")
        await unlock(pilot, empty_vault)
        assert app.vault_session is not None


@pytest.mark.parametrize("button", ["#create", "#cancel"])
async def test_focused_buttons_of_the_new_vault_form_are_visible(app, button):
    async with app.run_test(size=USUAL_SIZE) as pilot:
        await press_button(pilot, "#new-vault")
        await pilot.press("escape")
        app.screen.query_one(button).focus()
        await wait(pilot, 0.5)
        assert app.screen.region.contains_region(app.focused.region)


async def test_focused_recent_vaults_are_visible(app, empty_vault):
    async with app.run_test(size=USUAL_SIZE) as pilot:
        await unlock(pilot, empty_vault)
        await pilot.press("ctrl+l")
        await wait(pilot)
        await pilot.press("escape", "G")
        await wait(pilot, 0.5)
        assert app.focused.id == "recent"
        assert app.screen.region.contains_region(app.focused.region)


async def test_all_the_help_is_visible(app):
    async with app.run_test(size=USUAL_SIZE) as pilot:
        await pilot.press("escape", "question_mark")
        await wait(pilot)
        hidden = [
            row.name
            for row in app.screen.query(".shortcut")
            if not app.screen.region.contains_region(row.region)
        ]
        assert hidden == []
