"""The "Rename group" window: what it shows, and what it saves."""

import asyncio
from unittest.mock import Mock

import pytest
from helpers import (
    VaultBrowserScreen,
    entry_titles,
    messages,
    names,
    nothing_can_be_saved,
    open_browser,
    open_new_group_window,
    press_together,
    read_file,
    root_of,
    row_titles,
    session_of,
    text_of,
    wait_until,
)
from pykeepass import PyKeePass
from textual import events
from textual.widgets import Input, ListView

from features.groups import GroupOperations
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
        await wait_until(lambda: app.vault_session is None)
        await asyncio.sleep(0.2)
        assert not isinstance(app.screen, VaultBrowserScreen)
        assert app.vault_session is None  # `q` closed the vault first, like with `O`


async def test_a_fast_key_after_r_does_not_change_the_group(vault_with):
    async with open_browser(vault_with("A", "B")) as (app, pilot):
        await go_to_first_group(app, pilot)
        press_together(app, "r", "G")
        await wait_until(lambda: app.screen.query("#name"))
        name = app.screen.query_one("#name", Input)
        await wait_until(lambda: name.value != "A")
        assert name.value == "AG"  # not "B"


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


# ── Save ──────────────────────────────────────────


def names_in_memory(app) -> list[str]:
    """The groups of `kp`: what the next save would write."""
    return names(GroupOperations.get_root_group(session_of(app).kp).sub_groups)


async def rename(app, pilot, new_name) -> None:
    await open_rename_window(app, pilot, new_name)
    await pilot.press("enter")
    await pilot.pause()


async def test_the_new_name_is_in_the_list_and_in_the_file(vault_path):
    entries = root_of(vault_path).all_entries()
    async with open_browser(vault_path) as (app, pilot):
        await rename(app, pilot, "  Work ")

        assert messages(app) == ["Group renamed!"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert row_titles(app) == ["All", "Work"]
        selected = app.screen.query_one(GroupTree).selected_group
        assert selected is not None and selected.name == "Work"

    root = root_of(vault_path)
    assert names(root.sub_groups) == ["Work"]
    assert root.all_entries() == entries


async def test_only_upper_case_can_change(vault_with):
    path = vault_with("mail")
    async with open_browser(path) as (app, pilot):
        await rename(app, pilot, "Mail")
    assert names(root_of(path).sub_groups) == ["Mail"]


@pytest.mark.parametrize(
    ("new_name", "message"),
    [
        ("   ", "Write a name for the group."),
        ("WORK", "There is already a group with that name."),
        ("a\uffffb", "The name has characters that can't be used."),
        ("\u200b", "The name has characters that can't be used."),
        ("\u3164", "The name has characters that can't be used."),
        ("\u202ekroW", "The name has characters that can't be used."),
        ("Work\u200b", "There is already a group with that name."),
        ("a" * 256, "The name can have 255 letters at most."),
    ],
)
async def test_a_wrong_name_changes_nothing(vault_with, new_name, message):
    path = vault_with("Mail", "Work")
    before = path.read_bytes()
    async with open_browser(path) as (app, pilot):
        xml = session_of(app).kp.xml()
        await rename(app, pilot, new_name)

        assert messages(app) == [message]
        assert isinstance(app.screen, RenameGroupScreen)
        assert session_of(app).kp.xml() == xml
    assert path.read_bytes() == before


async def test_the_same_name_closes_without_saving(vault_with):
    path = vault_with("Mail")
    before = path.read_bytes()
    async with open_browser(path) as (app, pilot):
        await rename(app, pilot, "Mail")
        assert isinstance(app.screen, VaultBrowserScreen)
        assert messages(app) == []
    assert path.read_bytes() == before


async def test_the_old_name_comes_back_if_it_can_not_be_saved(vault_with):
    path = vault_with("Mail")
    async with open_browser(path) as (app, pilot):
        with nothing_can_be_saved():
            await rename(app, pilot, "Work")

        assert "could not be renamed" in messages(app)[0]
        assert names_in_memory(app) == ["Mail"]

        await pilot.press("enter")  # try again, now it can be saved
        await pilot.pause()
    assert names(root_of(path).sub_groups) == ["Work"]


async def test_changes_of_another_program_are_not_lost(vault_with):
    path = vault_with("Mail")
    async with open_browser(path) as (app, pilot):
        other = read_file(path)
        other.add_group(other.root_group, "From KeePass")
        other.save()
        await rename(app, pilot, "Work")

        assert "Another program changed this vault" in messages(app)[0]
        assert names_in_memory(app) == ["Mail"]
    assert names(root_of(path).sub_groups) == ["Mail", "From KeePass"]


async def test_a_group_that_is_not_in_the_vault_gives_a_message(vault_with):
    async with open_browser(vault_with("Mail")) as (app, pilot):
        await open_rename_window(app, pilot, "Work")
        session = session_of(app)
        group = session.opened_vault.root.sub_groups[0]
        GroupOperations.delete_group(group, session.kp)
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app) == ["This group doesn't exist anymore."]


