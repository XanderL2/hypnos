"""The "Delete group" window: the group goes to the recycle bin, and nothing is lost."""

from unittest.mock import Mock

import pytest
from helpers import (
    VaultBrowserScreen,
    messages,
    names,
    open_browser,
    open_vault,
    press_fast,
    press_together,
    read_file,
    root_of,
    row_titles,
    session_of,
    text_of,
)
from lxml.etree import XMLSyntaxError, fromstring, tostring
from pykeepass import PyKeePass
from pykeepass.group import Group as KpGroup

from core.vault import VaultOperations, VaultSaveError
from features.groups import GroupOperations
from features.groups.presentation.delete_group_screen import DeleteGroupScreen
from features.recycle_bin import RecycleBinError, RecycleBinOperations
from features.vault_browser.presentation.components.groups.group_tree import GroupTree


@pytest.fixture
def vault(kp, empty_vault):
    """Mail (with an entry, and Work inside) and Banks."""
    mail = kp.add_group(kp.root_group, "Mail")
    kp.add_entry(mail, "Webmail", "ana", "s3cret")
    kp.add_group(mail, "Work")
    kp.add_group(kp.root_group, "Banks")
    kp.save()
    return empty_vault


async def open_delete_window(app, pilot, row=1) -> None:
    tree = app.screen.query_one(GroupTree)
    app.start_editing(tree)
    tree.index = row
    await pilot.pause()
    await pilot.press("d", "d")
    await pilot.pause()
    assert isinstance(app.screen, DeleteGroupScreen)


async def delete(app, pilot, row=1) -> None:
    await open_delete_window(app, pilot, row)
    app.screen.query_one("#delete").focus()
    await pilot.press("enter")
    await pilot.pause()


def xml_of(kp) -> bytes:
    return tostring(kp.tree)


def find(kp, name) -> KpGroup:
    group = kp.find_groups(name=name, first=True)
    assert isinstance(group, KpGroup)
    return group


def recycle_bin_of(kp) -> KpGroup:
    assert isinstance(kp.recyclebin_group, KpGroup)
    return kp.recyclebin_group


def move_date(kp, name) -> str:
    return find(kp, name)._element.findtext("Times/LocationChanged")


async def test_the_group_goes_to_the_recycle_bin_with_everything_inside(vault):
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == ["Group moved to the recycle bin!"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert row_titles(app) == ["All", "Banks"]
        assert text_of(app, "#recycle-bin-count") == "1"

    kp = read_file(vault)
    assert recycle_bin_of(kp).name == "Recycle Bin"
    mail = recycle_bin_of(kp).subgroups[0]
    assert mail.name == "Mail"
    assert [(e.title, e.password) for e in mail.entries] == [("Webmail", "s3cret")]
    assert [group.name for group in mail.subgroups] == ["Work"]


async def test_the_same_recycle_bin_is_used_again(vault):
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        await delete(app, pilot)
    [recycle_bin] = root_of(vault).sub_groups
    assert names(recycle_bin.sub_groups) == ["Mail", "Banks"]


async def test_the_date_of_the_move_is_saved(kp, vault):
    """Without it, a merge in KeePass could take the group out of the recycle bin."""
    before = move_date(read_file(vault), "Mail")
    find(kp, "Mail")._element.find("Times/LocationChanged").text = "AAAAAAAAAAA="
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
    after = move_date(read_file(vault), "Mail")
    assert after != "AAAAAAAAAAA="
    assert len(after) == len(before)


@pytest.mark.parametrize("key", ["enter", "escape", "q"])
async def test_nothing_is_deleted_without_choosing_the_delete_button(vault, key):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        await pilot.press(key)
        await pilot.pause(0.7)
        assert isinstance(app.screen, VaultBrowserScreen)
    assert vault.read_bytes() == before


async def test_all_can_not_be_deleted(vault):
    async with open_browser(vault) as (app, pilot):
        app.screen.query_one(GroupTree).index = 0
        await pilot.press("escape")
        app.screen.query_one(GroupTree).focus()
        await pilot.press("d", "d")
        await pilot.pause()
        assert messages(app) == ["Choose a group to delete."]


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("Recycle Bin", "The recycle bin can't be deleted."),
        ("Banks", "This group is already in the recycle bin."),
    ],
)
def test_the_recycle_bin_and_its_groups_can_not_be_deleted(kp, vault, name, message):
    kp.trash_group(find(kp, "Banks"))
    kp.save()
    session = open_vault(vault)
    group = RecycleBinOperations.get_recycle_bin(session.kp)
    assert group is not None
    if name == "Banks":
        group = GroupOperations.group_from_kp_group(find(session.kp, "Banks"))
    with pytest.raises(RecycleBinError, match=message):
        RecycleBinOperations.move_group_to_recycle_bin(group, session.kp)


def bin_inside_the_group(kp):
    kp.trash_group(find(kp, "Banks"))
    kp.move_group(kp.recyclebin_group, find(kp, "Mail"))


def bin_is_the_root(kp):
    root_id = kp.root_group._element.findtext("UUID")
    kp.tree.find("Meta/RecycleBinUUID").text = root_id


@pytest.mark.parametrize(
    ("prepare", "message"),
    [
        (bin_inside_the_group, "The recycle bin is inside this group."),
        (bin_is_the_root, "This vault's recycle bin is damaged."),
    ],
)
async def test_groups_that_can_not_be_deleted(kp, vault, prepare, message):
    prepare(kp)
    kp.save()
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == [message]
    assert vault.read_bytes() == before


