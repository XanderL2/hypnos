"""The screen of an open vault in the real app."""

import asyncio
import random
from dataclasses import replace

import pytest
from helpers import (
    create_group,
    entry_titles,
    open_browser,
    open_new_group_window,
    press_together,
    root_of,
    row_titles,
    session_of,
    text_of,
    wait_until,
)

from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.recycle_bin.presentation.components.deleted_row import (
    DeletedRow,
    title_of,
)
from features.recycle_bin.presentation.recycle_bin_view import RecycleBinView
from features.vault_browser import VaultBrowserScreen
from features.vault_browser.presentation.components.groups.group_rows import GroupRow
from features.vault_browser.presentation.components.groups.group_tree import GroupTree
from features.vault_browser.presentation.components.groups.new_group_button import (
    NewGroupButton,
)
from features.vault_browser.presentation.components.groups.recycle_bin_button import (
    RecycleBinButton,
)


@pytest.fixture
def small_vault(kp, empty_vault):
    """A (a0, a1, and C inside with c0) and B (b0, b1)."""
    a = kp.add_group(kp.root_group, "A")
    b = kp.add_group(kp.root_group, "B")
    c = kp.add_group(a, "C")
    for group, titles in ((a, ["a0", "a1"]), (b, ["b0", "b1"]), (c, ["c0"])):
        for title in titles:
            kp.add_entry(group, title, "user", "made-up")
    kp.save()
    return empty_vault


def list_title(app) -> str:
    return app.screen.query_one("EntryList .panel--body").border_title


async def test_an_empty_vault_opens(empty_vault):
    async with open_browser(empty_vault) as (app, _):
        assert row_titles(app) == ["All"]
        assert entry_titles(app) == []


@pytest.mark.parametrize("name", ["[red]", "[/red]"])
async def test_the_title_shows_the_group_name_as_it_is(kp, empty_vault, name):
    kp.add_group(kp.root_group, name)
    kp.save()

    async with open_browser(empty_vault) as (app, _):
        body = app.screen.query_one("EntryList .panel--body")
        assert body._border_title is not None
        assert body._border_title.plain == name


async def test_odd_data_from_other_programs_is_shown(kp, empty_vault):
    no_name = kp.add_group(kp.root_group, "x")
    no_name._element.remove(no_name._element.find("Name"))
    no_fields = kp.add_entry(no_name, "x", "x", "x")
    for field in no_fields._element.findall("String"):
        no_fields._element.remove(field)
    kp.add_entry(no_name, "one\ntwo [/b]", "[/u]", "a[/p]\nb", url="[/url]")
    for _ in range(2):
        kp.add_group(kp.root_group, "Same")
    kp.save()

    async with open_browser(empty_vault) as (app, pilot):
        assert row_titles(app) == ["All", "", "Same", "Same"]
        assert text_of(app, "#title") == "(no title)"

        await pilot.press("j", "v")
        await pilot.pause()
        assert text_of(app, "#title") == "one\ntwo [/b]"
        assert text_of(app, "#password") == "a[/p]\nb"

        await open_new_group_window(app, pilot)


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("B1", ["b1"]),
        ("user", ["a0", "a1", "c0", "b0", "b1"]),
        ("[/x]", []),
        ("(*\\", []),
    ],
)
async def test_search_finds_entries_in_all_the_groups(small_vault, text, found):
    async with open_browser(small_vault) as (app, _):
        assert isinstance(app.screen, VaultBrowserScreen)
        app.screen.search_input().value = text
        await wait_until(lambda: entry_titles(app) == found)
        assert entry_titles(app) == found


async def test_enter_on_a_group_shows_its_entries_after_a_search(small_vault):
    async with open_browser(small_vault) as (app, pilot):
        await pilot.press("escape", "slash", "b", "1", "enter")
        app.screen.query_one(GroupTree).focus()
        await pilot.pause()
        await pilot.press("enter", "enter")  # go inside the groups, then choose "A"
        await pilot.pause()

        selected = app.screen.query_one(GroupTree).selected_group
        assert selected is not None and selected.name == "A"
        assert (list_title(app), entry_titles(app)) == ("A", ["a0", "a1"])


async def test_the_entry_list_can_get_the_focus_while_it_loads(small_vault):
    async with open_browser(small_vault) as (app, pilot):
        for short_wait in range(12):  # tab arrives a bit later each time
            app.screen.query_one(GroupTree).focus()
            await pilot.pause()
            press_together(app, "down" if short_wait % 2 == 0 else "up")
            for _ in range(short_wait):
                await asyncio.sleep(0)
            press_together(app, "tab", "tab", "tab")  # after the two buttons
            await pilot.pause(0.05)

            assert app.focused is not None and app.focused.id == "entries"


@pytest.fixture
def vault_with_bin(kp, small_vault):
    """A and B, with C (c0) in the recycle bin."""
    kp.trash_group(kp.find_groups(name="C", first=True))
    kp.save()
    return small_vault


async def open_recycle_bin(app, pilot) -> None:
    app.screen.query_one(RecycleBinButton).focus()
    await pilot.press("enter")
    await pilot.pause()


def deleted_titles(app) -> list[str] | None:
    """What the recycle bin shows. None if it is not on the screen."""
    if not app.screen.query_one(RecycleBinView).display:
        return None
    return [title_of(row.item) for row in app.screen.query(DeletedRow)]


