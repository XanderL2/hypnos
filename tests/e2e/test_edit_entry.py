"""The "Edit entry" window in the real app."""

import time
from datetime import UTC, date, datetime, timedelta

import pytest
from helpers import (
    SAVE,
    entries_of,
    entry_titles,
    messages,
    nothing_can_be_saved,
    open_browser,
    press_together,
    read_file,
    root_of,
    save,
    session_of,
    text_of,
    type_together,
    wait,
    write_group,
)
from textual.widgets import Button, Input, Select, TextArea

from core.vault import VaultOperations
from features.entries import EditEntry, EntriesOperations
from features.entries.presentation.edit_entry_screen import EditEntryScreen
from features.vault_browser import VaultBrowserScreen


@pytest.fixture
def entry(kp):
    """In `empty_vault`, with things that the form doesn't show. Save `kp` after changing it."""
    group = kp.add_group(kp.root_group, "Mail")
    entry = kp.add_entry(
        group, " Webmail", "ana", " old ", url="https://a.test", notes="one\r\ntwo\n"
    )
    entry.set_custom_property("PIN", "1234", protect=True)
    entry.tags = ["home"]
    kp.save()
    return entry


async def edit(app, pilot, notes=None, group_id=None, **texts) -> None:
    """Open the window of the selected entry, write in the boxes with these ids and save."""
    app.screen.action_edit()
    await pilot.pause()
    window = app.screen
    assert isinstance(window, EditEntryScreen)
    for name, text in texts.items():
        window.query_one(f"#{name}", Input).value = text
    if notes is not None:
        window.query_one("#notes", TextArea).text = notes
    if group_id is not None:
        window.query_one("#group", Select).value = group_id
    await pilot.pause()
    await save(pilot)


async def test_the_changes_are_saved_and_the_rest_is_kept(entry, empty_vault):
    expires = date.today() + timedelta(days=30)
    async with open_browser(empty_vault) as (app, pilot):
        await edit(
            app,
            pilot,
            title='The "best" bank',
            username="",
            password="new",
            url="https://b.test",
            notes="three",
            expires=expires.isoformat(),
        )
        assert messages(app) == ["Entry saved!"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert entry_titles(app) == ['The "best" bank']

    [saved] = entries_of(read_file(empty_vault))
    assert (saved.title, saved.username or "", saved.password) == (
        'The "best" bank',
        "",
        "new",
    )
    assert (saved.url, saved.notes) == ("https://b.test", "three")
    assert saved.get_custom_property("PIN") == "1234"
    assert saved.tags == ["home"]
    assert root_of(empty_vault).sub_groups[0].entries[0].expires_on == expires

    [old] = saved.history
    assert (old.password, old.notes) == (" old ", "one\r\ntwo\n")


async def test_nothing_is_saved_if_nothing_changes(entry, empty_vault):
    before = empty_vault.read_bytes()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot)
        assert isinstance(app.screen, VaultBrowserScreen)
        assert messages(app) == []

    assert empty_vault.read_bytes() == before


async def test_only_the_changed_text_is_written(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, password="new")

    [saved] = entries_of(read_file(empty_vault))
    assert (saved.title, saved.notes) == (" Webmail", "one\r\ntwo\n")


async def test_moving_an_entry_does_not_add_history(kp, entry, empty_vault):
    work = kp.add_group(kp.root_group, "Work").uuid
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, group_id=work)

    [saved] = entries_of(read_file(empty_vault))
    assert saved.group.name == "Work"
    assert saved.history == []


async def test_only_as_many_old_versions_as_the_vault_says(kp, entry, empty_vault):
    kp.tree.find("Meta/HistoryMaxItems").text = "2"
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        for password in ("1", "2", "3"):
            await edit(app, pilot, password=password)

    [saved] = entries_of(read_file(empty_vault))
    assert [old.password for old in saved.history] == ["1", "2"]


async def test_an_expired_entry_can_be_edited(kp, entry, empty_vault):
    entry.expires, entry.expiry_time = True, datetime(2020, 5, 5, 15, 30, tzinfo=UTC)
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, password="new")
        assert messages(app) == ["Entry saved!"]
        [saved] = entries_of(read_file(empty_vault))
        assert saved.expiry_time == datetime(2020, 5, 5, 15, 30, tzinfo=UTC)

        await edit(app, pilot, expires="")
        assert root_of(empty_vault).sub_groups[0].entries[0].expires_on is None


