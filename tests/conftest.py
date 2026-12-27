import json
import shutil

import pytest
from helpers import PASSWORD, make_it_quick, make_kdbx3_vault, make_vault, read_file
from pykeepass import create_database

from core.app_data.data import app_data_operations
from core.vault.data import vault_operations
from main import MyApp


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """A temporary home folder for each test. The real one is never used."""
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.chdir(folder)
    return folder


@pytest.fixture(autouse=True)
def app_data_file(tmp_path, monkeypatch):
    """The app data file of each test. It does not exist yet."""
    file = tmp_path / "data" / "app_data.json"
    file.parent.mkdir()
    monkeypatch.setattr(app_data_operations, "APP_DATA_FILE", file)
    return file


@pytest.fixture(autouse=True)
def quick_new_vaults(monkeypatch):
    """The vaults that the app creates in the tests are quick to open."""

    def create_quick_database(**options):
        kp = create_database(**options)
        make_it_quick(kp)
        return kp

    monkeypatch.setattr(vault_operations, "create_database", create_quick_database)


@pytest.fixture
def save_recent_vaults(app_data_file):
    """Writes an app data file by hand, with the Nord theme and these vaults."""

    def save(*paths, **changes):
        vaults = [
            {"path": str(path), "last_opened": None, "entries": 1} | changes
            for path in paths
        ]
        data = {"preferences": {"theme": "nord"}, "recent_vaults": vaults}
        app_data_file.write_text(json.dumps(data), encoding="utf-8")

    return save


@pytest.fixture
def app():
    return MyApp()


@pytest.fixture(scope="session")
def empty_template(tmp_path_factory):
    path = tmp_path_factory.mktemp("empty") / "test.kdbx"
    kp = create_database(str(path), password=PASSWORD)
    make_it_quick(kp)
    kp.save()
    return path


@pytest.fixture(scope="session")
def vault_template(tmp_path_factory):
    path = tmp_path_factory.mktemp("template") / "test.kdbx"
    make_vault(path)
    return path


@pytest.fixture
def empty_vault(empty_template, home):
    """~/test.kdbx, without groups or entries."""
    return shutil.copy(empty_template, home / "test.kdbx")


@pytest.fixture
def vault_path(vault_template, home):
    """~/test.kdbx, with the entry "Webmail" inside the group "Mail"."""
    return shutil.copy(vault_template, home / "test.kdbx")


@pytest.fixture
def kdbx3_path(home):
    """~/old.kdbx, in the old KDBX 3.1 format."""
    path = home / "old.kdbx"
    make_kdbx3_vault(path)
    return path


@pytest.fixture
def kp(empty_vault):
    """The file of `empty_vault`, to prepare it as another program would."""
    return read_file(empty_vault)
