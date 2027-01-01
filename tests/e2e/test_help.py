"""The window with the keyboard shortcuts."""

from collections.abc import Callable
from typing import Any

import pytest
from helpers import (
    entries_of,
    messages,
    open_browser,
    read_file,
    text_of,
    type_together,
)

from features.entries.presentation.create_entry_screen import CreateEntryScreen
from features.entries.presentation.delete_entry_screen import DeleteEntryScreen
from features.entries.presentation.edit_entry_screen import EditEntryScreen
from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.groups.presentation.delete_group_screen import DeleteGroupScreen
from features.groups.presentation.rename_group_screen import RenameGroupScreen
from features.help import HelpScreen
from features.help.presentation.help_screen import SHORTCUT_GROUPS
from features.recycle_bin.presentation.delete_forever_screen import DeleteForeverScreen
from features.settings import SettingsScreen
from features.unlock_vault import UnlockVaultScreen
from features.vault_browser import VaultBrowserScreen
from main import HypnosApp

NOT_IN_THE_HELP = {":", ":q", ":q!", ":quit", ":help"}


@pytest.fixture
def vault(kp, empty_vault):
    """Work (with Sub inside) has two entries, and the recycle bin one."""
    work = kp.add_group(kp.root_group, "Work")
    kp.add_group(work, "Sub")
    for name in ("one", "two"):
        notes = "a line\n" * 100
        kp.add_entry(work, name, f"user-{name}", f"password-{name}", notes=notes)
    kp.trash_entry(kp.add_entry(work, "old", "", ""))
    kp.save()
    return empty_vault


# ── What the help says is true ─────────────────────────────────────


def opens(screen: type) -> Callable[[Any], bool]:
    return lambda app: isinstance(app.screen, screen)


def row(app) -> int | None:
    return app.focused.index


def group_rows(app) -> int:
    return len(app.screen.query("GroupRow"))


def password_box(app):
    return app.screen.query_one("#password")


def titles(app) -> list[str | None]:
    return [entry.title for entry in entries_of(read_file(app.vault_path))]


# (group, keys, text): what to press, and what has to be true after each part
EFFECTS: dict[tuple[str, str, str], list[tuple[list[str], Callable[[Any], bool]]]] = {
    ("Navigation", "j k", "Move"): [
        (["j"], lambda app: row(app) == 1),
        (["k"], lambda app: row(app) == 0),
    ],
    ("Navigation", "enter", "Go inside"): [
        (["escape"], lambda app: not app.is_editing()),
        (["enter"], lambda app: app.is_editing()),
    ],
    ("Navigation", "esc", "Leave element"): [
        (["escape"], lambda app: not app.is_editing())
    ],
    ("Navigation", "gg G", "Top / bottom"): [
        (["G"], lambda app: row(app) == 1),
        (["g", "g"], lambda app: row(app) == 0),
    ],
    ("Navigation", "/", "Search"): [
        (["slash", *"two"], lambda app: len(app.screen.query("EntryRow")) == 1)
    ],
    ("Navigation", "q", "Close / back"): [(["q"], opens(UnlockVaultScreen))],
    ("Entries", "o", "New entry"): [(["o"], opens(CreateEntryScreen))],
    ("Entries", "i", "Edit"): [(["i"], opens(EditEntryScreen))],
    ("Entries", "y", "Copy password"): [
        (["y"], lambda app: app.copied.text == "password-one")
    ],
    ("Entries", "Y", "Copy username"): [
        (["Y"], lambda app: app.copied.text == "user-one")
    ],
    ("Entries", "v", "Show notes"): [
        (["v"], lambda app: "•" not in text_of(app, "EntryDetails #notes")),
        (["v"], lambda app: "•" in text_of(app, "EntryDetails #notes")),
    ],
    ("Entries", "V", "Show password"): [
        (["V"], lambda app: text_of(app, "EntryDetails #password") == "password-one"),
        (["V"], lambda app: "password" not in text_of(app, "EntryDetails #password")),
    ],
    ("Entries", "^d ^u", "Scroll details"): [
        (
            ["v", "ctrl+d"],
            lambda app: app.screen.query_one("EntryDetails").scroll_y > 0,
        ),
        (["ctrl+u"], lambda app: app.screen.query_one("EntryDetails").scroll_y == 0),
    ],
    ("Entries", "dd", "Delete"): [(["d", "d"], opens(DeleteEntryScreen))],
    ("Groups", "O", "New group"): [(["O"], opens(CreateGroupScreen))],
    ("Groups", "r", "Rename"): [(["r"], opens(RenameGroupScreen))],
    ("Groups", "dd", "Delete"): [(["d", "d"], opens(DeleteGroupScreen))],
    ("Groups", "l h", "Open / close"): [
        (["h"], lambda app: group_rows(app) == 1),
        (["l"], lambda app: group_rows(app) == 2),
    ],
    ("App", ":set", "Settings"): [([":", *"set", "enter"], opens(SettingsScreen))],
    ("App", "^l", "Lock vault"): [
        (
            ["ctrl+l"],
            lambda app: opens(UnlockVaultScreen)(app) and app.vault_session is None,
        )
    ],
    ("App", "?", "This help"): [(["question_mark"], opens(HelpScreen))],
    ("App", "q!", "Quit"): [(["q", "!"], lambda app: app.closed)],
    ("New / edit entry", "^g", "New password"): [
        (["ctrl+g"], lambda app: len(password_box(app).value) == 25)
    ],
    ("New / edit entry", "enter", "Save, in a box"): [
        (["X", "enter"], lambda app: "oneX" in titles(app))
    ],
    ("New / edit entry", "esc V", "Show password"): [
        (["escape", "V"], lambda app: not password_box(app).password),
        (["V"], lambda app: password_box(app).password),
    ],
    ("New / edit entry", "esc :w", "Save"): [
        (["X", "escape", ":", "w", "enter"], lambda app: "oneX" in titles(app))
    ],
    ("Recycle bin", "0", "Open"): [
        (["0"], lambda app: app.screen.query_one("RecycleBinView").display)
    ],
    ("Recycle bin", "u", "Restore"): [
        (["u"], lambda app: messages(app) == ["«old» restored!"])
    ],
    ("Recycle bin", "dd", "Delete forever"): [(["d", "d"], opens(DeleteForeverScreen))],
    ("Recycle bin", "E", "Empty it"): [(["E"], opens(DeleteForeverScreen))],
}