@pytest.mark.parametrize("error", [OSError, RuntimeError])
async def test_the_group_comes_back_if_the_vault_can_not_be_saved(
    vault, monkeypatch, error
):
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        old_xml = xml_of(session_of(app).kp)
        with monkeypatch.context() as patch:
            patch.setattr(PyKeePass, "save", Mock(side_effect=error))
            await delete(app, pilot)

        assert "could not be deleted" in messages(app)[0]
        assert xml_of(session_of(app).kp) == old_xml
        assert vault.read_bytes() == before

        await pilot.pause(0.5)  # a button ignores a second enter for a moment
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app)[-1] == "Group moved to the recycle bin!"
    assert names(root_of(vault).sub_groups) == ["Banks", "Recycle Bin"]


async def test_changes_of_another_program_are_kept(vault):
    async with open_browser(vault) as (app, pilot):
        old_xml = xml_of(session_of(app).kp)
        other = read_file(vault)
        other.add_group(other.root_group, "From KeePass")
        other.save()

        await delete(app, pilot)
        assert messages(app)[0].startswith("Another program changed this vault.")
        assert xml_of(session_of(app).kp) == old_xml
    assert names(root_of(vault).sub_groups) == ["Mail", "Banks", "From KeePass"]


async def test_a_group_that_does_not_exist_anymore(vault):
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        session = session_of(app)
        GroupOperations.delete_group(
            session.opened_vault.root.sub_groups[0], session.kp
        )
        app.screen.query_one("#delete").focus()
        await pilot.press("enter")
        await pilot.pause()
        assert messages(app) == ["This group doesn't exist anymore."]


async def test_enter_twice_deletes_only_one_group(vault):
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        app.screen.query_one("#delete").focus()
        await press_fast(pilot, "enter")
        assert messages(app) == ["Group moved to the recycle bin!"]
    assert names(root_of(vault).sub_groups) == ["Banks", "Recycle Bin"]


async def test_a_new_recycle_bin_does_not_offer_its_passwords(vault):
    """KeePass uses these settings in its searches and in auto-type."""
    old_date = read_file(vault).tree.findtext("Meta/RecycleBinChanged")
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)

    kp = read_file(vault)
    recycle_bin = recycle_bin_of(kp)._element
    assert recycle_bin.findtext("EnableAutoType") == "False"
    assert recycle_bin.findtext("EnableSearching") == "False"
    assert recycle_bin.findtext("IconID") == "43"
    assert kp.tree.findtext("Meta/RecycleBinChanged") != old_date


@pytest.mark.parametrize("same_as", ["Banks", "the root group"])
async def test_two_groups_with_the_same_id(kp, vault, same_as):
    """The other group could be the one deleted, or the app could close."""
    other = kp.root_group if same_as == "the root group" else find(kp, same_as)
    find(kp, "Mail").uuid = other.uuid
    kp.save()
    before = vault.read_bytes()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot)
        assert messages(app) == ["Two groups of this vault have the same id."]
    assert vault.read_bytes() == before


def can_be_read(xml: str) -> bool:
    try:
        fromstring(xml)
    except XMLSyntaxError:
        return False
    return True


async def test_too_many_levels_do_not_make_a_vault_that_can_not_be_opened(
    kp, empty_vault
):
    # The most levels that can be opened. It depends on the version of the XML library
    levels = 200
    while can_be_read("<a>" * (levels + 6) + "</a>" * (levels + 6)):
        levels += 1

    group = kp.root_group
    for number in range(levels):
        group = kp.add_group(group, f"g{number}")
    kp.save()
    before = empty_vault.read_bytes()

    session = open_vault(empty_vault)
    first_group = session.opened_vault.root.sub_groups[0]
    RecycleBinOperations.move_group_to_recycle_bin(first_group, session.kp)
    with pytest.raises(VaultSaveError):
        VaultOperations.save(session)
    assert empty_vault.read_bytes() == before


@pytest.mark.parametrize(
    ("row", "selected"), [(1, "Banks"), (2, "Zoo"), (3, "Work"), (4, "Mail")]
)
async def test_the_closest_group_is_selected_after_deleting(kp, vault, row, selected):
    """Not "All": drawing all the entries of a big vault takes seconds."""
    kp.add_group(find(kp, "Mail"), "Zoo")
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await delete(app, pilot, row)
        row_now = app.screen.query_one(GroupTree).selected_row
        assert row_now is not None and row_now.title == selected


async def test_fast_keys_choose_the_right_group(vault_path):
    kp = read_file(vault_path)  # its groups have nothing inside
    kp.add_group(kp.root_group, "Banks")
    kp.save()
    async with open_browser(vault_path) as (app, pilot):
        tree = app.screen.query_one(GroupTree)
        app.start_editing(tree)
        tree.index = 1
        await pilot.pause()
        press_together(app, "j", "d", "d")
        await pilot.pause(0.3)
        assert text_of(app, "#question") == "Delete «Banks»?"


async def test_q_twice_closes_only_the_window(vault):
    async with open_browser(vault) as (app, pilot):
        await open_delete_window(app, pilot)
        await pilot.press("q", "q")
        await pilot.pause(0.9)
        assert isinstance(app.screen, VaultBrowserScreen)
