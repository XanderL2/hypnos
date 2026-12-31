"""Closing the window of an entry never loses what you wrote without asking."""

import asyncio
from typing import Any

import pytest
from helpers import (
    click,
    entries_of,
    messages,
    open_browser,
    press_together,
    read_file,
    save,
    text_of,
    type_together,
)
from textual import events

from features.entries.presentation.create_entry_screen import CreateEntryScreen
from features.entries.presentation.discard_changes_screen import DiscardChangesScreen
from features.entries.presentation.edit_entry_screen import EditEntryScreen
from features.unlock_vault import UnlockVaultScreen
from features.vault_browser import VaultBrowserScreen


@pytest.fixture
def vault(kp, empty_vault):
    work = kp.add_group(kp.root_group, "Work")
    kp.add_group(kp.root_group, "Mail")
    kp.add_entry(work, "Webmail", "ana", "made-up-secret", notes="one\r\ntwo")
    kp.add_entry(kp.root_group, "Loose", "ana", "made-up-secret")
    kp.save()
    return empty_vault


def find(app, selector: str) -> Any:
    return app.screen.query_one(selector)


def title_of(window) -> Any:
    return window.query_one("#title")


async def open_window(app, pilot, key="i") -> None:
    app.screen.query_one("GroupTree").index = 1  # Work
    await pilot.pause()
    app.screen.query_one("EntryList").enter()
    await pilot.press(key)
    await pilot.pause()
    assert isinstance(app.screen, (CreateEntryScreen, EditEntryScreen))


WAYS_TO_CLOSE = [
    ["escape", "escape"],
    ["escape", "q"],
    ["escape", "colon", "q", "enter"],
    ["escape", "colon", *"quit", "enter"],
    ["cancel"],
]


async def close(app, pilot, way) -> None:
    if way == ["cancel"]:
        find(app, "#cancel").press()
    else:
        await pilot.press(*way)
    await pilot.pause(0.6)


@pytest.mark.parametrize("key", ["o", "i"])
@pytest.mark.parametrize("way", WAYS_TO_CLOSE, ids=" ".join)
async def test_it_asks_before_losing_the_changes(vault, way, key):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot, key)
        window = app.screen
        await pilot.press("X")
        await close(app, pilot, way)
        assert isinstance(app.screen, DiscardChangesScreen)

        await pilot.press("enter")  # the button with the focus is the safe one
        await pilot.pause()
        assert app.screen is window
        assert title_of(window).value.endswith("X")

        app.start_editing(window.query_one("#title"))
        await close(app, pilot, way)
        find(app, "#discard").press()
        await pilot.pause()
        assert isinstance(app.screen, VaultBrowserScreen)
        assert app.focused is find(app, "#entries")
    assert vault.read_bytes() == before


@pytest.mark.parametrize("key", ["o", "i"])
@pytest.mark.parametrize("way", WAYS_TO_CLOSE, ids=" ".join)
async def test_without_changes_it_closes_at_once(vault, way, key):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot, key)
        await pilot.press("X", "backspace")
        await close(app, pilot, way)
        assert isinstance(app.screen, VaultBrowserScreen)


@pytest.mark.parametrize(
    "name", ["title", "username", "password", "url", "notes", "expires", "group"]
)
async def test_every_box_counts_as_a_change(vault, name):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        box = find(app, f"#{name}")
        if name == "group":
            box.value = next(id for _, id in box._options if id != box.value)
        elif name == "notes":
            box.text = "new"
        else:
            box.value = "2"
        await pilot.press("escape", "escape")
        await pilot.pause()
        assert isinstance(app.screen, DiscardChangesScreen)


async def test_after_saving_it_does_not_ask(vault):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X")
        await save(pilot)
        assert isinstance(app.screen, VaultBrowserScreen)
        assert messages(app) == ["Entry saved!"]


async def test_the_question_can_be_closed_with_q_and_esc(vault):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        window = app.screen
        await pilot.press("X", "escape")
        for key in ("escape", "q"):
            await pilot.press("escape")
            await pilot.pause()
            assert isinstance(app.screen, DiscardChangesScreen)
            await pilot.press(key)
            await pilot.pause(0.6)
            assert app.screen is window


async def test_very_fast_keys_never_discard(vault):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        window = app.screen
        type_together(app, "X", *["escape"] * 6, "enter")
        await pilot.pause(0.5)
        assert window in app.screen_stack
        assert title_of(window).value == "WebmailX"


@pytest.mark.parametrize("seconds", [0, 0.02, 0.03, 0.05, 0.08, 0.12])
async def test_keys_while_the_app_closes(vault, seconds):
    """The app closes with keys that did not run yet. It must not show an error."""
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        type_together(app, "X", *["escape"] * 6, "enter")
        await asyncio.sleep(seconds)


