"""The screen of an open vault in the real app."""

import asyncio
import random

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
)

from features.vault_browser import VaultBrowserScreen
from features.vault_browser.presentation.components.groups.group_rows import GroupRow
from features.vault_browser.presentation.components.groups.group_tree import GroupTree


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
    async with open_browser(small_vault) as (app, pilot):
        assert isinstance(app.screen, VaultBrowserScreen)
        app.screen.search_input().value = text
        await pilot.pause()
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
            press_together(app, "tab")
            await pilot.pause(0.05)

            assert app.focused is not None and app.focused.id == "entries"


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
