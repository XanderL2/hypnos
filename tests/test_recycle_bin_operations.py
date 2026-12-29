"""What the recycle bin does with the vault, without the screen."""

import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from helpers import entries_of, open_vault, read_file, root_of
from lxml.builder import E

from core.vault import VaultOperations
from features.entries import EntryNotFoundError
from features.groups import Group, GroupNotFoundError
from features.recycle_bin import (
    DeletedItem,
    RecycleBinError,
    RecycleBinOperations,
    RestoreItem,
)


def find(kp, name) -> Any:
    return kp.find_groups(name=name, first=True)


def find_entry(kp, title) -> Any:
    return kp.find_entries(title=title, first=True)


@pytest.fixture(params=["vault_path", "kdbx3_path"])
def session(request):
    """Mail (with Webmail and a file, and Work inside) and Banks. KDBX 4 and 3.1."""
    path = request.getfixturevalue(request.param)
    session = open_vault(path)
    kp = session.kp
    kp.add_group(find(kp, "Mail"), "Work")
    kp.add_group(kp.root_group, "Banks")
    add_file(kp, entries_of(kp)[0], b"file of Webmail")
    bank = kp.add_entry(find(kp, "Banks"), "Bank", "ana", "s3cret")
    add_file(kp, bank, b"file of Bank")
    VaultOperations.save(session)
    return open_vault(path)


def add_file(kp, entry, data: bytes) -> None:
    if kp.tree.find("Meta/Binaries") is None:  # only old vaults use it
        kp.tree.find("Meta").append(E.Binaries())
    entry.add_attachment(kp.add_binary(data), "file.txt")


def group_of(session, name) -> Group:
    root = VaultOperations.refresh_session(session).opened_vault.root
    groups = [root]
    for group in groups:
        if group.name == name:
            return group
        groups.extend(group.sub_groups)
    raise AssertionError(f"{name} is not in the vault")


def delete(session, *names) -> list[DeletedItem]:
    for name in names:
        group = group_of(session, name)
        RecycleBinOperations.move_group_to_recycle_bin(group, session.kp)
    return RecycleBinOperations.get_deleted_items(session.kp)


def save_and_read(session):
    VaultOperations.save(session)
    return read_file(session.opened_vault.path)


def paths(kp) -> list[str]:
    return ["/".join(group.path) for group in kp.groups if group.path]


def test_deleted_items_have_the_date(session):
    delete(session, "Mail")
    [mail] = RecycleBinOperations.get_deleted_items(save_and_read(session))
    assert mail.content.id == group_of(session, "Mail").id
    assert mail.deleted_at is not None
    assert timedelta() <= datetime.now(UTC) - mail.deleted_at < timedelta(minutes=1)


@pytest.mark.parametrize("text", [None, "", "not a date", "AAAA", "//////////8="])
def test_a_date_that_can_not_be_read(session, text):
    delete(session, "Mail")
    find(session.kp, "Mail")._element.find("Times/LocationChanged").text = text
    [mail] = RecycleBinOperations.get_deleted_items(session.kp)
    assert mail.deleted_at is None


def test_a_vault_without_recycle_bin(session):
    assert RecycleBinOperations.get_recycle_bin(session.kp) is None
    assert RecycleBinOperations.get_deleted_items(session.kp) == []
    RecycleBinOperations.empty_recycle_bin(session.kp)
    assert paths(session.kp) == ["Mail", "Mail/Work", "Banks"]


def test_restore_a_group_in_another_one(session):
    [mail] = delete(session, "Mail")
    data = RestoreItem(mail, parent_group=group_of(session, "Banks"))
    RecycleBinOperations.restore(data, session.kp)

    kp = save_and_read(session)
    assert paths(kp) == ["Banks", "Banks/Mail", "Banks/Mail/Work", "Recycle Bin"]
    [webmail] = find(kp, "Mail").entries
    assert webmail.password == "s3cret-pässword"
    assert webmail.attachments[0].data == b"file of Webmail"


