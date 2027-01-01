"""Copy the password (y) and the username (Y) of the selected entry."""

import os
import signal
import sys

import pytest
from helpers import (
    SAVE,
    click,
    messages,
    open_browser,
    press_together,
    type_together,
    wait_until,
)
from textual.widgets import Input

from core.base_app import system_clipboard
from main import HypnosApp


@pytest.mark.parametrize(
    ("key", "text", "notice"),
    [
        (
            "y",
            "s3cret-pässword",
            "Password copied! It will be removed from the clipboard in 20 seconds.",
        ),
        (
            "Y",
            "ana",
            "Username copied! It will be removed from the clipboard in 20 seconds.",
        ),
    ],
)
async def test_it_is_copied(vault_path, key, text, notice, clipboard):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press(key)
        assert clipboard.text == text
        assert messages(app) == [notice]


async def test_the_entry_that_is_selected_is_the_one_copied(kp, empty_vault, clipboard):
    kp.add_entry(kp.root_group, "a", "first", "")
    kp.add_entry(kp.root_group, "b", "second", "")
    kp.save()
    async with open_browser(empty_vault) as (_app, pilot):
        await pilot.press("j", "Y")
        assert clipboard.text == "second"


@pytest.mark.parametrize(("key", "name"), [("y", "password"), ("Y", "username")])
async def test_an_empty_text_does_not_replace_what_was_copied(
    kp, empty_vault, key, name, clipboard
):
    kp.add_entry(kp.root_group, "a", "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        clipboard.text = "before"
        await pilot.press(key)
        assert clipboard.text == "before"
        assert messages(app) == [f"This entry has no {name}."]


async def test_without_entries_there_is_nothing_to_copy(empty_vault, clipboard):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("EntryList").action_copy_password()
        await pilot.pause()
        assert clipboard.text == ""
        assert messages(app) == ["Choose an entry to copy."]


# ── Very fast keys ──────────────────────────────────────────


@pytest.fixture
def three_entries(kp, empty_vault):
    for name in ("a", "b", "c"):
        kp.add_entry(kp.root_group, name, f"user-{name}", f"password-{name}")
    kp.save()
    return empty_vault


@pytest.mark.parametrize(
    ("keys", "copied"),
    [
        (("down", "y"), "password-b"),
        (("down", "down", "up", "y"), "password-b"),
        (("j", "y"), "password-b"),
        (("G", "y"), "password-c"),
        (("G", "up", "y"), "password-b"),
        (("y", "down"), "password-a"),
        (("y", "j"), "password-a"),
    ],
)
async def test_the_entry_at_the_moment_of_the_key_is_copied(
    three_entries, keys, copied, clipboard
):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, *keys)
        await pilot.pause()
        assert clipboard.text == copied


async def test_the_clicked_entry_is_copied(three_entries, clipboard):
    async with open_browser(three_entries) as (app, pilot):
        row = app.screen.query("EntryRow .row--line")[2]
        click(app, *row.region.center)
        press_together(app, "y")
        await pilot.pause()
        assert clipboard.text == "password-c"
        assert app.screen.query_one("#entries").index == 2


async def test_moving_the_mouse_to_another_row_before_releasing_selects_nothing(
    three_entries,
):
    async with open_browser(three_entries) as (app, pilot):
        rows = app.screen.query("EntryRow .row--line")
        await pilot.mouse_down(rows[1])
        await pilot.mouse_up(rows[2])
        await pilot.pause()
        assert app.screen.query_one("#entries").index == 0


@pytest.mark.parametrize(
    ("key", "selector"), [("slash", "#search"), ("colon", "AppFooter Input")]
)
async def test_the_letters_after_opening_a_prompt_are_text(
    three_entries, key, selector, clipboard
):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, key, "y")
        await pilot.pause()
        assert app.screen.query_one(selector, Input).value == "y"
        assert clipboard.text == ""


async def test_the_result_of_a_search_is_copied(three_entries, clipboard):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, "slash", "b", "enter", "y")
        await pilot.pause()
        assert app.screen.query_one("#search", Input).value == "b"
        assert clipboard.text == "password-b"


