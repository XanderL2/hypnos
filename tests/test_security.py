"""The app with files and texts of somebody who wants to deceive or to break it."""

import json
import os
import re
import struct
import time
from typing import Any

import pytest
from helpers import (
    PASSWORD,
    make_kdbx3_vault,
    make_vault,
    needs_permissions,
    open_vault,
)
from pykeepass import PyKeePass
from textual.content import Content

from core.app_data import AppDataOperations
from core.vault import (
    CreateVault,
    DamagedVaultError,
    Encryption,
    VaultOperations,
    WrongPasswordError,
)
from core.vault.data.vault_file import VaultFile
from features.groups import CreateGroup, GroupOperations, RenameGroup
from features.groups.domain.groups_errors import GroupError
from features.vault_browser import VaultBrowserScreen
from shared.utils import generate_password, password_strength
from shared.utils.password_strength import _bits

# ── Vaults ──────────────────────────────────────────


@pytest.mark.parametrize("missing", ["Meta", "Root", "Root/Group", "Root/Group/UUID"])
def test_a_vault_without_a_part_is_damaged(vault_path, missing):
    kp: Any = PyKeePass(str(vault_path), PASSWORD)
    element = kp.tree.find(missing)
    element.getparent().remove(element)
    kp.save()
    if missing == "Meta":  # it only has the name, and what the app doesn't show
        assert open_vault(vault_path).opened_vault.name == ""
    else:
        with pytest.raises(DamagedVaultError):
            open_vault(vault_path)


@pytest.mark.parametrize("bad_id", ["", "!!", "AAAA"])
def test_a_vault_with_a_bad_id_is_damaged(vault_path, bad_id):
    kp: Any = PyKeePass(str(vault_path), PASSWORD)
    kp.tree.find(".//Entry/UUID").text = bad_id
    kp.save()
    with pytest.raises(DamagedVaultError):
        open_vault(vault_path)


def test_a_vault_that_needs_minutes_to_open_is_refused(tmp_path):
    """No password is needed to write it in the header, and the app would not answer."""
    path = tmp_path / "slow.kdbx"
    kp: Any = make_vault(path)
    settings = kp.kdbx.header.value.dynamic_header.kdf_parameters.data.dict
    data = path.read_bytes()
    for name, value in (("I", 1000), ("M", 1024**3)):
        old = name.encode() + struct.pack("<iQ", 8, settings[name].value)
        assert data.count(old) == 1
        data = data.replace(old, name.encode() + struct.pack("<iQ", 8, value))

    start = time.monotonic()
    with pytest.raises(DamagedVaultError):
        VaultFile.read(data, PASSWORD)
    assert time.monotonic() - start < 20  # and not minutes


def test_an_old_vault_that_needs_minutes_to_open_is_refused(tmp_path):
    path = tmp_path / "slow.kdbx"
    make_kdbx3_vault(path)
    data = path.read_bytes()
    old = struct.pack("<BHQ", 6, 8, 10)
    assert data.count(old) == 1
    with pytest.raises(DamagedVaultError):
        VaultFile.read(data.replace(old, struct.pack("<BHQ", 6, 8, 10**9)), PASSWORD)


def test_the_strongest_vaults_of_keepassxc_are_not_refused(vault_path, monkeypatch):
    """Its slider goes up to 5 seconds. Only the check is tested, not the slow part."""
    kp: Any = PyKeePass(str(vault_path), PASSWORD)
    settings = kp.kdbx.header.value.dynamic_header.kdf_parameters.data.dict
    settings["I"].value, settings["M"].value = 40, 1024**3

    class Header:
        @staticmethod
        def parse(_):
            return kp.kdbx.header

    monkeypatch.setattr("core.vault.data.vault_file.KDBX.header", Header)
    VaultFile._check_key_settings(b"")


def test_with_a_repeated_id_the_wrong_group_is_not_changed(vault_path):
    kp: Any = PyKeePass(str(vault_path), PASSWORD)
    first = kp.add_group(kp.root_group, "First")
    second = kp.add_group(kp.root_group, "Second")
    second.uuid = first.uuid
    group = GroupOperations.group_from_kp_group(second)

    with pytest.raises(GroupError):
        GroupOperations.rename_group(RenameGroup(group, "New"), kp)
    with pytest.raises(GroupError):
        GroupOperations.create_new_group(CreateGroup("New", group), kp)
    assert [g.name for g in kp.root_group.subgroups[-2:]] == ["First", "Second"]


# ── Files ──────────────────────────────────────────


@needs_permissions
def test_a_read_only_vault_is_not_replaced(vault_path):
    session = open_vault(vault_path)
    before = vault_path.read_bytes()
    vault_path.chmod(0o400)
    with pytest.raises(PermissionError):
        VaultOperations.save(session)
    assert vault_path.read_bytes() == before
    assert list(vault_path.parent.iterdir()) == [vault_path]


def test_a_file_that_appears_while_creating_is_not_replaced(tmp_path, monkeypatch):
    path = tmp_path / "new.kdbx"
    real_build = VaultFile.build

    def slow_build(kp):
        path.write_text("of another program")
        return real_build(kp)

    monkeypatch.setattr(VaultFile, "build", slow_build)
    with pytest.raises(FileExistsError):
        VaultOperations.create_vault(
            CreateVault(path, "New", PASSWORD, Encryption.AES_256, True)
        )
    assert path.read_text() == "of another program"