def test_restore_an_entry(session):
    kp = session.kp
    kp.trash_entry(find_entry(kp, "Bank"))
    [bank] = RecycleBinOperations.get_deleted_items(kp)
    data = RestoreItem(bank, parent_group=group_of(session, "Work"))
    RecycleBinOperations.restore(data, kp)
    kp = save_and_read(session)
    assert [entry.title for entry in find(kp, "Work").entries] == ["Bank"]


def test_things_can_not_be_restored_inside_the_recycle_bin(session):
    mail, _ = delete(session, "Mail", "Banks")
    for name in ("Recycle Bin", "Banks"):
        data = RestoreItem(mail, parent_group=group_of(session, name))
        with pytest.raises(RecycleBinError):
            RecycleBinOperations.restore(data, session.kp)


def test_delete_a_group_forever(session):
    """Also its groups, entries and files. The files of other entries stay."""
    mail, _ = delete(session, "Mail", "Banks")
    RecycleBinOperations.delete_forever(mail, session.kp)

    kp = save_and_read(session)
    assert paths(kp) == ["Recycle Bin", "Recycle Bin/Banks"]
    [bank] = entries_of(kp)
    assert bank.title == "Bank"
    assert bank.attachments[0].data == b"file of Bank"
    assert kp.binaries == [b"file of Bank"]


def test_the_files_of_old_versions_are_also_deleted(session):
    kp = session.kp
    webmail = find_entry(kp, "Webmail")
    webmail.save_history()
    webmail.delete_attachment(webmail.attachments[0])
    [mail] = delete(session, "Mail")
    RecycleBinOperations.delete_forever(mail, kp)
    assert save_and_read(session).binaries == [b"file of Bank"]


def test_a_file_that_another_entry_uses_is_not_deleted(session):
    kp = session.kp
    bank = find_entry(kp, "Bank")
    bank.add_attachment(0, "same file.txt")
    [mail] = delete(session, "Mail")
    RecycleBinOperations.delete_forever(mail, kp)

    bank = find_entry(save_and_read(session), "Bank")
    files = {file.data for file in bank.attachments}
    assert files == {b"file of Bank", b"file of Webmail"}


def test_deletions_are_remembered(session):
    """KeePass needs it: if not, a merge with an old copy brings them back."""
    kp = session.kp
    deleted = [find(kp, "Mail"), find(kp, "Work"), kp.entries[0]]
    ids = {item._element.findtext("UUID") for item in deleted}
    [mail] = delete(session, "Mail")
    RecycleBinOperations.delete_forever(mail, kp)

    saved = save_and_read(session).tree.findall("Root/DeletedObjects/DeletedObject")
    assert {item.findtext("UUID") for item in saved} == ids
    assert all(item.findtext("DeletionTime") for item in saved)


def test_only_deleted_things_can_be_deleted_forever(session):
    before = paths(session.kp)
    item = DeletedItem(group_of(session, "Mail"))
    with pytest.raises(RecycleBinError):
        RecycleBinOperations.delete_forever(item, session.kp)
    assert paths(session.kp) == before


def test_empty_the_recycle_bin(session):
    delete(session, "Mail")
    session.kp.trash_entry(find_entry(session.kp, "Bank"))
    RecycleBinOperations.empty_recycle_bin(session.kp)

    kp = save_and_read(session)
    assert paths(kp) == ["Banks", "Recycle Bin"]
    assert entries_of(kp) == []
    assert kp.binaries == []
    assert RecycleBinOperations.get_recycle_bin(kp) is not None


def test_things_that_are_not_in_the_vault_anymore(session):
    mail, _ = delete(session, "Mail", "Banks")
    entry = DeletedItem(group_of(session, "Mail").entries[0])
    parent = RestoreItem(mail, parent_group=group_of(session, "Work"))
    RecycleBinOperations.empty_recycle_bin(session.kp)
    with pytest.raises(GroupNotFoundError):
        RecycleBinOperations.restore(parent, session.kp)
    with pytest.raises(EntryNotFoundError):
        RecycleBinOperations.delete_forever(entry, session.kp)