async def test_the_new_password_is_copied_just_after_saving_it(
    three_entries, clipboard
):
    async with open_browser(three_entries) as (app, pilot):
        app.screen.action_edit()
        await pilot.pause()
        app.screen.query_one("#password", Input).value = "new"
        await pilot.pause()
        type_together(app, *SAVE, "y")
        await pilot.pause()
        assert clipboard.text in ("new", "")  # empty while the list is drawn again
        await pilot.press("y")
        assert clipboard.text == "new"


# ── Leaks ──────────────────────────────────────────


async def test_the_copied_password_can_not_be_pasted_in_the_app_after_locking(
    vault_path, clipboard
):
    clipboard.is_broken = True  # then Textual copies it, and keeps it
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y", "ctrl+l")
        await pilot.pause()
        assert app.vault_session is None
        assert app.clipboard == ""


async def test_an_error_while_copying_does_not_have_the_password(
    vault_path, monkeypatch
):
    async with open_browser(vault_path) as (app, _pilot):

        def fail(*args, **options):
            raise RuntimeError

        monkeypatch.setattr(app, "copy_for_a_while", fail)
        entry_list = app.screen.query_one("EntryList")
        with pytest.raises(RuntimeError) as error:
            entry_list.action_copy_password()

        frames = [entry.frame.f_locals for entry in error.traceback][1:-1]
        assert frames
        assert "s3cret" not in repr([list(frame.values()) for frame in frames])


# ── Removed after a while ──────────────────────────────────────────


@pytest.fixture
def quick_clear(monkeypatch):
    monkeypatch.setattr(HypnosApp, "CLIPBOARD_SECONDS", 0.6)


@pytest.mark.usefixtures("quick_clear")
async def test_it_is_removed_after_a_while(vault_path, clipboard):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        assert clipboard.text != ""
        await pilot.pause(0.9)
        assert clipboard.text == ""


@pytest.mark.usefixtures("quick_clear")
async def test_copying_again_starts_the_time_again(vault_path, clipboard):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        await pilot.pause(0.4)
        await pilot.press("Y")
        await pilot.pause(0.4)
        assert clipboard.text == "ana"
        await pilot.pause(0.5)
        assert clipboard.text == ""


@pytest.mark.usefixtures("quick_clear")
async def test_what_the_user_copies_later_is_not_removed(vault_path, clipboard):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        clipboard.text = "from another program"
        await pilot.pause(0.9)
    assert clipboard.text == "from another program"


@pytest.mark.usefixtures("quick_clear")
async def test_an_empty_clipboard_is_not_an_error(vault_path, clipboard):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y")
        clipboard.text = ""
        await pilot.pause(0.9)
        assert app.is_running


@pytest.mark.usefixtures("quick_clear")
async def test_it_is_removed_after_locking_too(vault_path, clipboard):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y", "ctrl+l")
        assert app.vault_session is None
        await pilot.pause(0.9)
        assert clipboard.text == ""


async def test_it_is_removed_when_the_app_closes(vault_path, clipboard):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        assert clipboard.text != ""
    assert clipboard.text == ""


async def test_closing_without_copying_does_not_touch_the_clipboard(
    vault_path, clipboard
):
    clipboard.text = "from another program"
    async with open_browser(vault_path):
        pass
    assert clipboard.text == "from another program"


@pytest.mark.usefixtures("quick_clear")
async def test_without_a_clipboard_the_terminal_copies_it(vault_path, clipboard):
    clipboard.is_broken = True
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("Y")
        assert app.clipboard == "ana"
        await pilot.pause(0.9)
        assert app.clipboard == ""


# ── When something fails ──────────────────────────────────────────


@pytest.fixture
def sent_to_terminal(monkeypatch):
    """The texts that Textual asks the terminal to copy."""
    texts = []
    copy = HypnosApp.copy_to_clipboard

    def copy_and_save(app, text):
        texts.append(text)
        copy(app, text)

    monkeypatch.setattr(HypnosApp, "copy_to_clipboard", copy_and_save)
    return texts


@pytest.mark.usefixtures("quick_clear")
@pytest.mark.parametrize("name", ["paste", "clear"])
async def test_it_tries_again_if_the_clipboard_is_busy(
    vault_path, clipboard, monkeypatch, name
):
    monkeypatch.setattr(HypnosApp, "CLEAR_AGAIN_SECONDS", 0.1)
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        clipboard.fail_next = [name, name]
        await pilot.pause(1.2)
        assert clipboard.fail_next == []
        assert clipboard.text == ""