async def test_enter_twice_renames_once(vault_with):
    async with open_browser(vault_with("Mail")) as (app, pilot):
        await open_rename_window(app, pilot, "Work")
        press_together(app, "enter", "enter")
        await wait_until(lambda: messages(app))
        await asyncio.sleep(0.4)
        assert messages(app) == ["Group renamed!"]
        assert isinstance(app.screen, VaultBrowserScreen)


async def test_extra_spaces_can_be_removed(vault_with):
    path = vault_with("Work  mail")
    async with open_browser(path) as (app, pilot):
        await rename(app, pilot, "Work mail")
    assert names(root_of(path).sub_groups) == ["Work mail"]


async def test_a_failed_rename_does_not_change_the_dates(vault_with):
    path = vault_with("Mail")
    async with open_browser(path) as (app, pilot):
        before = session_of(app).kp.xml()
        with nothing_can_be_saved():
            await rename(app, pilot, "Work")
        assert session_of(app).kp.xml() == before


@pytest.mark.parametrize("error", [ValueError, RuntimeError, MemoryError])
async def test_an_unexpected_error_does_not_close_the_app(
    vault_with, monkeypatch, error
):
    """The error report of Textual shows the master password."""
    path = vault_with("Mail")
    async with open_browser(path) as (app, pilot):
        with monkeypatch.context() as patch:
            patch.setattr(PyKeePass, "save", Mock(side_effect=error))
            await rename(app, pilot, "Work")

        assert app.is_running
        assert "could not be renamed" in messages(app)[0]
        assert names_in_memory(app) == ["Mail"]


async def test_renaming_keeps_the_selected_entry(kp, empty_vault):
    group = kp.add_group(kp.root_group, "Mail")
    for title in ("One", "Two", "Three"):
        kp.add_entry(group, title, "", "")
    kp.save()

    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("#entries", ListView).index = 2
        rows = list(app.screen.query("EntryRow"))
        await pilot.press("r")
        await pilot.pause()
        app.screen.query_one("#name", Input).value = "Work"
        await pilot.press("enter")
        await pilot.pause()

        assert messages(app) == ["Group renamed!"]
        assert app.screen.query_one("#entries", ListView).index == 2
        # Drawing them again is slow, and the keys written meanwhile would be lost
        assert list(app.screen.query("EntryRow")) == rows


async def test_renaming_keeps_the_search(kp, empty_vault):
    for name in ("Mail", "Banks"):
        kp.add_entry(kp.add_group(kp.root_group, name), f"key {name}", "", "")
    kp.save()

    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("escape", "slash", "k", "e", "y", "enter")
        await pilot.pause()
        await rename(app, pilot, "Work")

        assert app.screen.query_one("#search", Input).value == "key"
        assert entry_titles(app) == ["key Mail", "key Banks"]