@pytest.mark.parametrize("kind", ["group", "entry"])
def test_a_repeated_id_does_not_delete_another_one(session, kind):
    kp = session.kp
    if kind == "group":
        find(kp, "Banks").uuid = find(kp, "Mail").uuid
        kp.trash_group(find(kp, "Banks"))
    else:
        bank = find_entry(kp, "Bank")
        bank.uuid = find_entry(kp, "Webmail").uuid
        kp.trash_entry(bank)
    before = paths(kp), len(entries_of(kp))
    [item] = RecycleBinOperations.get_deleted_items(kp)
    with pytest.raises(RecycleBinError, match="the same id"):
        RecycleBinOperations.delete_forever(item, kp)
    assert (paths(kp), len(entries_of(kp))) == before


def test_undo_also_brings_the_files_back(session):
    kp = session.kp
    [mail] = delete(session, "Mail")
    files = kp.binaries
    copy = VaultOperations.copy_vault(kp)
    RecycleBinOperations.delete_forever(mail, kp)
    assert kp.binaries != files

    VaultOperations.restore_vault(copy, kp)
    kp = save_and_read(session)
    assert kp.binaries == files
    webmail = find_entry(kp, "Webmail")
    assert webmail.attachments[0].data == b"file of Webmail"
    assert len(root_of(session.opened_vault.path).sub_groups) == 2


def ids_marked_as_deleted(kp) -> set[str]:
    return {e.text for e in kp.tree.iterfind("Root/DeletedObjects/DeletedObject/UUID")}


@pytest.mark.parametrize("case", ["empty", "group", "history"])
def test_an_id_that_is_still_in_the_vault_is_not_marked_as_deleted(session, case):
    """KeePass would delete the other entry in the next merge."""
    kp = session.kp
    webmail = find_entry(kp, "Webmail")
    webmail.save_history()
    find(kp, "Banks")._element.append(deepcopy(webmail._element))
    if case == "history":  # only its old versions have the same id
        find(kp, "Banks").entries[-1].uuid = uuid.uuid4()
    [banks] = delete(session, "Banks")
    if case == "empty":
        RecycleBinOperations.empty_recycle_bin(kp)
    else:
        RecycleBinOperations.delete_forever(banks, kp)

    kp = save_and_read(session)
    [webmail] = entries_of(kp)
    assert webmail._element.findtext("UUID") not in ids_marked_as_deleted(kp)


@pytest.mark.parametrize("case", ["repeated", "zeros"])
def test_a_normal_group_is_never_the_recycle_bin(session, case):
    kp = session.kp
    if case == "repeated":
        delete(session, "Banks")
        find(kp, "Mail").uuid = kp.recyclebin_group.uuid
    else:
        find(kp, "Mail").uuid = uuid.UUID(int=0)

    assert RecycleBinOperations.get_recycle_bin(kp) is None
    with pytest.raises(RecycleBinError, match="damaged"):
        RecycleBinOperations.empty_recycle_bin(kp)
    assert find_entry(kp, "Webmail") is not None


def test_the_previous_group_is_updated(session):
    """KeePass uses it to put things back where they were."""
    kp = session.kp
    work = find(kp, "Work")
    work._element.append(E.PreviousParentGroup("another group"))
    delete(session, "Work")
    mail_id = find(kp, "Mail")._element.findtext("UUID")
    assert work._element.findtext("PreviousParentGroup") == mail_id


@pytest.mark.parametrize("missing", ["Times", "Times/LocationChanged"])
def test_the_date_is_saved_when_there_was_none(session, missing):
    element = find(session.kp, "Mail")._element.find(missing)
    element.getparent().remove(element)
    delete(session, "Mail")
    [mail] = RecycleBinOperations.get_deleted_items(save_and_read(session))
    assert mail.deleted_at is not None


@pytest.mark.parametrize(("number", "files"), [(" 0", 2), ("²", 1)])
def test_a_strange_file_number(session, number, files):
    """ " 0" is the file 0, that is still used. "²" is not a number."""
    kp = session.kp
    bank = find_entry(kp, "Bank")
    bank.add_attachment(0, "same file.txt")
    bank.attachments[-1]._element.find("Value").set("Ref", number)
    delete(session, "Mail")
    RecycleBinOperations.empty_recycle_bin(kp)
    assert len(kp.binaries) == files