@pytest.mark.usefixtures("quick_clear")
async def test_it_says_if_it_can_not_be_cleared(vault_path, clipboard, monkeypatch):
    monkeypatch.setattr(HypnosApp, "CLEAR_AGAIN_SECONDS", 0.01)
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y")
        clipboard.fail_next = ["clear"] * 11
        await pilot.pause(1.2)
        assert "could not be cleared" in messages(app)[-1]
        assert clipboard.text != ""
    assert clipboard.text == ""  # the last try, when closing


async def test_closing_tries_again_if_the_clipboard_is_busy(vault_path, clipboard):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        clipboard.fail_next = ["paste", "clear"]
    assert clipboard.text == ""


@pytest.mark.usefixtures("quick_clear")
async def test_the_first_copy_is_removed_if_the_second_one_fails(
    vault_path, clipboard, sent_to_terminal
):
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y")
        clipboard.fail_next = ["copy"]
        await pilot.press("Y")
        assert sent_to_terminal == ["ana"]
        await pilot.pause(0.9)
        assert clipboard.text == ""
        assert sent_to_terminal == ["ana", " "]


@pytest.mark.usefixtures("quick_clear")
async def test_the_terminal_is_cleared_if_only_the_first_copy_was_there(
    vault_path, clipboard, sent_to_terminal
):
    async with open_browser(vault_path) as (app, pilot):
        clipboard.fail_next = ["copy"]
        await pilot.press("y", "Y")
        await pilot.pause(0.9)
        assert sent_to_terminal == ["s3cret-pässword", " "]
        assert clipboard.text == app.clipboard == ""


@pytest.mark.usefixtures("quick_clear")
async def test_what_the_user_copies_in_the_app_is_not_removed(
    vault_path, clipboard, sent_to_terminal
):
    clipboard.is_broken = True
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y")
        app.copy_to_clipboard("of the user")
        await pilot.pause(0.9)
        assert app.clipboard == "of the user"
        assert sent_to_terminal[-1] == "of the user"


@pytest.mark.usefixtures("quick_clear")
async def test_the_terminal_is_cleared_after_locking(
    vault_path, clipboard, sent_to_terminal
):
    clipboard.is_broken = True
    async with open_browser(vault_path) as (_app, pilot):
        await pilot.press("y", "ctrl+l")
        await pilot.pause(0.9)
        assert sent_to_terminal[-1] == " "


async def test_an_unexpected_error_of_the_library_does_not_close_the_app(
    vault_path, monkeypatch
):
    def fail(*args):
        raise RuntimeError

    monkeypatch.setattr(system_clipboard.copykitten, "copy", fail)
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("Y")
        assert app.clipboard == "ana"


async def test_the_app_works_without_the_library(vault_path, monkeypatch):
    monkeypatch.setattr(system_clipboard, "copykitten", None)
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("Y")
        assert app.clipboard == "ana"


@pytest.mark.usefixtures("quick_clear")
async def test_a_late_end_of_the_first_copy_does_not_remove_the_second(
    vault_path, clipboard
):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y")
        first = app._copy_number
        await pilot.press("Y")
        app._end_copy(first)
        assert clipboard.text == "ana"


@pytest.mark.usefixtures("quick_clear")
async def test_other_line_ends_are_still_our_text(kp, empty_vault, clipboard):
    kp.add_entry(kp.root_group, "a", "", "one\ntwo")
    kp.save()
    async with open_browser(empty_vault) as (_app, pilot):
        await pilot.press("y")
        clipboard.text = "one\r\ntwo"
        await pilot.pause(0.9)
        assert clipboard.text == ""


async def test_the_copied_username_can_be_pasted_in_the_app(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("Y", "slash", "ctrl+v")
        await pilot.pause()
        assert app.screen.query_one("#search", Input).value == "ana"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no such signals")
@pytest.mark.parametrize("name", ["SIGHUP", "SIGTERM"])
async def test_closing_the_terminal_clears_the_clipboard(vault_path, clipboard, name):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press("y")
        os.kill(os.getpid(), getattr(signal, name))
        await wait_until(lambda: app._exit and not clipboard.text)
        assert clipboard.text == ""
        assert app._exit