async def go_to(place: str, app, pilot) -> None:
    app.screen.query_one("GroupTree").index = 1
    await pilot.pause()
    app.screen.query_one("EntryList").enter()
    await pilot.pause()
    if place == "Groups":
        app.start_editing(app.screen.query_one("GroupTree"))
    elif place == "New / edit entry":
        await pilot.press("i")
    elif place == "Recycle bin":
        await app.screen.action_open_recycle_bin()
    await pilot.pause()


@pytest.mark.parametrize("shortcut", EFFECTS, ids=" · ".join)
async def test_each_shortcut_does_what_the_help_says(
    vault, clipboard, monkeypatch, shortcut
):
    async with open_browser(vault, size=(120, 24)) as (app, pilot):
        test_app: Any = app
        test_app.vault_path, test_app.copied, test_app.closed = vault, clipboard, False
        await go_to(shortcut[0], app, pilot)
        if shortcut[2] == "Quit":
            monkeypatch.setattr(app, "exit", lambda: setattr(app, "closed", True))
        for keys, is_done in EFFECTS[shortcut]:
            assert shortcut[1] == "0" or not is_done(app)
            await pilot.press(*keys)
            await pilot.pause(0.6 if keys == ["q"] else 0.1)
            assert is_done(app)


def test_the_help_has_the_shortcuts_of_the_app_and_no_others():
    shown = [(title, *row) for title, rows in SHORTCUT_GROUPS for row in rows]
    assert set(shown) == set(EFFECTS)
    assert len(shown) == len(EFFECTS)

    keys = {key for _, keys, _ in shown for key in keys.split()}
    app_keys = {
        *HypnosApp.KEY_SEQUENCES,
        *(f":{name}" for name in HypnosApp.PROMPT_COMMANDS),
    }
    assert app_keys - keys == NOT_IN_THE_HELP


# ── How it looks ───────────────────────────────────────────────────


@pytest.mark.parametrize(
    "size",
    [(80, 24), (74, 24), (73, 50), (50, 50), (49, 60), (120, 39), (120, 40), (160, 50)],
)
async def test_every_shortcut_is_seen_complete(empty_vault, size):
    async with open_browser(empty_vault, size=size) as (app, pilot):
        await pilot.press("question_mark")
        await pilot.pause()
        window = app.screen.query_one("#shortcuts")
        for text in app.screen.query(".shortcut-key, .shortcut-text, .group-title"):
            assert window.content_region.contains_region(text.region)
            assert text.content_size.width >= len(str(text.render()))