async def test_an_entry_without_dates_or_title_can_be_edited(kp, entry, empty_vault):
    entry._element.remove(entry._element.find("Times"))
    entry.title = ""
    kp.save()
    expires = date.today() + timedelta(days=30)
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, expires=expires.isoformat())
        assert messages(app) == ["Entry saved!"]

    [saved] = root_of(empty_vault).sub_groups[0].entries
    assert saved.expires_on == expires
    assert saved.modified_at is not None


@pytest.mark.parametrize(
    ("texts", "message"),
    [
        ({"title": ""}, "Write a title for the entry."),
        ({"expires": "2020-01-01"}, "The expiry date has to be after today."),
    ],
)
async def test_wrong_data_is_refused(entry, empty_vault, texts, message):
    before = empty_vault.read_bytes()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, **texts)
        assert messages(app) == [message]
        assert isinstance(app.screen, EditEntryScreen)
    assert empty_vault.read_bytes() == before


async def test_an_entry_with_a_repeated_id_is_not_changed(kp, entry, empty_vault):
    other = kp.add_entry(kp.root_group, "Other", "", "")
    other._element.find("UUID").text = entry._element.findtext("UUID")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, password="new")
        assert messages(app) == ["Two entries of this vault have the same id."]


async def test_nothing_changes_if_it_can_not_be_saved(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        before = session_of(app).kp.xml()
        with nothing_can_be_saved():
            await edit(app, pilot, password="new")
        assert "could not be saved" in messages(app)[0]
        assert session_of(app).kp.xml() == before

        await save(pilot)  # try again, now it can be saved

    [saved] = entries_of(read_file(empty_vault))
    assert saved.password == "new"
    assert len(saved.history) == 1


async def test_changes_of_another_program_are_not_lost(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        other = read_file(empty_vault)
        entries_of(other)[0].password = "from KeePass"
        other.save()

        await edit(app, pilot, password="new")
        assert "Another program changed this vault" in messages(app)[0]

    assert entries_of(read_file(empty_vault))[0].password == "from KeePass"


async def test_the_edited_entry_is_still_selected(kp, entry, empty_vault):
    kp.add_entry(entry.group, "Second", "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("#entries").index = 1
        await pilot.pause()
        await edit(app, pilot, title="Changed")

        assert entry_titles(app) == [" Webmail", "Changed"]
        assert app.screen.query_one("#entries").index == 1
        assert text_of(app, "EntryDetails #title") == "Changed"


async def test_the_password_is_hidden_until_you_ask_to_see_it(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.action_edit()
        await pilot.pause()
        box = app.screen.query_one("#password", Input)
        button = app.screen.query_one("#show-password", Button)
        assert (box.password, str(button.label)) == (True, "show")

        await pilot.press("escape", "V")
        assert (box.password, str(button.label)) == (False, "hide")


async def test_a_refused_change_is_not_saved_later(kp, entry, empty_vault):
    first, second = (kp.add_group(kp.root_group, name) for name in "AB")
    second._element.find("UUID").text = first._element.findtext("UUID")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        before = session_of(app).kp.xml()
        await edit(app, pilot, password="new", group_id=first.uuid)

        assert messages(app) == ["Two groups of this vault have the same id."]
        assert session_of(app).kp.xml() == before


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="not in Windows")
@pytest.mark.parametrize("zone", ["America/Bogota", "Asia/Tokyo"])
async def test_the_expiry_date_is_right_in_old_vaults(kdbx3_path, monkeypatch, zone):
    monkeypatch.setenv("TZ", zone)
    time.tzset()
    try:
        async with open_browser(kdbx3_path) as (app, pilot):
            await edit(app, pilot, expires="2050-05-05")
        [saved] = root_of(kdbx3_path).all_entries()
        assert saved.expires_on == date(2050, 5, 5)
    finally:
        monkeypatch.undo()
        time.tzset()


@pytest.mark.parametrize("limit", ["9" * 5000, "", "many", "-1"])
async def test_without_a_valid_limit_all_the_history_is_kept(
    kp, entry, empty_vault, limit
):
    kp.tree.find("Meta/HistoryMaxItems").text = limit
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, password="new")
        assert messages(app) == ["Entry saved!"]

    [saved] = entries_of(read_file(empty_vault))
    assert len(saved.history) == 1


def test_the_changes_do_not_show_the_password_in_error_reports(entry, empty_vault):
    [old] = root_of(empty_vault).all_entries()
    data = EditEntry(old, "a", "b", "made-up-secret", "c", "made-up-note", old.id, None)
    changes = EntriesOperations._changed_texts(data)
    assert "made-up" not in repr((data, changes))


async def test_files_of_deleted_old_versions_are_deleted(kp, entry, empty_vault):
    kp.tree.find("Meta/HistoryMaxItems").text = "1"
    old_file = entry.add_attachment(kp.add_binary(b"old file"), "old.txt")
    entry.save_history()
    entry.delete_attachment(old_file)
    entry.add_attachment(kp.add_binary(b"used file"), "used.txt")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, password="new")

    saved_kp = read_file(empty_vault)
    assert saved_kp.binaries == [b"used file"]
    [saved] = entries_of(saved_kp)
    assert [file.data for file in saved.attachments] == [b"used file"]


async def test_a_text_of_another_program_does_not_stop_other_changes(
    kp, entry, empty_vault
):
    entry.password = "a\x85b"
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, title="New")
        assert messages(app) == ["Entry saved!"]

    [saved] = entries_of(read_file(empty_vault))
    assert (saved.title, saved.password) == ("New", "a\x85b")


