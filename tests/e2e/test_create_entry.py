"""The "New entry" window in the real app."""

import asyncio
from datetime import date, timedelta

import pytest
from helpers import (
    click,
    entries_of,
    entry_titles,
    messages,
    open_browser,
    press_together,
    read_file,
    root_of,
    session_of,
    text_of,
)
from textual import events
from textual.widgets import Input, Select, TextArea

from features.entries.presentation.create_entry_screen import CreateEntryScreen
from features.vault_browser import VaultBrowserScreen


async def open_window(app, pilot) -> CreateEntryScreen:
    app.screen.action_new_entry()
    await pilot.pause()
    assert isinstance(app.screen, CreateEntryScreen)
    return app.screen


async def fill(app, pilot, notes="", group_id=None, **texts) -> None:
    """Open the window and write in the boxes with these ids."""
    window = await open_window(app, pilot)
    for name, text in texts.items():
        window.query_one(f"#{name}", Input).value = text
    window.query_one("#notes", TextArea).text = notes
    if group_id is not None:
        window.query_one("#group", Select).value = group_id
    await pilot.pause()


async def save(pilot) -> None:
    await pilot.press("ctrl+s")
    await pilot.pause()


async def test_all_the_data_is_in_the_list_and_in_the_file(kp, empty_vault):
    work = kp.add_group(kp.root_group, "Work").uuid
    kp.save()
    expires = date.today() + timedelta(days=30)

    async with open_browser(empty_vault) as (app, pilot):
        await fill(
            app,
            pilot,
            title=" Bank ",
            username="ana",
            password=" p[ä]$$ 日本 ",
            url="https://bank.test",
            notes="one\n\ttwo\n",
            expires=expires.isoformat(),
            group_id=work,
        )
        await save(pilot)

        assert messages(app) == ["Entry created!"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert entry_titles(app) == ["Bank"]

    [entry] = root_of(empty_vault).sub_groups[0].entries
    assert (entry.title, entry.username, entry.url) == (
        "Bank",
        "ana",
        "https://bank.test",
    )
    assert entry.password == " p[ä]$$ 日本 "
    assert entry.notes == "one\n\ttwo\n"
    assert entry.expires_on == expires
    assert entry.modified_at is not None


async def test_two_entries_can_have_the_same_title_and_username(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        mail = session_of(app).opened_vault.root.sub_groups[0].id
        await fill(app, pilot, title="Webmail", username="ana", group_id=mail)
        await save(pilot)

    assert [e.title for e in entries_of(read_file(vault_path))] == ["Webmail"] * 2


@pytest.mark.parametrize(
    ("texts", "message"),
    [
        ({"title": " \u200b "}, "Write a title for the entry."),
        (
            {"title": "A", "password": "a\x07b"},
            "There are characters that can't be used: password.",
        ),
        (
            {"title": "A", "expires": "31/01/2099"},
            "Write the expiry date like 2027-01-31.",
        ),
        (
            {"title": "A", "expires": "0001-01-01"},
            "The expiry date has to be after today.",
        ),
        (
            {"title": "A", "expires": "9999-12-31"},
            "Leave the expiry date empty if it never expires.",
        ),
        (
            {"title": "A", "password": "x" * 1_000_001},
            "This text is too long: password.",
        ),
    ],
)
async def test_wrong_data_is_refused(empty_vault, texts, message):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, **texts)
        await save(pilot)

        assert messages(app) == [message]
        assert isinstance(app.screen, CreateEntryScreen)
    assert root_of(empty_vault).entries == []


async def test_nothing_changes_if_the_entry_can_not_be_saved(empty_vault):
    folder = empty_vault.parent
    async with open_browser(empty_vault) as (app, pilot):
        before = session_of(app).kp.xml()
        await fill(app, pilot, title="New")
        folder.chmod(0o500)
        try:
            await save(pilot)
        finally:
            folder.chmod(0o700)

        assert "could not be saved" in messages(app)[0]
        assert session_of(app).kp.xml() == before

        await save(pilot)  # try again, now it can be saved
        assert [e.title for e in root_of(empty_vault).entries] == ["New"]


async def test_changes_of_another_program_are_not_lost(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        other = read_file(empty_vault)
        other.add_entry(other.root_group, "From KeePass", "", "")
        other.save()

        await fill(app, pilot, title="New")
        await save(pilot)

        assert "Another program changed this vault" in messages(app)[0]
        assert [e.title for e in root_of(empty_vault).entries] == ["From KeePass"]


async def test_saving_twice_creates_only_one_entry(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New")
        press_together(app, "ctrl+s", "ctrl+s", "enter")
        await asyncio.sleep(0.5)

        assert [e.title for e in root_of(empty_vault).entries] == ["New"]
        assert isinstance(app.screen, VaultBrowserScreen)


async def test_quotes_can_be_used_in_every_text(empty_vault):
    text = """The "best" 'bank'"""
    async with open_browser(empty_vault) as (app, pilot):
        await fill(
            app, pilot, title=text, username=text, password=text, url=text, notes=text
        )
        await save(pilot)

    [entry] = root_of(empty_vault).entries
    assert {entry.title, entry.username, entry.password, entry.url, entry.notes} == {
        text
    }


@pytest.mark.parametrize("box", ["password", "notes"])
async def test_what_is_typed_just_before_saving_is_saved(empty_vault, box):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New")
        app.start_editing(app.screen.query_one(f"#{box}"))
        await pilot.pause()
        for key in ("a", "b", "ctrl+s"):
            event = events.Key(key, key if len(key) == 1 else None)
            event.set_sender(app)
            app.post_message(event)
        await asyncio.sleep(0.5)

        assert messages(app) == ["Entry created!"]

    [entry] = root_of(empty_vault).entries
    assert getattr(entry, box) == "ab"


async def test_the_notes_do_not_change_in_normal_mode(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        window = await open_window(app, pilot)
        notes = window.query_one("#notes", TextArea)
        app.start_editing(notes)
        await pilot.press(*"codes", "escape", "ctrl+z", "x", "ctrl+u")

        assert notes.text == "codes"


async def test_the_wrong_date_can_be_seen(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="A", expires="bad")
        await save(pilot)

        assert app.screen.query_one("#expires").region.height > 0


async def test_the_group_can_be_found_by_its_name(kp, empty_vault):
    kp.add_group(kp.root_group, "Work")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        group = root_of(empty_vault).sub_groups[0].id
        await fill(app, pilot, group_id=group)
        await pilot.press("escape", "slash", *"work", "enter")
        await pilot.pause()

        assert app.focused.id == "group"


@pytest.mark.parametrize("size", [(80, 24), (40, 24)])
async def test_the_window_can_be_used_in_a_small_terminal(empty_vault, size):
    async with open_browser(empty_vault, size=size) as (app, pilot):
        window = await open_window(app, pilot)

        assert window.query_one("#title").size.width >= 10
        assert "Create" in text_of(app, "#pinned-keys")


@pytest.mark.parametrize("way", ["shortcut", "button"])
async def test_a_generated_password_is_saved(empty_vault, way):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New", password="old")
        if way == "shortcut":
            await pilot.press("ctrl+g")
        else:
            await pilot.click("#generate")
        await pilot.pause()

        box = app.screen.query_one("#password", Input)
        password = box.value
        assert len(password) == 25
        assert box.password  # it is still hidden
        assert not any(password in message for message in messages(app))
        await save(pilot)

    assert root_of(empty_vault).entries[0].password == password


@pytest.mark.parametrize("keys", [("Z", "Z"), ("backspace",), ("ctrl+u",)])
async def test_keys_just_before_generating_do_not_change_the_new_password(
    empty_vault, keys
):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New", password="old password")
        app.start_editing(app.screen.query_one("#password"))
        await pilot.pause()
        press_together(app, *keys, "ctrl+g")
        await pilot.pause()

        password = app.screen.query_one("#password", Input).value
        assert len(password) == 25
        await save(pilot)

    assert root_of(empty_vault).entries[0].password == password


async def test_generating_just_after_saving_does_not_change_what_is_saved(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New")
        app.start_editing(app.screen.query_one("#password"))
        await pilot.pause()
        press_together(app, "m", "y", "ctrl+s", "ctrl+g")
        await pilot.pause()
        assert messages(app)[0] == "Entry created!"
        assert "New password generated." not in messages(app)

    assert root_of(empty_vault).entries[0].password == "my"


@pytest.mark.parametrize("way", ["enter", "click"])
async def test_saving_just_after_the_generate_button_saves_the_new_password(
    empty_vault, way
):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New")
        button = app.screen.query_one("#generate")
        if way == "enter":
            button.focus()
            await pilot.pause()
            press_together(app, "enter", "ctrl+s")
        else:
            click(app, *button.region.center)
            press_together(app, "ctrl+s")
        await pilot.pause()

    assert len(root_of(empty_vault).entries[0].password) == 25


async def test_the_cursor_is_at_the_end_of_the_generated_password(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New", password="old")
        box = app.screen.query_one("#password", Input)
        app.start_editing(box)
        box.select_all()
        await pilot.press("ctrl+g", "Z")
        await pilot.pause()

        assert len(box.value) == 26
        assert box.value.endswith("Z")


async def test_letters_deleted_just_before_saving_are_not_saved(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New", password="12345")
        box = app.screen.query_one("#password", Input)
        app.start_editing(box)
        box.cursor_position = 5
        await pilot.pause()
        press_together(app, "backspace", "backspace", "ctrl+s")
        await pilot.pause()

    assert root_of(empty_vault).entries[0].password == "123"


async def test_notes_deleted_just_before_saving_are_not_saved(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await fill(app, pilot, title="New", notes="123")
        box = app.screen.query_one("#notes", TextArea)
        app.start_editing(box)
        await pilot.press("end")
        await pilot.pause()
        assert box.cursor_location == (0, 3)
        press_together(app, "backspace", "backspace", "ctrl+s")
        await pilot.pause()

    assert root_of(empty_vault).entries[0].notes == "1"


async def test_a_new_entry_is_always_in_a_group(vault_path):
    """From "All" there is no group chosen: it goes to the first one."""
    async with open_browser(vault_path) as (app, pilot):
        await fill(app, pilot, title="New")
        root = session_of(app).opened_vault.root
        assert root.id not in app.screen.query_one("#group")._legal_values
        assert text_of(app, "#footnote") == "will be saved in Mail"
        await save(pilot)

    root = root_of(vault_path)
    assert root.entries == []
    assert "New" in [entry.title for entry in root.sub_groups[0].entries]


async def test_v_shows_and_hides_the_password_only_in_normal_mode(empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await open_window(app, pilot)
        box = app.screen.query_one("#password", Input)
        app.start_editing(box)
        await pilot.press("v", "ctrl+r")
        assert (box.value, box.password) == ("v", True)

        await pilot.press("escape", "v")
        assert (box.value, box.password) == ("v", False)
        await pilot.press("j", "v")  # from any element of the window
        assert box.password
        assert messages(app) == []
