"""The "Rename group" window. Its logic has no tests yet: only what it shows."""

import asyncio

import pytest
from helpers import (
    VaultBrowserScreen,
    messages,
    open_browser,
    open_new_group_window,
    press_together,
    text_of,
)
from textual import events
from textual.widgets import Input

from features.groups.presentation.rename_group_screen import RenameGroupScreen
from features.vault_browser.presentation.components.groups.group_tree import GroupTree


@pytest.fixture
def vault_with(kp, empty_vault):
    """A vault with these main groups, also with names that the app would not create."""

    def make(*names):
        for name in names:
            kp.add_group(kp.root_group, "x")._element.find("Name").text = name
        kp.save()
        return empty_vault

    return make


async def go_to_first_group(app, pilot) -> None:
    tree = app.screen.query_one(GroupTree)
    app.start_editing(tree)
    tree.index = 1
    await pilot.pause()


async def open_rename_window(app, pilot, new_name=None) -> None:
    await go_to_first_group(app, pilot)
    await pilot.press("r")
    await pilot.pause()
    assert isinstance(app.screen, RenameGroupScreen)
    if new_name is not None:
        app.screen.query_one("#name", Input).value = new_name
        await pilot.pause()


@pytest.mark.parametrize(
    ("names", "new_name", "hint"),
    [
        (["Mail"], None, ""),
        (["Mail"], "", ""),
        (["Mail"], "Work", " · ✓ available"),
        (["Mail"], "MAIL", " · ✓ available"),
        (["caf\u00e9"], "cafe\u0301", " · ✓ available"),
        ([" Mail "], None, ""),
        (["Mail", "Work"], "work", " · ✗ already used"),
        (["Mail", "mail"], "MAIL", " · ✗ already used"),
        (["A", "Mail "], "Mail", " · ✗ already used"),
        (["Mail"], "a\x07b", " · ✗ can't be used"),
        (["Mail"], "a\uffffb", " · ✗ can't be used"),
    ],
)
async def test_the_hint_says_if_the_name_can_be_used(vault_with, names, new_name, hint):
    async with open_browser(vault_with(*names)) as (app, pilot):
        await open_rename_window(app, pilot, new_name)
        assert text_of(app, "#name-hint") == hint


@pytest.mark.parametrize("name", ["ab\ncd", "ab\tcd"])
async def test_the_old_name_is_shown_in_one_line(vault_with, name):
    async with open_browser(vault_with(name)) as (app, pilot):
        await open_rename_window(app, pilot)
        assert text_of(app, "#old-name") == "before: ab cd"
        assert app.screen.query_one("#name", Input).value == "ab cd"


async def test_r_works_from_the_entries(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        assert app.focused is not None and app.focused.id == "entries"
        await pilot.press("r")
        await pilot.pause()
        assert isinstance(app.screen, RenameGroupScreen)


async def test_the_window_does_not_close_because_of_an_older_q(vault_with):
    async with open_browser(vault_with("Mail")) as (app, pilot):
        await go_to_first_group(app, pilot)
        await pilot.press("q", "r")
        await asyncio.sleep(0.7)
        assert not isinstance(app.screen, VaultBrowserScreen)
        assert app.vault_session is None  # `q` closed the vault first, like with `O`


async def test_a_fast_key_after_r_does_not_change_the_group(vault_with):
    async with open_browser(vault_with("A", "B")) as (app, pilot):
        await go_to_first_group(app, pilot)
        press_together(app, "r", "G")
        await asyncio.sleep(0.3)
        assert app.screen.query_one("#name", Input).value == "A"


async def test_the_hint_is_complete_in_a_narrow_terminal(vault_with):
    path = vault_with("Personal documents", "Work")
    async with open_browser(path) as (app, pilot):
        await pilot.resize_terminal(40, 24)
        await open_rename_window(app, pilot, "Work")
        hint = app.screen.query_one("#name-hint")
        assert hint.size.width == len(" · ✗ already used")


@pytest.mark.parametrize("key", ["r", "O"])
async def test_ctrl_l_locks_with_a_window_open(vault_with, key):
    async with open_browser(vault_with("Mail")) as (app, pilot):
        await go_to_first_group(app, pilot)
        await pilot.press(key)
        await pilot.pause()
        assert app.screen.is_modal
        await pilot.press("ctrl+l")
        await pilot.pause()
        assert app.vault_session is None
        assert not app.screen.is_modal


async def test_a_new_group_with_a_forbidden_character_does_not_close_the_app(
    empty_vault,
):
    async with open_browser(empty_vault) as (app, pilot):
        window = await open_new_group_window(app, pilot)
        window.query_one("#name").post_message(events.Paste("a\uffffb"))
        await pilot.pause()
        assert "can't be used" in text_of(app, "#name-hint")
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app) == ["The name has characters that can't be used."]
