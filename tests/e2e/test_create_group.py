"""The "New group" window in the real app."""

import asyncio

import pytest
from helpers import (
    create_group,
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
    write_group,
)
from textual import events
from textual.widgets._select import SelectOverlay

from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.vault_browser import VaultBrowserScreen


@pytest.mark.parametrize("name", ["日本 🔑", "a/b", "x" * 255, "[2024]", "a\tb"])
async def test_a_new_group_is_in_the_list_and_in_the_file(empty_vault, name):
    async with open_browser(empty_vault) as (app, pilot):
        await create_group(app, pilot, name)

        assert row_titles(app) == ["All", name]
        assert names(root_of(empty_vault).sub_groups) == [name]


async def test_a_name_can_be_used_again_only_in_another_place(kp, empty_vault):
    work = kp.add_group(kp.root_group, "Work").uuid
    kp.save()

    async with open_browser(empty_vault) as (app, pilot):
        root_id = session_of(app).opened_vault.root.id
        await create_group(app, pilot, " WORK ", parent_id=root_id)
        assert messages(app) == ["There is already a group with that name."]
        await pilot.click("#cancel")
        await pilot.pause()

        await create_group(app, pilot, "Work", parent_id=work)
        assert row_titles(app) == ["All", "Work", "Work"]

    root = root_of(empty_vault)
    assert names(root.sub_groups) == ["Work"]
    assert names(root.sub_groups[0].sub_groups) == ["Work"]


async def test_nothing_changes_if_the_group_can_not_be_saved(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        before = session_of(app).kp.xml()
        with nothing_can_be_saved():
            await create_group(app, pilot, "New")

        assert "could not be saved" in messages(app)[0]
        assert session_of(app).kp.xml() == before
        assert root_of(empty_vault).sub_groups == []

        await pilot.press("enter")  # try again, now it can be saved
        await pilot.pause()
        assert row_titles(app) == ["All", "New"]
        assert names(root_of(empty_vault).sub_groups) == ["New"]


async def test_changes_of_another_program_are_not_lost(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        other = read_file(empty_vault)
        other.add_group(other.root_group, "From KeePass")
        other.save()

        await create_group(app, pilot, "New")

        assert "Another program changed this vault" in messages(app)[0]
        assert names(root_of(empty_vault).sub_groups) == ["From KeePass"]


async def test_pasting_a_control_character_in_the_name_does_not_close_the_app(
    empty_vault,
):
    async with open_browser(empty_vault) as (app, pilot):
        window = await open_new_group_window(app, pilot)
        window.query_one("#name").post_message(events.Paste("my\x07group"))
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()

        assert app.is_running


async def test_pressing_enter_twice_creates_only_one_group(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await write_group(app, pilot, "New")
        press_together(app, "enter", "enter")
        await wait_until(lambda: messages(app))
        await asyncio.sleep(0.5)

        assert names(root_of(empty_vault).sub_groups) == ["New"]
        assert isinstance(app.screen, VaultBrowserScreen)


@pytest.mark.parametrize("name", ["[red]", "[/red]"])
async def test_the_dropdown_shows_the_name_as_it_is(kp, empty_vault, name):
    kp.add_group(kp.root_group, "First")
    kp.add_group(kp.root_group, name)
    kp.save()

    async with open_browser(empty_vault) as (app, pilot):
        window = await open_new_group_window(app, pilot)
        assert isinstance(app.screen, CreateGroupScreen)

        overlay = window.query_one("#parent SelectOverlay", SelectOverlay)
        shown = [str(overlay._get_visual(option)) for option in overlay.options]
        assert shown == ["None", "First", name]


@pytest.mark.parametrize("name", ["a" * 256, "\u200b", "\u202eliaM"])
async def test_names_that_can_not_be_used_are_refused(empty_vault, name):
    async with open_browser(empty_vault) as (app, pilot):
        await write_group(app, pilot, name)
        assert text_of(app, "#name-hint") == "✗ this name can't be used"
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app)[0].startswith("The name")
    assert root_of(empty_vault).sub_groups == []
