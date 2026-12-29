"""Copy the password (y) and the username (Y) of the selected entry."""

import pytest
from helpers import click, messages, open_browser, press_together
from textual.widgets import Input


@pytest.mark.parametrize(
    ("key", "text", "notice"),
    [
        ("y", "s3cret-pässword", "Password copied!"),
        ("Y", "ana", "Username copied!"),
    ],
)
async def test_it_is_copied(vault_path, key, text, notice):
    async with open_browser(vault_path) as (app, pilot):
        await pilot.press(key)
        assert app.clipboard == text
        assert messages(app) == [notice]


async def test_the_entry_that_is_selected_is_the_one_copied(kp, empty_vault):
    kp.add_entry(kp.root_group, "a", "first", "")
    kp.add_entry(kp.root_group, "b", "second", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("j", "Y")
        assert app.clipboard == "second"


@pytest.mark.parametrize(("key", "name"), [("y", "password"), ("Y", "username")])
async def test_an_empty_text_does_not_replace_what_was_copied(
    kp, empty_vault, key, name
):
    kp.add_entry(kp.root_group, "a", "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        app.copy_to_clipboard("before")
        await pilot.press(key)
        assert app.clipboard == "before"
        assert messages(app) == [f"This entry has no {name}."]


async def test_without_entries_there_is_nothing_to_copy(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("EntryList").action_copy_password()
        await pilot.pause()
        assert app.clipboard == ""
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
    three_entries, keys, copied
):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, *keys)
        await pilot.pause()
        assert app.clipboard == copied


async def test_the_clicked_entry_is_copied(three_entries):
    async with open_browser(three_entries) as (app, pilot):
        row = app.screen.query("EntryRow .row--line")[2]
        click(app, *row.region.center)
        press_together(app, "y")
        await pilot.pause()
        assert app.clipboard == "password-c"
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
    three_entries, key, selector
):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, key, "y")
        await pilot.pause()
        assert app.screen.query_one(selector, Input).value == "y"
        assert app.clipboard == ""


async def test_the_result_of_a_search_is_copied(three_entries):
    async with open_browser(three_entries) as (app, pilot):
        press_together(app, "slash", "b", "enter", "y")
        await pilot.pause()
        assert app.screen.query_one("#search", Input).value == "b"
        assert app.clipboard == "password-b"


async def test_the_new_password_is_copied_just_after_saving_it(three_entries):
    async with open_browser(three_entries) as (app, pilot):
        app.screen.action_edit()
        await pilot.pause()
        app.screen.query_one("#password", Input).value = "new"
        await pilot.pause()
        press_together(app, "ctrl+s", "y")
        await pilot.pause()
        assert app.clipboard in ("new", "")  # empty while the list is drawn again
        await pilot.press("y")
        assert app.clipboard == "new"


# ── Leaks ──────────────────────────────────────────


async def test_the_copied_password_can_not_be_pasted_in_the_app_after_locking(
    vault_path,
):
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

        monkeypatch.setattr(app, "copy_to_clipboard", fail)
        entry_list = app.screen.query_one("EntryList")
        with pytest.raises(RuntimeError) as error:
            entry_list.action_copy_password()

        frames = [entry.frame.f_locals for entry in error.traceback][1:-1]
        assert frames
        assert "s3cret" not in repr([list(frame.values()) for frame in frames])
