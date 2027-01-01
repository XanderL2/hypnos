"""The data of the chosen entry, on the right."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from helpers import open_browser, text_of

from features.vault_browser.presentation.components.entries.entry_details import (
    HIDDEN_PASSWORD,
)


@pytest.fixture
def show(kp, empty_vault):
    def add(notes="", expires_on: date | None = None):
        expiry = None
        if expires_on is not None:
            expiry = datetime.combine(expires_on, time.min).astimezone(UTC)
        kp.add_entry(
            kp.root_group, "Mail", "ana", "secret", notes=notes, expiry_time=expiry
        )
        kp.save()
        return open_browser(empty_vault)

    return add


def is_shown(app, name) -> bool:
    return app.screen.query_one(f"EntryDetails #{name}-field").display


async def test_without_notes_or_expiry_date_they_are_not_shown(show):
    async with show(notes=" \n\u200b\u3164") as (app, _):
        assert not is_shown(app, "notes")
        assert not is_shown(app, "expires")


async def test_the_notes_are_hidden_like_the_password(show):
    async with show(notes="recovery [red]code[/]\r\n\r\nsecond line\n") as (app, pilot):
        assert is_shown(app, "notes")
        assert text_of(app, "EntryDetails #notes") == HIDDEN_PASSWORD
        await pilot.press("v")
        assert (
            text_of(app, "EntryDetails #notes")
            == "recovery [red]code[/]\n\nsecond line"
        )
        await pilot.press("v")
        assert text_of(app, "EntryDetails #notes") == HIDDEN_PASSWORD


async def test_it_says_how_to_see_the_password(show):
    async with show() as (app, pilot):
        hint = "EntryDetails #password-field .field--hint"
        assert text_of(app, hint) == "V to see it"
        await pilot.press("V")
        assert text_of(app, hint) == ""
        await pilot.press("V")
        assert text_of(app, hint) == "V to see it"


async def test_without_a_password_there_is_nothing_to_see(kp, empty_vault):
    kp.add_entry(kp.root_group, "Mail", "ana", "")
    kp.save()
    async with open_browser(empty_vault) as (app, _):
        assert text_of(app, "EntryDetails #password-field .field--hint") == ""


async def test_the_password_and_the_notes_are_shown_apart(show):
    async with show(notes="a note") as (app, pilot):
        seen = []
        for key in ("v", "V", "v", "V"):
            await pilot.press(key)
            seen.append(
                [text_of(app, f"EntryDetails #{x}") for x in ("notes", "password")]
            )
        assert seen == [
            ["a note", HIDDEN_PASSWORD],
            ["a note", "secret"],
            [HIDDEN_PASSWORD, "secret"],
            [HIDDEN_PASSWORD, HIDDEN_PASSWORD],
        ]


@pytest.mark.parametrize("notes", ["x" * 100_000, "line\n" * 5_000])
async def test_very_long_notes_show_only_the_start(show, notes):
    async with show(notes=notes) as (app, pilot):
        await pilot.press("v")
        shown = text_of(app, "EntryDetails #notes")
        assert shown.endswith("…\n(i to see all)")
        assert len(shown) < 450


@pytest.mark.parametrize(
    ("days", "hint"), [(-1, "✗ expired"), (0, "expires today"), (1, "")]
)
async def test_the_expiry_date(show, days, hint):
    expires_on = date.today() + timedelta(days=days)
    async with show(expires_on=expires_on) as (app, _):
        assert is_shown(app, "expires")
        assert text_of(app, "EntryDetails #expires") == expires_on.isoformat()
        assert text_of(app, "EntryDetails #expires-field .field--hint") == hint


async def test_they_change_after_editing_the_entry(show):
    async with show() as (app, pilot):
        await pilot.press("i")
        app.screen.query_one("#notes").text = "new note"
        app.screen.query_one("#expires").value = "2999-01-31"
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("v")
        assert text_of(app, "EntryDetails #notes") == "new note"
        assert text_of(app, "EntryDetails #expires") == "2999-01-31"


@pytest.mark.parametrize(
    ("notes", "shown"),
    [
        ("\n \n    a:\n      b\n\n", "    a:\n      b"),
        ("x\x9b2J", "x\ufffd2J"),
        ("x" * 400, "x" * 400),
        ("x" * 401, "x" * 400 + "…\n(i to see all)"),
        ("\r\n".join("0123456789"), "\n".join("0123456789")),
        ("\n".join("0123456789a"), "\n".join("0123456789") + "…\n(i to see all)"),
    ],
)
async def test_the_text_of_the_notes(show, notes, shown):
    async with show(notes=notes) as (app, pilot):
        await pilot.press("v")
        assert text_of(app, "EntryDetails #notes") == shown


async def test_an_entry_of_the_year_1_has_expired(kp, empty_vault):
    entry = kp.add_entry(kp.root_group, "Mail", "", "")
    entry.expires = True
    entry._element.find("Times/ExpiryTime").text = "AAAAAAAAAAA="
    kp.save()
    async with open_browser(empty_vault) as (app, _):
        assert text_of(app, "EntryDetails #expires") == "0001-01-01"


async def test_in_the_usual_terminal_the_notes_can_be_read(show):
    async with show(notes="a line\n" * 30, expires_on=date(2050, 1, 1)) as (app, pilot):
        await pilot.resize_terminal(80, 24)
        await pilot.press("v")
        await pilot.pause()
        details = app.screen.query_one("EntryDetails")
        notes = app.screen.query_one("EntryDetails #notes")
        assert notes.region.y + 3 < details.region.bottom

        await pilot.press("ctrl+d", "ctrl+d")
        await pilot.pause()
        assert notes.region.bottom <= details.region.bottom


async def test_the_next_entry_is_seen_from_the_top_and_hidden(kp, empty_vault):
    for name in ("one", "two"):
        kp.add_entry(kp.root_group, name, "ana", "secret", notes="a line\n" * 30)
    kp.save()
    async with open_browser(empty_vault, size=(80, 24)) as (app, pilot):
        await pilot.press("v", "V", "ctrl+d", "j")
        await pilot.pause()
        assert app.screen.query_one("EntryDetails").scroll_y == 0
        assert text_of(app, "EntryDetails #notes") == HIDDEN_PASSWORD
        assert text_of(app, "EntryDetails #password") == HIDDEN_PASSWORD


async def test_the_recycle_bin_hides_what_was_shown(show):
    async with show(notes="a note") as (app, pilot):
        await pilot.press("v", "V", "0", "escape")
        app.screen.query_one("GroupTree").focus()
        app.screen.query_one("GroupTree").index = 0
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert app.screen.query_one("EntryDetails").display
        assert text_of(app, "EntryDetails #notes") == HIDDEN_PASSWORD
        assert text_of(app, "EntryDetails #password") == HIDDEN_PASSWORD
