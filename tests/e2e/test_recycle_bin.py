"""The recycle bin in the real app: restore, delete forever and empty."""

import asyncio
from unittest.mock import Mock

import pytest
from helpers import (
    click,
    entry_titles,
    messages,
    names,
    open_browser,
    press_button,
    press_together,
    read_file,
    root_of,
    row_titles,
    session_of,
    text_of,
)
from lxml.etree import tostring
from pykeepass import PyKeePass
from textual.widgets import ListView, Select

from core.vault import VaultOperations
from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.recycle_bin import RecycleBinOperations
from features.recycle_bin.presentation.components.deleted_row import (
    DeletedRow,
    title_of,
)
from features.recycle_bin.presentation.delete_forever_screen import DeleteForeverScreen
from features.vault_browser import VaultBrowserScreen
from shared.components.data_display.tall_list import _Edge


@pytest.fixture
def vault(kp, empty_vault):
    """Mail and Banks. In the recycle bin: Old (with an entry and a file) and Netflix."""
    kp.add_group(kp.root_group, "Mail")
    kp.add_group(kp.root_group, "Banks")
    old = kp.add_group(kp.root_group, "Old")
    entry = kp.add_entry(old, "Old key", "ana", "s3cret")
    entry.add_attachment(kp.add_binary(b"old file"), "file.txt")
    kp.trash_group(old)
    kp.trash_entry(kp.add_entry(kp.root_group, "Netflix", "ana", "s3cret"))
    kp.save()
    return empty_vault


async def open_bin(app, pilot) -> None:
    assert isinstance(app.screen, VaultBrowserScreen)
    await app.screen.action_open_recycle_bin()
    await pilot.pause()


async def confirm(app, pilot, *keys) -> None:
    """Open the window with the keys, and accept."""
    await pilot.press(*keys)
    await pilot.pause()
    assert isinstance(app.screen, DeleteForeverScreen)
    app.screen.query_one("#confirm").focus()
    await pilot.press("enter")
    await pilot.pause()


def deleted(app) -> list[str]:
    return [title_of(row.item) for row in app.screen.query(DeletedRow)]


def xml_of(app) -> bytes:
    return tostring(session_of(app).kp.tree)


async def test_the_date_is_shown(vault):
    async with open_browser(vault) as (app, pilot):
        await confirm_delete_of_mail(app, pilot)
        await open_bin(app, pilot)
        await pilot.press("j", "j")
        dates = [str(label.render()) for label in app.screen.query(".deleted--date")]
        assert "just now" in dates


async def confirm_delete_of_mail(app, pilot) -> None:
    app.screen.query_one("#groups").focus()
    await pilot.press("d", "d")
    await pilot.pause()
    app.screen.query_one("#delete").focus()
    await pilot.press("enter")
    await pilot.pause()


