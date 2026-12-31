"""Vault files: create, open and save. Includes strange paths and other programs."""

import base64
import errno
import hashlib
import stat
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from helpers import (
    PASSWORD,
    entries_of,
    kdbx3_header,
    make_vault,
    needs_permissions,
    nothing_can_be_saved,
    open_vault,
)
from hypothesis import given, seed, settings
from hypothesis import strategies as st
from pykeepass import PyKeePass

from core.vault import (
    DEFAULT_GROUPS,
    CreateVault,
    DamagedVaultError,
    Encryption,
    VaultChangedError,
    VaultOperations,
    VaultPermissionError,
    WrongPasswordError,
)
from core.vault.data.vault_file import VaultFile
from features.groups import CreateGroup, GroupOperations

NOT_IN_XML = "\ufffe\uffff"
line = st.text(
    st.characters(exclude_categories=["Cs", "Cc"], exclude_characters=NOT_IN_XML),
    max_size=40,
)
name = line.map(str.strip).filter(bool)
text = st.text(
    st.characters(
        exclude_categories=["Cs", "Cc"],
        include_characters="\n\r\t",
        exclude_characters=NOT_IN_XML,
    )
)
few = settings(max_examples=15, deadline=None, database=None)


def create(path, name="Test"):
    vault = CreateVault(path, name, PASSWORD, Encryption.AES_256, True)
    VaultOperations.create_vault(vault)


def add_group(session, name="New"):
    """The same steps as the "New group" window."""
    parent = session.opened_vault.root
    GroupOperations.create_new_group(CreateGroup(name, parent), session.kp)
    VaultOperations.save(session)


# ── Create ──────────────────────────────────────────


def test_create_never_replaces_a_vault(vault_path):
    before = vault_path.read_bytes()
    with pytest.raises(FileExistsError):
        create(vault_path)
    assert vault_path.read_bytes() == before


def test_create_makes_the_missing_folders(tmp_path):
    path = tmp_path / "a" / "b" / "new.kdbx"
    create(path)
    assert open_vault(path).opened_vault.name == "Test"
    assert list(path.parent.iterdir()) == [path]


def test_create_keeps_other_files_of_the_folder(tmp_path):
    notes = tmp_path / "bank.tmp"
    notes.write_text("my notes")
    create(tmp_path / "bank.kdbx")
    assert notes.exists() and notes.read_text() == "my notes"


def test_create_leaves_nothing_when_saving_fails(home, monkeypatch):
    real_save = PyKeePass.save
    saves = []

    def disk_gets_full(kp, *args, **kwargs):
        saves.append(kp)
        if len(saves) == 2:
            raise OSError(errno.ENOSPC, "No space left on device")
        real_save(kp, *args, **kwargs)

    monkeypatch.setattr(PyKeePass, "save", disk_gets_full)
    try:
        create(home / "new.kdbx")
    except OSError:
        assert list(home.iterdir()) == []


@needs_permissions
def test_create_without_permission_gives_a_permission_error(tmp_path):
    folder = tmp_path / "read_only"
    folder.mkdir()
    folder.chmod(0o500)
    try:
        with pytest.raises(PermissionError):
            create(folder / "new.kdbx")
    finally:
        folder.chmod(0o700)


# ── Open ──────────────────────────────────────────


def test_folder_is_not_a_vault(tmp_path):
    # Windows says that there is no permission to read a folder
    with pytest.raises((DamagedVaultError, VaultPermissionError)):
        open_vault(tmp_path)


@needs_permissions
def test_vault_without_permission_gives_its_own_error(vault_path):
    vault_path.chmod(0)
    try:
        with pytest.raises(VaultPermissionError):
            open_vault(vault_path)
    finally:
        vault_path.chmod(0o600)


def test_vault_with_a_key_file_is_not_opened_without_it(tmp_path):
    key = tmp_path / "key"
    key.write_bytes(b"k" * 32)
    make_vault(tmp_path / "test.kdbx", keyfile=str(key))
    with pytest.raises(WrongPasswordError):
        open_vault(tmp_path / "test.kdbx")


def test_kdbx3_vault_opens(kdbx3_path):
    session = open_vault(kdbx3_path)
    assert session.kp.version == (3, 1)
    assert session.opened_vault.root.all_entries()[0].password == "s3cret-pässword"


def test_entry_without_fields_is_shown_empty(vault_path):
    kp = PyKeePass(str(vault_path), PASSWORD)
    element = entries_of(kp)[0]._element
    for field in element.findall("String"):
        element.remove(field)
    kp.save()

    entry = open_vault(vault_path).opened_vault.root.all_entries()[0]
    assert (entry.title, entry.username, entry.password) == ("", "", "")


# ── Save ──────────────────────────────────────────


def test_save_keeps_the_data_that_the_app_does_not_show(vault_path):
    kp = PyKeePass(str(vault_path), PASSWORD)
    entry = entries_of(kp)[0]
    entry.save_history()
    entry.password = "new-password"
    entry.set_custom_property("pin", "1234", protect=True)
    entry.add_attachment(kp.add_binary(b"\x00photo\xff"), "photo.png")
    kp.save()

    add_group(open_vault(vault_path))

    entry = entries_of(PyKeePass(str(vault_path), PASSWORD))[0]
    assert entry.password == "new-password"
    assert [old.password for old in entry.history] == ["s3cret-pässword"]
    assert entry.custom_properties == {"pin": "1234"}
    assert entry.attachments[0].data == b"\x00photo\xff"