async def test_the_columns_change_with_the_size(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("question_mark")
        for width, columns in ((40, 1), (60, 2), (100, 3)):
            await pilot.resize_terminal(width, 40)
            await pilot.pause()
            lefts = {group.region.x for group in app.screen.query(".group")}
            assert len(lefts) == columns


@pytest.mark.parametrize("size", [(80, 19), (80, 13), (60, 24), (40, 12)])
@pytest.mark.parametrize("keys", [["G"], ["j"] * 60])
async def test_a_small_terminal_can_reach_the_last_shortcut(empty_vault, size, keys):
    async with open_browser(empty_vault, size=size) as (app, pilot):
        await pilot.press("question_mark")
        await pilot.pause()
        await pilot.press(*keys)
        await pilot.pause(0.6)
        last = app.screen.query(".shortcut-text").last().region
        assert 0 <= last.y < app.screen.query_one("AppFooter").region.y

        await pilot.press("slash", "e")  # the box is seen again
        await pilot.pause()
        assert app.screen.query_one("#filter").region.y >= 0


# ── The filter ─────────────────────────────────────────────────────


async def results(app, pilot, text: str) -> list[str]:
    app.screen.query_one("#filter").value = text
    await pilot.pause()
    return [
        shortcut.name
        for group in app.screen.query("#groups .group")
        for shortcut in group.query(".shortcut")
        if group.display and shortcut.display
    ]


async def test_the_filter(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("question_mark")
        await pilot.pause()
        assert await results(app, pilot, "rename group") == ["r rename"]
        assert await results(app, pilot, " Group  DELETE ") == ["dd delete"]
        assert await results(app, pilot, "/ search") == ["/ search"]
        assert len(await results(app, pilot, "recycle")) == 4
        assert "j k move" not in await results(app, pilot, "n")  # from «Navigation»

        no_results = app.screen.query_one("#no-results")
        assert not no_results.display
        assert await results(app, pilot, "[red]") == []
        assert no_results.display
        assert len(await results(app, pilot, "")) == len(EFFECTS)
        assert not no_results.display


# ── The window under it ────────────────────────────────────────────


@pytest.mark.parametrize("place", ["Entries", "Groups", "Recycle bin"])
async def test_closing_the_help_goes_back_inside_the_same_list(vault, place):
    async with open_browser(vault) as (app, pilot):
        await go_to(place, app, pilot)
        inside = app.focused
        await pilot.press("question_mark", "escape")
        await pilot.pause()
        assert app.focused is inside
        assert app.is_editing()

        await pilot.press("escape", "question_mark", "escape")
        await pilot.pause()
        assert not app.is_editing()  # it was outside


async def test_after_editing_an_entry_you_are_still_in_the_list(vault, clipboard):
    async with open_browser(vault) as (app, pilot):
        await go_to("Entries", app, pilot)
        await pilot.press("i", "X", "enter")
        await pilot.pause()
        await pilot.press("j", "y")
        await pilot.pause()
        assert clipboard.text == "password-two"


async def test_another_key_in_the_middle_is_not_a_dd(vault):
    async with open_browser(vault) as (app, pilot):
        await go_to("Entries", app, pilot)
        type_together(app, "d", "j", "d")
        await pilot.pause(0.2)
        assert isinstance(app.screen, VaultBrowserScreen)


@pytest.mark.parametrize("key", ["o", "i", "O", "r"])
async def test_what_is_typed_while_a_window_opens_is_not_lost(vault, key):
    async with open_browser(vault) as (app, pilot):
        await go_to("Entries", app, pilot)
        type_together(app, key, *"XYZ")
        await pilot.pause(0.2)
        box: Any = app.focused
        assert box.value.endswith("XYZ")


async def test_the_ends_of_an_open_dropdown(vault):
    async with open_browser(vault) as (app, pilot):
        await pilot.press("o", "escape")
        app.screen.query_one("#group").focus()
        await pilot.press("enter", "G")
        await pilot.pause()
        options: Any = app.focused
        assert options.highlighted == options.option_count - 1
        await pilot.press("g", "g")
        assert options.highlighted == 0