async def test_restore_with_the_keyboard(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press("u")
        await pilot.pause()
        assert messages(app) == ["«Old» restored!"]
        assert deleted(app) == ["Netflix"]
        assert row_titles(app) == ["All", "Mail", "Banks", "Old"]
        assert text_of(app, "#recycle-bin-count") == "1"
    assert names(root_of(vault).sub_groups) == ["Mail", "Banks", "Recycle Bin", "Old"]


async def test_restore_an_entry_in_the_chosen_group(vault):
    async with open_browser(vault) as (app, pilot):
        banks = session_of(app).opened_vault.root.sub_groups[1]
        await open_bin(app, pilot)
        await pilot.press("j")
        app.screen.query_one("#restore-in", Select).value = banks.id
        await press_button(pilot, "#restore")
        assert deleted(app) == ["Old"]
    assert [e.title for e in root_of(vault).sub_groups[1].entries] == ["Netflix"]


async def test_two_groups_can_not_have_the_same_name(kp, vault):
    kp.add_group(kp.root_group, "OLD")
    kp.save()
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press("u")
        await pilot.pause()
        assert messages(app) == ["There is already a group with that name there."]
        assert deleted(app) == ["Old", "Netflix"]
    assert vault.read_bytes() == before


async def test_delete_forever_one_by_one(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await confirm(app, pilot, "j", "d", "d")
        assert deleted(app) == ["Old"]
        await confirm(app, pilot, "d", "d")  # still inside the list
        assert deleted(app) == []
        assert messages(app) == ["Deleted forever!"] * 2
    kp = read_file(vault)
    assert (kp.entries, kp.binaries) == ([], [])


async def test_empty_the_recycle_bin(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await confirm(app, pilot, "E")
        assert messages(app) == ["The recycle bin is empty now!"]
        assert text_of(app, "#recycle-bin-count") == "0"
    assert names(root_of(vault).sub_groups) == ["Mail", "Banks", "Recycle Bin"]


@pytest.mark.parametrize("open_keys", [("d", "d"), ("E",)])
@pytest.mark.parametrize("key", ["enter", "escape", "q"])
async def test_nothing_is_deleted_without_accepting(vault, open_keys, key):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press(*open_keys)
        await pilot.pause()
        assert isinstance(app.screen, DeleteForeverScreen)
        await pilot.press(key)
        await pilot.pause(0.7)
        assert isinstance(app.screen, VaultBrowserScreen)
        assert deleted(app) == ["Old", "Netflix"]
    assert vault.read_bytes() == before


@pytest.mark.parametrize("keys", [("u",), ("d", "d"), ("E",)])
async def test_an_empty_recycle_bin(empty_vault, keys):
    async with open_browser(empty_vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press(*keys)
        await pilot.pause()
        assert messages(app) == ["The recycle bin is empty."]


@pytest.mark.parametrize("action", ["restore", "delete", "empty"])
@pytest.mark.parametrize("problem", ["error", "other program"])
async def test_nothing_changes_if_the_vault_can_not_be_saved(
    vault, monkeypatch, action, problem
):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        old_xml, old_files = xml_of(app), session_of(app).kp.binaries
        if problem == "error":
            monkeypatch.setattr(PyKeePass, "save", Mock(side_effect=RuntimeError))
        else:
            other = read_file(vault)
            other.add_group(other.root_group, "From KeePass")
            other.save()
        before = vault.read_bytes()

        if action == "restore":
            await pilot.press("u")
            await pilot.pause()
        else:
            await confirm(app, pilot, *(("E",) if action == "empty" else ("d", "d")))

        text = "could not be saved" if problem == "error" else "Another program"
        assert text in messages(app)[0]
        assert xml_of(app) == old_xml
        assert session_of(app).kp.binaries == old_files
        assert deleted(app) == ["Old", "Netflix"]
        assert vault.read_bytes() == before


async def test_fast_keys_delete_the_right_one(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        press_together(app, "j", "d", "d")
        await pilot.pause(0.3)
        assert text_of(app, "#question") == "Delete «Netflix» forever?"


async def test_search_does_not_find_deleted_entries(kp, vault):
    kp.add_entry(kp.find_groups(name="Mail", first=True), "New key", "ana", "")
    kp.save()
    async with open_browser(vault) as (app, pilot):
        assert isinstance(app.screen, VaultBrowserScreen)
        app.screen.search_input().value = "key"
        await pilot.pause()
        assert entry_titles(app) == ["New key"]


@pytest.fixture
def full_bin(kp, empty_vault):
    """100 entries in the recycle bin: n000, n001..."""
    for number in range(100):
        kp.trash_entry(kp.add_entry(kp.root_group, f"n{number:03}", "ana", ""))
    kp.save()
    return empty_vault


async def double_click(app, pilot, selector: str) -> None:
    app.CLICK_CHAIN_TIME_THRESHOLD = 60  # also a double click in a slow computer
    x, y = app.screen.query_one(selector).region.center
    for _ in range(2):
        click(app, int(x), int(y))
        await pilot.pause(0.2)


async def test_a_double_click_does_not_accept_the_window(vault):
    """In this size, the button to accept appears under the mouse."""
    async with open_browser(vault, size=(80, 32)) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.pause(0.1)
        await double_click(app, pilot, "#delete-forever")
        await pilot.pause(0.2)
        assert messages(app) == []
        assert isinstance(app.screen, DeleteForeverScreen)
    assert len(read_file(vault).entries or []) == 2


async def test_a_double_click_restores_only_one(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.pause(0.1)
        await double_click(app, pilot, "#restore")
        assert messages(app) == ["«Old» restored!"]


async def test_the_rows_are_visible_in_the_usual_size(vault):
    async with open_browser(vault, size=(80, 24)) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.pause(0.1)
        area = app.screen.query_one("#deleted-items").region
        rows = [row.region for row in app.screen.query("DeletedRow .row--line")]
        assert len(rows) == 2
        assert all(area.contains_region(row) for row in rows)


async def test_keys_pressed_after_restoring_use_the_right_row(full_bin):
    async with open_browser(full_bin) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.pause(0.5)
        app.screen.query_one("#deleted-items", ListView).index = 50
        await pilot.pause()
        press_together(app, "u")
        await asyncio.sleep(0.15)
        press_together(app, "j", "u")
        await pilot.pause(1)
        assert messages(app) == ["«n050» restored!", "«n052» restored!"]


@pytest.mark.parametrize("position", [0, 1, 99])
async def test_the_chosen_row_is_painted_after_restoring(full_bin, position):
    async with open_browser(full_bin) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.pause(0.5)
        items = app.screen.query_one("#deleted-items", ListView)
        items.index = position
        await pilot.pause()
        await pilot.press("u")
        await pilot.pause(0.3)

        chosen = min(position, 98)
        assert items.index == chosen
        rows = list(app.screen.query(DeletedRow))
        assert [i for i, row in enumerate(rows) if row.highlighted] == [chosen]
        edges = rows[chosen].query("_Edge.-bottom").results(_Edge)
        assert [edge.half for edge in edges] == ["▀"]
        assert text_of(app, "#deleted-title") == title_of(rows[chosen].item)


async def test_the_recycle_bin_is_not_drawn_while_it_is_closed(full_bin):
    """With many items, every change in the vault would be slow."""
    async with open_browser(full_bin) as (app, pilot):
        assert deleted(app) == []
        await open_bin(app, pilot)
        await pilot.pause(0.5)
        assert len(deleted(app)) == 100


@pytest.mark.parametrize("key", ["O", "r"])
async def test_keys_pressed_while_a_group_is_being_deleted(vault, monkeypatch, key):
    """The row of the deleted group is still there for a moment."""
    save = VaultOperations.save

    def slow_save(session):
        press_together(app, key)
        save(session)

    async with open_browser(vault) as (app, pilot):
        monkeypatch.setattr(VaultOperations, "save", slow_save)
        await confirm_delete_of_mail(app, pilot)
        await pilot.pause(0.3)
        if key == "O":
            assert isinstance(app.screen, CreateGroupScreen)
        else:
            assert messages(app)[-1] == "Choose a group to rename."


# ── The `0` key ────────────────────────────────────────────────────


@pytest.mark.parametrize("start", ["EntryList #entries", "#groups"])
async def test_0_opens_it_from_the_entries_and_from_the_groups(vault_path, start):
    async with open_browser(vault_path) as (app, pilot):
        app.start_editing(app.screen.query_one(start))
        await pilot.pause()
        await pilot.press("0")
        await pilot.pause()
        view = app.screen.query_one("RecycleBinView")
        assert view.display and view.has_focus_within
        assert app.screen.query_one("RecycleBinButton").has_class("-open")

        await pilot.press("0")  # it is already open
        await pilot.pause()
        assert view.display and messages(app) == []


async def test_0_is_typed_in_the_search_box(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("slash", "0")
        await pilot.pause()
        assert app.screen.search_input().value == "0"
        assert not app.screen.query_one("RecycleBinView").display


async def test_0_with_a_window_open_does_not_open_it_behind(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("d", "d")
        await pilot.pause()
        window = app.screen
        await pilot.press("0")
        await pilot.pause()
        assert app.screen is window
        assert not app.screen_stack[-2].query_one("RecycleBinView").display


@pytest.mark.parametrize("was_open", [False, True])
async def test_0_and_a_fast_u_restore_the_first_item(vault, was_open):
    """It restored the one that was first the last time, or it said that the bin was empty."""
    async with open_browser(vault) as (app, pilot):
        if was_open:
            await open_bin(app, pilot)
            app.screen.query_one("GroupTree").index = 1
            await pilot.pause()
        session = session_of(app)
        mail = session.opened_vault.root.sub_groups[0]
        RecycleBinOperations.move_group_to_recycle_bin(mail, session.kp)
        app.refresh_vault_session()
        await pilot.pause()

        first = RecycleBinOperations.get_deleted_items(session.kp)[0]
        press_together(app, "0", "u")
        await pilot.pause(0.5)
        assert messages(app) == [f"«{title_of(first)}» restored!"]


@pytest.mark.parametrize("fast", [False, True])
async def test_entries_are_restored_in_a_group_and_groups_in_the_main_level(
    vault, fast
):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        for keys in (["j", "u"], ["u"]):  # Netflix, and then Old
            if fast:
                press_together(app, *keys)
            else:
                await pilot.press(*keys)
            await pilot.pause(0.3)
        assert messages(app) == ["«Netflix» restored!", "«Old» restored!"]

    root = root_of(vault)
    assert root.entries == []
    assert [entry.title for entry in root.sub_groups[0].entries] == ["Netflix"]
    assert names(root.sub_groups) == ["Mail", "Banks", "Recycle Bin", "Old"]


async def test_the_chosen_group_is_kept_for_the_next_entry(kp, vault):
    kp.trash_entry(kp.add_entry(kp.root_group, "Second", "ana", ""))
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press("j")
        await pilot.pause()
        banks = session_of(app).opened_vault.root.sub_groups[1].id
        app.screen.query_one("#restore-in", Select).value = banks
        await pilot.press("u")
        await pilot.pause()
        await pilot.press("u")
        await pilot.pause()
    entries = root_of(vault).sub_groups[1].entries
    assert {entry.title for entry in entries} == {"Netflix", "Second"}


async def test_without_groups_an_entry_is_restored_in_the_main_level(kp, empty_vault):
    kp.trash_entry(kp.add_entry(kp.root_group, "Netflix", "ana", ""))
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press("u")
        await pilot.pause()
    assert [entry.title for entry in root_of(empty_vault).entries] == ["Netflix"]


async def test_the_chosen_group_is_kept_after_passing_over_a_group(vault):
    async with open_browser(vault) as (app, pilot):
        await open_bin(app, pilot)
        await pilot.press("j")  # Netflix
        await pilot.pause()
        banks = session_of(app).opened_vault.root.sub_groups[1].id
        app.screen.query_one("#restore-in", Select).value = banks
        for key in ("k", "j", "u"):
            await pilot.press(key)
            await pilot.pause()
        await pilot.press("u")  # Old, in the main level
        await pilot.pause()
    root = root_of(vault)
    assert [entry.title for entry in root.sub_groups[1].entries] == ["Netflix"]
    assert "Old" in names(root.sub_groups)