def test_failed_save_keeps_the_old_vault_and_can_be_repeated(vault_path):
    before = vault_path.read_bytes()
    session = open_vault(vault_path)
    with nothing_can_be_saved(), pytest.raises(OSError):
        add_group(session)
    assert vault_path.read_bytes() == before

    VaultOperations.save(session)
    assert open_vault(vault_path).opened_vault.root.has_sub_group("New")


def test_vault_deleted_while_open_can_be_saved_again(vault_path):
    session = open_vault(vault_path)
    vault_path.unlink()
    add_group(session)
    assert len(open_vault(vault_path).opened_vault.root.all_entries()) == 1


def test_save_keeps_the_changes_of_other_programs(vault_path):
    session = open_vault(vault_path)
    other = PyKeePass(str(vault_path), PASSWORD)
    other.add_entry(other.root_group, "Added by KeePass", "ana", "x")
    other.save()

    try:
        add_group(session)
    except Exception:  # noqa: BLE001, S110 - refusing to save is also correct
        pass

    saved = PyKeePass(str(vault_path), PASSWORD)
    titles = [entry.title for entry in entries_of(saved)]
    assert "Added by KeePass" in titles


def test_changes_made_while_the_key_is_calculated_are_not_lost(vault_path, monkeypatch):
    session = open_vault(vault_path)
    real_build = VaultFile.build

    def slow_build(kp):
        other = PyKeePass(str(vault_path), PASSWORD)
        other.add_group(other.root_group, "From KeePass")
        other.save()
        return real_build(kp)

    monkeypatch.setattr(VaultFile, "build", slow_build)
    with pytest.raises(VaultChangedError):
        add_group(session)

    root = open_vault(vault_path).opened_vault.root
    assert [group.name for group in root.sub_groups] == ["Mail", "From KeePass"]


def test_a_vault_can_be_saved_many_times(vault_path):
    session = open_vault(vault_path)
    for name in ("One", "Two", "Three"):
        add_group(session, name)

    root = open_vault(vault_path).opened_vault.root
    assert [group.name for group in root.sub_groups] == ["Mail", "One", "Two", "Three"]
    assert list(vault_path.parent.iterdir()) == [vault_path]  # no temporary files


def test_a_failed_save_leaves_no_temporary_files(vault_path, monkeypatch):
    before = vault_path.read_bytes()
    session = open_vault(vault_path)

    def disk_is_full(_):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr("os.fsync", disk_is_full)
    with pytest.raises(OSError):
        add_group(session)

    assert vault_path.read_bytes() == before
    assert list(vault_path.parent.iterdir()) == [vault_path]


@needs_permissions
def test_save_keeps_a_private_file_private(vault_path):
    vault_path.chmod(0o600)
    add_group(open_vault(vault_path))
    assert stat.filemode(vault_path.stat().st_mode) == "-rw-------"


def test_save_through_a_link_updates_the_real_vault(vault_path):
    link = vault_path.with_name("link.kdbx")
    link.symlink_to(vault_path)
    add_group(open_vault(link))
    assert open_vault(vault_path).opened_vault.root.has_sub_group("New")


def test_saved_kdbx3_vault_has_the_correct_header_hash(kdbx3_path):
    """KeePass and KeePassXC refuse the vault when this hash is wrong."""
    add_group(open_vault(kdbx3_path))

    kp = PyKeePass(str(kdbx3_path), PASSWORD)
    header_hash = hashlib.sha256(kdbx3_header(kdbx3_path.read_bytes())).digest()
    assert kp.tree.findtext("Meta/HeaderHash") == base64.b64encode(header_hash).decode()


# ── What is saved is what is read back ──────────────────────────────────────────


@seed(1)
@few
@given(
    vault_name=name,
    password=line.filter(bool),
    encryption=st.sampled_from([Encryption.AES_256, Encryption.CHA_CHA_20]),
    default_groups=st.booleans(),
)
def test_new_vault_is_read_back_the_same(
    vault_name, password, encryption, default_groups
):
    with TemporaryDirectory() as folder:
        path = Path(folder) / "new.kdbx"
        VaultOperations.create_vault(
            CreateVault(path, vault_name, password, encryption, default_groups)
        )
        vault = open_vault(path, password).opened_vault

        assert (vault.name, vault.path, vault.encryption) == (
            vault_name,
            path,
            encryption,
        )
        groups = [group.name for group in vault.root.sub_groups]
        assert groups == (list(DEFAULT_GROUPS) if default_groups else [])
        with pytest.raises(WrongPasswordError):
            open_vault(path, password + "x")


@seed(1)
@settings(max_examples=40, deadline=None, database=None)
@given(title=text, username=text, password=text, url=text, notes=text)
def test_entry_fields_are_read_back_the_same(title, username, password, url, notes):
    with TemporaryDirectory() as folder:
        path = Path(folder) / "entry.kdbx"
        kp = make_vault(path)
        kp.add_entry(kp.root_group, title, username, password, url=url, notes=notes)
        kp.save()
        entry = open_vault(path).opened_vault.root.entries[0]

    assert (entry.title, entry.username, entry.password, entry.url, entry.notes) == (
        title,
        username,
        password,
        url,
        notes,
    )


@pytest.mark.parametrize("cipher", [encryption.value for encryption in Encryption])
def test_every_encryption_is_kept_after_saving(tmp_path, cipher):
    path = tmp_path / "vault.kdbx"
    make_vault(path, cipher)
    session = open_vault(path)
    VaultOperations.save(session)

    vault = open_vault(path, PASSWORD).opened_vault
    assert vault.encryption.value == cipher
    assert vault == session.opened_vault