async def test_what_is_typed_after_saving_is_not_saved(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.action_edit()
        await pilot.pause()
        type_together(app, "X", *SAVE, "j", "j")
        await pilot.pause(0.5)

    assert entries_of(read_file(empty_vault))[0].title == "WebmailX"


async def test_a_new_search_starts_in_the_first_result(kp, entry, empty_vault):
    for title in ("bank 1", "bank 2", "bar"):
        kp.add_entry(kp.root_group, title, "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("slash", *"bank")
        await pilot.pause()
        app.screen.query_one("#entries").index = 1
        await pilot.press("backspace", "backspace")  # "ba" also finds "bar"
        await pilot.pause()

        assert app.screen.query_one("#entries").index == 0


@pytest.mark.parametrize(
    ("before", "after"), [("a", "a\n"), ("a\n", "a"), ("a\n\n", "a\n"), ("", "\n")]
)
async def test_an_empty_line_in_the_notes_is_a_change(
    kp, entry, empty_vault, before, after
):
    entry.notes = before
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot, notes=after)
        assert messages(app) == ["Entry saved!"]

    assert entries_of(read_file(empty_vault))[0].notes == after


@pytest.mark.parametrize("notes", ["a\r\nb\nc\rd", "a\u2028b\x85c", "\r\n", "a\n\n"])
async def test_the_notes_of_another_program_are_not_changed(
    kp, entry, empty_vault, notes
):
    entry.notes = notes
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await edit(app, pilot)
        assert messages(app) == []
        await edit(app, pilot, title="New")

    assert entries_of(read_file(empty_vault))[0].notes == notes


async def test_leaving_the_box_just_before_saving_does_not_lose_the_text(
    entry, empty_vault
):
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("i")
        await pilot.pause()
        type_together(app, *"ZZ", *SAVE)
        await pilot.pause(0.5)
    assert "ZZ" in entries_of(read_file(empty_vault))[0].title


async def test_saving_and_quitting_at_once_saves_without_errors(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("i")
        await pilot.pause()
        type_together(app, *"ZZ", *SAVE, "ctrl+q")
        await pilot.pause(0.5)
    assert "ZZ" in entries_of(read_file(empty_vault))[0].title


# ── Entries that another program left without a group ──────────────


@pytest.fixture
def loose_entry(kp):
    """ "Loose" has no group. "Mail" is an empty group."""
    kp.add_group(kp.root_group, "Mail")
    kp.add_entry(kp.root_group, "Loose", "ana", "old")
    kp.save()


async def test_a_loose_entry_stays_there_until_you_move_it(loose_entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("#groups").index = 0  # All
        await pilot.pause()
        assert len(app.screen.query(".entry--no-group")) == 1
        await edit(app, pilot, password="new")
        [saved] = root_of(empty_vault).entries
        assert saved.password == "new"
        assert len(app.screen.query(".entry--no-group")) == 1

        mail = session_of(app).opened_vault.root.sub_groups[0].id
        await edit(app, pilot, group_id=mail)
        assert entry_titles(app) == ["Loose"]
        assert len(app.screen.query(".entry--no-group")) == 0
        assert not app.screen.query_one("#no-group").display

        app.screen.action_edit()
        await pilot.pause()
        root = session_of(app).opened_vault.root
        assert root.id not in app.screen.query_one("#group")._legal_values

    root = root_of(empty_vault)
    assert root.entries == []
    assert [entry.title for entry in root.sub_groups[0].entries] == ["Loose"]


@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
async def test_only_the_loose_entries_have_the_tag(kp, loose_entry, empty_vault, size):
    mail = kp.find_groups(name="Mail", first=True)
    kp.add_entry(mail, "In a group", "ana", "")
    kp.add_entry(kp.add_group(mail, "Inside"), "Deep", "ana", "")
    kp.save()
    async with open_browser(empty_vault, size=size) as (app, pilot):
        app.action_search()
        await pilot.press(*"ana")
        await pilot.pause()
        assert entry_titles(app) == ["Loose", "In a group", "Deep"]
        [tag] = app.screen.query(".entry--no-group")
        assert tag.parent.parent.entry.title == "Loose"
        if size == (120, 40):  # in a small terminal, only the details have space for it
            assert app.screen.query_one("#entries").region.contains_region(tag.region)

        details_tag = app.screen.query_one("#no-group")
        assert app.screen.region.contains_region(details_tag.region)
        assert details_tag.display
        await pilot.press("enter", "j")
        await pilot.pause()
        assert not details_tag.display


async def test_in_a_vault_without_groups_there_is_no_tag(kp, empty_vault):
    """There is nothing to choose. With the first group, the tag appears."""
    kp.add_entry(kp.root_group, "Loose", "ana", "old")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        assert entry_titles(app) == ["Loose"]
        assert not app.screen.query(".entry--no-group")
        assert not app.screen.query_one("#no-group").display

        await write_group(app, pilot, "Mail")
        await pilot.press("enter")
        await pilot.pause()
        app.screen.query_one("#groups").index = 0  # All
        await pilot.pause()
        assert len(app.screen.query(".entry--no-group")) == 1
        assert app.screen.query_one("#no-group").display


@pytest.mark.parametrize("width", [80, 100, 113, 114, 120])
async def test_the_tag_is_never_cut(loose_entry, empty_vault, width):
    async with open_browser(empty_vault, size=(width, 30)) as (app, pilot):
        app.screen.query_one("#groups").index = 0  # All
        await wait(pilot, 0.3)
        [tag] = app.screen.query(".entry--no-group")
        entries = app.screen.query_one("#entries").region
        assert not tag.display or entries.contains_region(tag.region)
        assert app.screen.query_one("#no-group").display


async def test_an_entry_that_is_being_deleted_can_not_be_edited(
    kp, entry, empty_vault, monkeypatch
):
    """It came back from the recycle bin, in the first group."""
    kp.add_entry(kp.add_group(kp.root_group, "Banks"), "Bank", "ana", "")
    kp.save()
    real_save = VaultOperations.save

    async with open_browser(empty_vault) as (app, pilot):
        app.screen.query_one("#groups").index = 2  # Banks
        await pilot.pause()
        app.screen.query_one("EntryList").enter()
        await pilot.press("d", "d")
        await pilot.pause()

        def save_while_typing(session):
            press_together(app, "i")
            real_save(session)

        monkeypatch.setattr(VaultOperations, "save", save_while_typing)
        app.screen.query_one("#delete").focus()
        await pilot.press("enter")
        await pilot.pause(0.4)
        assert not isinstance(app.screen, EditEntryScreen)
    assert root_of(empty_vault).sub_groups[1].entries == []


async def test_ctrl_s_does_not_save(entry, empty_vault):
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("i")
        await pilot.pause()
        await pilot.press("X", "ctrl+s")
        await pilot.pause()
        assert isinstance(app.screen, EditEntryScreen)
        assert messages(app) == []
        assert text_of(app, "#status") == "esc :w Save"  # `:w` alone would be text

        await pilot.press("escape")
        await pilot.pause()
        assert text_of(app, "#status") == ":w Save"
