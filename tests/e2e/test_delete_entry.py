"""The "Delete entry" window: the entry goes to the recycle bin, and nothing is lost."""

import asyncio
from unittest.mock import Mock
from uuid import uuid4

import pytest
from helpers import (
    entries_of,
    entry_titles,
    messages,
    open_browser,
    press_fast,
    press_together,
    read_file,
    session_of,
    text_of,
)
from lxml.etree import tostring
from pykeepass import PyKeePass
from pykeepass.group import Group as KpGroup

from features.entries.presentation.delete_entry_screen import DeleteEntryScreen
from features.groups import Group
from features.recycle_bin import RecycleBinOperations
from features.vault_browser import VaultBrowserScreen
from features.vault_browser.presentation.components.groups.group_rows import GroupRow
from features.vault_browser.presentation.components.groups.group_tree import GroupTree


@pytest.fixture
def vault(kp, empty_vault):
    """Mail, with the entries a, b and c."""
    mail = kp.add_group(kp.root_group, "Mail")
    for name in ("a", "b", "c"):
        kp.add_entry(mail, name, f"user-{name}", f"password-{name}")
    kp.save()
    return empty_vault


async def open_delete_window(app, pilot) -> None:
    await pilot.press("d", "d")
    await pilot.pause()
    assert isinstance(app.screen, DeleteEntryScreen)


async def delete(app, pilot) -> None:
    await open_delete_window(app, pilot)
    app.screen.query_one("#delete").focus()
    await pilot.press("enter")
    await pilot.pause()


def recycle_bin_of(kp) -> KpGroup:
    assert isinstance(kp.recyclebin_group, KpGroup)
    return kp.recyclebin_group


def find(kp, title):
    return kp.find_entries(title=title, first=True)


def selected_title(app) -> str:
    return app.screen.query_one("EntryList").selected_entry.title


