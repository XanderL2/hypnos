import errno
import json
from collections import deque
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from helpers import needs_permissions
from hypothesis import given, settings
from hypothesis import strategies as st

from core.app_data import (
    AppData,
    AppDataOperations,
    Preferences,
    RecentVault,
    ThemeName,
)

PATHS = st.text(
    st.characters(exclude_categories=["Cs"], exclude_characters="\0"), min_size=1
).map(lambda name: Path("/vaults") / name)

RECENT_VAULTS = st.builds(
    RecentVault,
    path=PATHS,
    last_opened=st.none() | st.datetimes(),
    entries=st.integers(min_value=0),
)


@given(st.sampled_from(ThemeName), st.lists(RECENT_VAULTS, max_size=10))
@settings(max_examples=100, deadline=None)
def test_saved_data_is_the_same_after_reading(theme, vaults):
    data = AppData(Preferences(theme))
    for vault in vaults:
        data.add_recent_vault(vault)

    with patch.object(AppDataOperations, "vault_exists", return_value=True):
        AppDataOperations.save(data)
        assert AppDataOperations.read_data_from_json() == data


@given(st.lists(st.sampled_from("abcdef").map(Path), max_size=30))
@settings(max_examples=200, deadline=None)
def test_recent_list_has_the_last_4_vaults_without_repeating(opened):
    data = AppData()
    for path in opened:
        data.add_recent_vault(RecentVault(path))

    newest_first = list(dict.fromkeys(path.resolve() for path in reversed(opened)))
    assert [vault.path for vault in data.recent_vaults] == newest_first[:4]


def test_deleted_vaults_are_not_in_the_recent_list(home, save_recent_vaults):
    kept = home / "kept.kdbx"
    kept.touch()
    save_recent_vaults(home / "deleted.kdbx", kept)

    vaults = AppDataOperations.read_data_from_json().recent_vaults

    assert [vault.path for vault in vaults] == [kept]


@needs_permissions
def test_vaults_in_a_folder_without_permission_stay_in_the_list(
    home, save_recent_vaults
):
    folder = home / "private"
    folder.mkdir()
    save_recent_vaults(folder / "v.kdbx")

    folder.chmod(0)
    try:
        data = AppDataOperations.read_data_from_json()
    finally:
        folder.chmod(0o700)

    assert [vault.path for vault in data.recent_vaults] == [folder / "v.kdbx"]


def test_missing_data_folder_is_created_when_saving(app_data_file):
    app_data_file.parent.rmdir()
    AppDataOperations.save(AppData())
    assert app_data_file.is_file()


def test_old_data_is_kept_when_the_disk_is_full(app_data_file):
    AppDataOperations.save(AppData(Preferences(ThemeName.NORD)))
    old_text = app_data_file.read_text()

    disk_full = OSError(errno.ENOSPC, "No space left on device")
    with patch("os.fsync", side_effect=disk_full), pytest.raises(OSError):
        AppDataOperations.save(AppData())

    assert app_data_file.read_text() == old_text


@pytest.mark.parametrize(
    "bad_vault",
    [
        {"path": "/v.kdbx", "last_opened": "not a date", "entries": 1},
        {"path": "/v.kdbx", "last_opened": None},
        {"path": "/" + "a" * 300, "last_opened": None, "entries": 1},
    ],
    ids=["bad date", "missing entries", "too long path"],
)
def test_one_bad_recent_vault_does_not_lose_the_other_data(
    bad_vault, home, app_data_file, save_recent_vaults
):
    good = home / "good.kdbx"
    good.touch()
    save_recent_vaults(good)
    raw_data = json.loads(app_data_file.read_text())
    raw_data["recent_vaults"].append(bad_vault)
    app_data_file.write_text(json.dumps(raw_data))

    data = AppDataOperations.read_data_from_json()

    assert data.preferences.theme == ThemeName.NORD
    assert good in [vault.path for vault in data.recent_vaults]


def test_disconnected_network_folder_does_not_lose_the_theme(save_recent_vaults):
    save_recent_vaults("/network/v.kdbx")

    with patch.object(Path, "is_file", side_effect=OSError(errno.EIO, "I/O error")):
        data = AppDataOperations.read_data_from_json()

    assert data.preferences.theme == ThemeName.NORD


def test_unknown_theme_does_not_lose_the_recent_vaults(
    home, app_data_file, save_recent_vaults
):
    vault = home / "v.kdbx"
    vault.touch()
    save_recent_vaults(vault)
    app_data_file.write_text(app_data_file.read_text().replace("nord", "pink"))

    data = AppDataOperations.read_data_from_json()

    assert data.preferences.theme == ThemeName.HUSH
    assert [recent.path for recent in data.recent_vaults] == [vault]


@pytest.mark.parametrize("entries", ["many", ["a"], {"a": 1}, 1.5])
def test_number_of_entries_is_always_a_number(entries, home, save_recent_vaults):
    vault = home / "v.kdbx"
    vault.touch()
    save_recent_vaults(vault, entries=entries)

    vaults = AppDataOperations.read_data_from_json().recent_vaults

    assert all(isinstance(recent.entries, int) for recent in vaults)


def test_dates_with_time_zone_can_be_read(home, save_recent_vaults):
    vault = home / "v.kdbx"
    vault.touch()
    save_recent_vaults(vault, last_opened="2026-01-01T00:00:00+00:00")

    [recent] = AppDataOperations.read_data_from_json().recent_vaults

    assert recent.last_opened == datetime.fromisoformat("2026-01-01T00:00:00+00:00")


def test_a_vault_is_added_to_a_list_with_an_impossible_path():
    """Windows accepts this path when it reads the list, and fails later."""
    data = AppData(recent_vaults=deque([RecentVault(Path("/a\0b.kdbx"))]))
    data.add_recent_vault(RecentVault(Path("/vaults/new.kdbx")))
    assert len(data.recent_vaults) == 2