def bin_looks_open(app) -> bool:
    return app.screen.query_one(RecycleBinButton).has_class("-open")


async def test_the_recycle_bin_has_a_button_and_not_a_row(vault_with_bin):
    async with open_browser(vault_with_bin) as (app, pilot):
        assert row_titles(app) == ["All", "A", "B"]
        assert text_of(app, "#recycle-bin-count") == "1"
        app.screen.query_one(GroupTree).index = 0
        await pilot.pause()
        assert entry_titles(app) == ["a0", "a1", "b0", "b1"]


@pytest.mark.parametrize("how", ["keyboard", "mouse"])
async def test_the_button_opens_the_recycle_bin(vault_with_bin, how):
    async with open_browser(vault_with_bin) as (app, pilot):
        if how == "keyboard":
            await open_recycle_bin(app, pilot)
        else:
            await pilot.click(RecycleBinButton)
            await pilot.pause()
        assert deleted_titles(app) == ["C"]
        assert bin_looks_open(app)
        assert app.focused is not None and app.focused.id == "deleted-items"

        app.screen.query_one(GroupTree).index = 2
        await pilot.pause()
        assert (list_title(app), entry_titles(app)) == ("B", ["b0", "b1"])
        assert not bin_looks_open(app)
        assert deleted_titles(app) is None


async def test_new_group_works_with_the_keyboard(small_vault):
    async with open_browser(small_vault) as (app, pilot):
        await pilot.press("escape")
        app.screen.query_one(GroupTree).focus()
        await pilot.press("j")
        assert isinstance(app.focused, NewGroupButton)
        await pilot.press("j")
        assert isinstance(app.focused, RecycleBinButton)
        await pilot.press("k", "enter")
        await pilot.pause()
        assert isinstance(app.screen, CreateGroupScreen)


async def test_a_vault_without_recycle_bin(small_vault):
    async with open_browser(small_vault) as (app, pilot):
        assert text_of(app, "#recycle-bin-count") == "0"
        await open_recycle_bin(app, pilot)
        assert deleted_titles(app) == []


async def test_the_recycle_bin_stays_open(vault_with_bin):
    """After a search, and after creating a group."""
    async with open_browser(vault_with_bin) as (app, pilot):
        assert isinstance(app.screen, VaultBrowserScreen)
        await open_recycle_bin(app, pilot)
        for text in ("b1", ""):
            app.screen.search_input().value = text
            await pilot.pause()
        assert deleted_titles(app) == ["C"]

        await create_group(app, pilot, "New")
        assert row_titles(app) == ["All", "A", "B", "New"]
        assert deleted_titles(app) == ["C"]
        assert bin_looks_open(app)


async def test_the_recycle_bin_opened_just_after_choosing_a_group(vault_with_bin):
    async with open_browser(vault_with_bin) as (app, pilot):
        assert isinstance(app.screen, VaultBrowserScreen)
        app.screen.query_one(GroupTree).index = 2
        await app.screen.action_open_recycle_bin()
        await pilot.pause()
        assert deleted_titles(app) == ["C"]


@pytest.mark.parametrize("seed", range(4))
async def test_the_groups_and_entries_shown_always_match_the_vault(small_vault, seed):
    choose = random.Random(seed)
    async with open_browser(small_vault) as (app, pilot):
        tree = app.screen.query_one(GroupTree)
        for step in range(3):
            tree.focus()
            await pilot.pause()
            await pilot.press(*choose.choices(["down", "up", "l", "h"], k=12))
            group = tree.selected_group
            await create_group(app, pilot, f"new {step}")

            root = root_of(small_vault)
            assert session_of(app).opened_vault.root == root
            if group is not None and tree.selected_group is not None:
                assert tree.selected_group.id == group.id

        root = root_of(small_vault)
        assert tree.selected_row is not None
        assert row_titles(app) == ["All", *visible_names(tree, root.sub_groups)]
        assert entry_titles(app) == [e.title for e in tree.selected_row.entries]


def visible_names(tree: GroupTree, groups) -> list[str]:
    open_ids = {row.group.id for row in tree.query(GroupRow) if row.is_open}
    shown = []
    for group in groups:
        shown.append(group.name)
        if group.id in open_ids:
            shown += visible_names(tree, group.sub_groups)
    return shown


async def test_the_rows_of_a_long_list_are_filled_when_they_are_seen(kp, empty_vault):
    for number in range(100):
        kp.add_entry(kp.root_group, f"entry {number}", "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        rows = app.screen.query_one("#entries").children
        assert len(rows) == 100
        assert rows[0].query("Label") and not rows[99].query("Label")

        await pilot.press("G")
        await pilot.pause()
        assert str(rows[99].query_one(".entry--title").render()) == "entry 99"


async def test_only_the_rows_that_change_are_drawn_again(kp, empty_vault):
    for title in ("a", "b", "c"):
        kp.add_entry(kp.root_group, title, "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, _pilot):
        entry_list = app.screen.query_one("EntryList")
        a, b, c = app.screen.query("EntryRow")

        changed = replace(b.entry, title="B")
        await entry_list.show("All", [a.entry, changed, c.entry])
        assert entry_titles(app) == ["a", "B", "c"]
        rows = list(app.screen.query("EntryRow"))
        assert (rows[0], rows[2]) == (a, c)

        await entry_list.show("All", [c.entry])
        assert list(app.screen.query("EntryRow")) == [c]