async def test_the_entry_goes_to_the_recycle_bin_as_it_was(kp, vault):
    entry = find(kp, "a")
    entry.set_custom_property("PIN", "1234", protect=True)
    entry.add_attachment(kp.add_binary(b"file"), "file.txt")
    entry.save_history()
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == ["Entry moved to the recycle bin!"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert entry_titles(app) == ["b", "c"]
        assert text_of(app, "#recycle-bin-count") == "1"

    [deleted] = recycle_bin_of(read_file(vault)).entries
    assert (deleted.title, deleted.password) == ("a", "password-a")
    assert deleted.get_custom_property("PIN") == "1234"
    assert deleted.attachments[0].data == b"file"
    assert len(deleted.history) == 1


async def test_it_can_be_restored_from_the_recycle_bin(vault):
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        await app.screen.action_open_recycle_bin()
        await pilot.pause()
        await pilot.press("u")
        await pilot.pause()
    kp = read_file(vault)
    assert recycle_bin_of(kp).entries == []
    assert len(entries_of(kp)) == 3


async def test_the_date_of_the_move_is_saved(kp, vault):
    """Without it, a merge in KeePass could take the entry out of the recycle bin."""
    find(kp, "a")._element.find("Times/LocationChanged").text = "AAAAAAAAAAA="
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
    moved = find(read_file(vault), "a")._element.findtext("Times/LocationChanged")
    assert moved != "AAAAAAAAAAA="


async def test_the_window_says_which_entry_it_is(kp, vault):
    entry = find(kp, "a")
    entry.title, entry.username = "[b]x\ny[/b]", ""
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        assert text_of(app, "#question") == "Delete «[b]x y[/b]»?"
        assert text_of(app, "#username") == "(no username)"


@pytest.mark.parametrize("key", ["enter", "escape", "q"])
async def test_nothing_is_deleted_without_choosing_the_delete_button(vault, key):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        await pilot.press(key)
        await pilot.pause(0.7)
        assert isinstance(app.screen, VaultBrowserScreen)
    assert vault.read_bytes() == before


async def test_without_entries_there_is_nothing_to_delete(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("EntryList").action_delete()
        await pilot.pause()
        assert messages(app) == ["Choose an entry to delete."]


@pytest.mark.parametrize(("keys", "selected"), [("", "b"), ("j", "c"), ("G", "b")])
async def test_the_closest_entry_is_selected_after_deleting(vault, keys, selected):
    async with open_browser(vault) as (app, pilot):
        await pilot.press(*keys)
        await delete(app, pilot)
        assert selected_title(app) == selected
        assert text_of(app, "EntryDetails #title") == selected


async def test_deleting_the_last_one_leaves_the_list_empty(vault):
    async with open_browser(vault) as (app, pilot):
        for _ in range(3):
            await delete(app, pilot)
        assert entry_titles(app) == []
        assert app.screen.query_one("EntryDetails").has_class("-empty")
        await pilot.press("d", "d")
        await pilot.pause()
        assert isinstance(app.screen, VaultBrowserScreen)
    assert len(recycle_bin_of(read_file(vault)).entries) == 3


async def test_a_result_of_a_search_is_deleted_and_the_search_stays(vault):
    async with open_browser(vault) as (app, pilot):
        await pilot.press("slash", *"user-b", "enter")
        await pilot.pause()
        await delete(app, pilot)
        assert app.screen.search_input().value == "user-b"
        assert entry_titles(app) == []
    assert find(read_file(vault), "b").group.name == "Recycle Bin"


@pytest.mark.parametrize("move", ["j", "down"])
async def test_fast_keys_choose_the_right_entry(vault, move):
    async with open_browser(vault) as (app, pilot):
        press_together(app, move, "d", "d")
        await pilot.pause(0.3)
        assert text_of(app, "#question") == "Delete «b»?"


async def test_enter_twice_deletes_only_one_entry(vault):
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        app.screen.query_one("#delete").focus()
        await press_fast(pilot, "enter")
        assert messages(app) == ["Entry moved to the recycle bin!"]
    assert len(recycle_bin_of(read_file(vault)).entries) == 1


async def test_dd_on_the_groups_still_deletes_the_group(vault):
    async with open_browser(vault) as (app, pilot):
        app.start_editing(app.screen.query_one(GroupTree))
        await pilot.pause()
        await pilot.press("d", "d")
        await pilot.pause()
        assert text_of(app, "#question") == "Delete «Mail»?"


def bin_id_is_missing(kp):
    kp.tree.find("Meta").remove(kp.tree.find("Meta/RecycleBinUUID"))


def bin_id_is_empty(kp):
    kp.tree.find("Meta/RecycleBinUUID").text = None


@pytest.mark.parametrize("prepare", [bin_id_is_missing, bin_id_is_empty])
async def test_without_the_id_of_a_recycle_bin_one_is_created(kp, vault, prepare):
    prepare(kp)
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == ["Entry moved to the recycle bin!"]
    assert [e.title for e in recycle_bin_of(read_file(vault)).entries] == ["a"]


# ── The list after the window ──────────────────────────────────────


async def search_with_the_recycle_bin_open(app, pilot) -> None:
    await app.screen.action_open_recycle_bin()
    await pilot.pause()
    await pilot.press("slash", *"user", "enter")
    await pilot.pause()
    assert entry_titles(app) == ["a", "b", "c"]


async def test_a_result_disappears_also_with_the_recycle_bin_open(vault):
    """No group is chosen then, and the results were not drawn again."""
    async with open_browser(vault) as (app, pilot):
        await search_with_the_recycle_bin_open(app, pilot)
        await delete(app, pilot)
        assert entry_titles(app) == ["b", "c"]
        assert selected_title(app) == "b"
        assert text_of(app, "EntryDetails #title") == "b"


async def test_an_edited_result_changes_also_with_the_recycle_bin_open(vault):
    async with open_browser(vault) as (app, pilot):
        await search_with_the_recycle_bin_open(app, pilot)
        await pilot.press("i")
        await pilot.pause()
        app.screen.query_one("#title").value = "changed"
        await pilot.pause()
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert entry_titles(app) == ["changed", "b", "c"]


@pytest.mark.parametrize("shortcut", ["action_delete", "action_copy_password"])
async def test_a_deleted_entry_can_not_be_used_from_its_old_row(
    vault, clipboard, shortcut
):
    async with open_browser(vault) as (app, pilot):
        session = session_of(app)
        entry_list = app.screen.query_one("EntryList")
        RecycleBinOperations.move_entry_to_recycle_bin(
            entry_list.selected_entry, session.kp
        )
        app.refresh_vault_session()
        getattr(entry_list, shortcut)()  # the row is still there
        await pilot.pause()
        assert messages(app)[0].startswith("Choose an entry to")
        assert isinstance(app.screen, VaultBrowserScreen)
        assert not clipboard.text


@pytest.mark.parametrize("key", ["escape", "enter"])
async def test_after_closing_the_keys_are_still_for_the_entries(vault, key):
    """They were for the groups, and the next `dd` offered to delete one."""
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        await pilot.press(key)
        await pilot.pause()
        await pilot.press("j", "d", "d")
        await pilot.pause()
        assert text_of(app, "#question") == "Delete «b»?"


async def test_several_entries_one_after_the_other(vault):
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        await pilot.press("j")
        await delete(app, pilot)
        assert entry_titles(app) == ["b"]


async def test_the_groups_are_chosen_while_they_are_drawn_again(vault):
    async with open_browser(vault) as (app, pilot):
        tree = app.screen.query_one(GroupTree)
        app.start_editing(tree)
        tree.index = 0
        await pilot.pause()
        app.screen.query_one("EntryList").enter()
        await open_delete_window(app, pilot)
        app.screen.query_one("#delete").focus()
        press_together(app, "enter")
        while not isinstance(app.screen, VaultBrowserScreen):
            await asyncio.sleep(0)
        app.start_editing(tree)
        await pilot.pause(0.3)
        assert entry_titles(app) == ["b", "c"]


async def test_a_group_without_its_content_yet_can_be_opened(vault):
    """In a slow moment, the keys can arrive before the row is drawn."""
    row = GroupRow(Group(uuid4(), "Mail", [], [Group(uuid4(), "Work", [], [])]))
    row.set_open(True)
    async with open_browser(vault) as (app, pilot):
        await app.screen.query_one(GroupTree).extend([row])
        row.fill()
        await pilot.pause()
        assert "▾" in str(row.query_one(".group--prefix").render())


# ── When it can't be done ──────────────────────────────────────────


@pytest.mark.parametrize("error", [OSError, RuntimeError])
async def test_the_entry_comes_back_if_the_vault_can_not_be_saved(
    vault, monkeypatch, error
):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        old_xml = tostring(session_of(app).kp.tree)
        with monkeypatch.context() as patch:
            patch.setattr(PyKeePass, "save", Mock(side_effect=error))
            await delete(app, pilot)

        assert "could not be deleted" in messages(app)[0]
        assert tostring(session_of(app).kp.tree) == old_xml
        assert vault.read_bytes() == before

        await pilot.pause(0.5)  # a button ignores a second enter for a moment
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app)[-1] == "Entry moved to the recycle bin!"


async def test_changes_of_another_program_are_kept(vault):
    async with open_browser(vault) as (app, pilot):
        old_xml = tostring(session_of(app).kp.tree)
        other = read_file(vault)
        other.add_entry(other.root_group, "From KeePass", "", "")
        other.save()

        await delete(app, pilot)
        assert messages(app)[0].startswith("Another program changed this vault.")
        assert tostring(session_of(app).kp.tree) == old_xml
    assert len(entries_of(read_file(vault))) == 4


def same_id(kp):
    find(kp, "a").uuid = find(kp, "b").uuid


def bin_is_the_root(kp):
    root_id = kp.root_group._element.findtext("UUID")
    kp.tree.find("Meta/RecycleBinUUID").text = root_id


@pytest.mark.parametrize(
    ("prepare", "message"),
    [
        (same_id, "Two entries of this vault have the same id."),
        (bin_is_the_root, "This vault's recycle bin is damaged."),
    ],
)
async def test_damaged_vaults_are_not_changed(kp, vault, prepare, message):
    prepare(kp)
    kp.save()
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == [message]
    assert vault.read_bytes() == before


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda kp, e: kp.delete_entry(e), "This entry doesn't exist anymore."),
        (lambda kp, e: kp.trash_entry(e), "This entry is already in the recycle bin."),
    ],
)
async def test_an_entry_that_is_not_there_anymore(vault, change, message):
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        kp = session_of(app).kp
        change(kp, find(kp, "a"))
        app.screen.query_one("#delete").focus()
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app) == [message]