# ── Locking ────────────────────────────────────────────────────────


@pytest.mark.parametrize("on_top", [None, "question_mark", "settings"])
async def test_ctrl_l_asks_too(vault, on_top):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X")
        if on_top == "question_mark":
            await pilot.press("escape", "question_mark")
        elif on_top == "settings":
            await pilot.press("escape", "colon", *"set", "enter")
        await pilot.pause()
        top = app.screen
        press_together(app, "ctrl+l", "ctrl+l", "ctrl+l")
        await pilot.pause()
        assert isinstance(app.screen, DiscardChangesScreen)
        assert "lock" in str(find(app, "#discard").label)
        assert app.vault_session is not None

        await pilot.press("escape")
        await pilot.pause()
        assert app.screen is top

        await pilot.press("ctrl+l")
        await pilot.pause()
        await pilot.click("#discard")
        await pilot.pause()
        assert isinstance(app.screen, UnlockVaultScreen)
        assert app.vault_session is None
        assert not any(isinstance(s, EditEntryScreen) for s in app.screen_stack)
    assert "WebmailX" not in [e.title for e in entries_of(read_file(vault))]


async def test_after_cancelling_the_lock_you_keep_typing(vault):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X", "ctrl+l", "escape", "Y")
        await pilot.pause()
        assert find(app, "#title").value == "WebmailXY"


async def test_without_changes_ctrl_l_locks_at_once(vault):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("ctrl+l")
        await pilot.pause()
        assert isinstance(app.screen, UnlockVaultScreen)


async def test_the_question_is_complete_in_a_small_terminal(vault):
    async with open_browser(vault, size=(40, 12)) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X", "ctrl+l")
        await pilot.pause()
        assert text_of(app, "#question") == "Discard your changes?"
        window = app.screen.query_one("#discard-changes").region
        for button in ("#cancel", "#discard"):
            assert window.contains_region(app.screen.query_one(button).region)


@pytest.mark.parametrize("symbol", ["colon", "slash"])
async def test_the_prompt_closes_when_locking_asks(vault, symbol):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X", "escape", symbol, "w", "ctrl+l", "escape")
        await pilot.pause()
        assert not find(app, "AppFooter").prompt_is_open
        await pilot.press("colon", "w", "enter")
        await pilot.pause()
        assert messages(app) == ["Entry saved!"]


@pytest.mark.parametrize("on_top", [[], ["question_mark"]])
async def test_ctrl_l_changes_the_question(vault, on_top):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("X", "escape", "escape", *on_top, "ctrl+l")
        await pilot.pause()
        questions = [s for s in app.screen_stack if isinstance(s, DiscardChangesScreen)]
        assert questions == [app.screen]
        assert questions[0].before_locking
        find(app, "#discard").press()
        await pilot.pause()
        assert app.vault_session is None


@pytest.mark.parametrize("command", ["help", "set"])
async def test_after_a_command_window_the_shortcuts_are_not_text(vault, command):
    """`:w` was written in the password, and the enter saved it."""
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        await pilot.press("escape")
        find(app, "#password").focus()
        await pilot.press("colon", *command, "enter", "escape")
        await pilot.pause()
        assert not app.is_editing()
        await pilot.press("colon", "w", "enter")
        await pilot.pause()
    assert vault.read_bytes() == before


# ── Before the app has answered ────────────────────────────────────


@pytest.mark.parametrize("box", ["title", "notes"])
@pytest.mark.parametrize("keys", [["ctrl+l"], ["escape", "escape"]])
async def test_a_paste_just_before_closing_counts(vault, box, keys):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        app.start_editing(find(app, f"#{box}"))
        await pilot.pause()
        app.post_message(events.Paste("pasted"))
        type_together(app, *keys)
        await pilot.pause(0.3)
        assert isinstance(app.screen, DiscardChangesScreen)


@pytest.mark.parametrize("way", ["enter", "click"])
@pytest.mark.parametrize("keys", [["ctrl+l"], ["escape", "escape"]])
async def test_a_group_chosen_just_before_closing_counts(vault, way, keys):
    async with open_browser(vault) as (app, pilot):
        await open_window(app, pilot)
        window: Any = app.screen
        await pilot.press("escape")
        find(app, "#group").focus()
        await pilot.press("enter", "g")
        options: Any = app.focused
        await pilot.pause()
        if way == "enter":
            assert options.highlighted == 0
            type_together(app, "G", "enter", *keys)
        else:
            region = options.region
            click(app, region.x + 3, region.y + 2)
            type_together(app, *keys)
        await pilot.pause(0.3)
        assert window in app.screen_stack
        assert window.has_changes