@pytest.mark.parametrize("path", ["/a\0b.kdbx", "/a\ud800.kdbx"])
def test_an_impossible_recent_vault_is_ignored(app_data_file, vault_path, path):
    """The app closed each time that any vault was opened."""
    vaults = [
        {"path": path, "last_opened": None, "entries": 1},
        {"path": str(vault_path), "last_opened": None, "entries": 1},
    ]
    app_data_file.write_text(json.dumps({"recent_vaults": vaults}))
    [vault] = AppDataOperations.read_data_from_json().recent_vaults
    assert vault.path == vault_path.resolve()

    AppDataOperations.add_recent_vault(vault)
    assert list(AppDataOperations.read_data_from_json().recent_vaults) == [vault]


# ── Screen ──────────────────────────────────────────

ORDERS = "\x1b]52;c;AAAA\x07\x9d0;title\x9c\x9b31m\u202egpj.exe"
"""Write the clipboard, change the title of the window, a color, and backwards text."""

if os.name == "nt":  # its file names can not have the oldest control characters
    ORDERS = re.sub("[\x00-\x1f]", "", ORDERS)


async def test_nothing_can_give_orders_to_the_terminal(app, home, monkeypatch):
    """The names of the files are seen just by looking at a folder."""
    folder = home / f"dir{ORDERS}"
    folder.mkdir()
    path = folder / f"v{ORDERS}.kdbx"
    kp: Any = make_vault(path)
    group = kp.add_group(kp.root_group, "g\x9b31m\u202e")
    kp.add_entry(group, "t\x9b", "u\x9d", "p\x9b", url="u\x9b\u202e", notes="n\x9b")
    kp.save()

    async with app.run_test(size=(140, 45), notifications=True) as pilot:
        drawn = []

        async def look():
            await pilot.pause(0.2)
            for strip in app.screen._compositor.render_strips():
                drawn.append(strip.text)

        await look()
        app.vault_session = open_vault(path)
        app.push_screen(VaultBrowserScreen())
        await look()
        for keys in ("j", "enter", "v", "V", "r", "escape", "escape", "0"):
            await pilot.press(keys)
            await look()
        app.notify(f"\x9b {path}")
        await look()

    text = "".join(drawn)
    assert "�" in text  # they were there, and something else was drawn
    assert re.findall("[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e]", text) == []


def test_normal_texts_are_drawn_the_same(app):
    text = "ñ 日本 🔑 👩‍💻 \u200fعربي\n\tx"
    assert Content(text).plain == text


async def test_the_report_of_an_error_does_not_show_the_variables(app, capsys):
    def with_a_secret():
        password = "made-up" + "-secret"
        raise RuntimeError(len(password))

    with pytest.raises(RuntimeError):
        async with app.run_test() as pilot:
            app.call_later(with_a_secret)
            await pilot.pause()
    report = "".join(
        segment.text for part in app._exit_renderables for segment in part.segments
    )
    report += "".join(capsys.readouterr())
    assert "RuntimeError" in report
    assert "with_a_secret" in report
    assert "made-up-secret" not in report


# ── Passwords ──────────────────────────────────────────


@pytest.mark.parametrize(
    ("password", "most"),
    [
        ("a" * 40, 1),
        ("12" * 20, 1),
        ("12345678", 1),
        ("87654321", 1),
        ("abcdefghijklmnopqrstuvwxyz", 1),
        ("qwertyuiopasdfghjklz", 1),
        ("Password123!", 1),
        ("P@ssw0rd2024!", 2),
        ("Contraseña2024", 1),
        ("Barcelona2024!", 2),
        ("1qaz2wsx3edc", 1),
        ("682915037264", 2),
        ("mydogiscalledtobby", 3),
        ("1q2w3e4r5t6y7u8i9o0p", 1),
        ("qqwweerrttyyuuiioopp", 1),
        ("p.a.s.s.w.o.r.d", 1),
        ("1 2 3 4 5 6 7 8 9 10", 2),
        ("LauraGomez15/08/1990", 3),
        ("Laura1990 0991arual", 2),
        ("correct horse battery staple", 4),
    ],
)
def test_passwords_that_are_easy_to_guess_are_not_strong(password, most):
    assert password_strength(password) <= most


def test_the_strength_of_a_random_password_is_not_reduced():
    assert password_strength(generate_password(20)) >= 4
    assert password_strength("correct horse battery staple") == 4


@pytest.mark.parametrize(
    "passwords",
    [
        ("kvzqmxwp", "kVzqMxWp", "kVz4MxWp", "kVz4M#Wp9t"),  # more kinds of characters
        ("k7Q!x", "k7Q!xZ2$", "k7Q!xZ2$mP9w", "k7Q!xZ2$mP9w#Lr4"),  # longer
    ],
)
def test_a_better_password_has_more_strength(passwords):
    levels = [_bits(password) for password in passwords]
    assert levels == sorted(set(levels))


def test_a_wrong_password_says_nothing_more(vault_path):
    with pytest.raises(WrongPasswordError) as error:
        open_vault(vault_path, "other")
    assert str(error.value) == ""
