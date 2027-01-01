import json
import shutil

import copykitten
import pytest
from helpers import (
    PASSWORD,
    end_wait,
    make_it_quick,
    make_kdbx3_vault,
    make_vault,
    read_file,
    wait_for_app,
)
from hypothesis import HealthCheck, settings
from pykeepass import create_database
from textual.notifications import Notification
from textual.pilot import Pilot

from core.app_data.data import app_data_operations
from core.vault.data import vault_operations
from main import HypnosApp

settings.register_profile(
    "any_computer", deadline=None, suppress_health_check=[HealthCheck.too_slow]
)
settings.load_profile("any_computer")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """A temporary home folder for each test. The real one is never used."""
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.setenv("USERPROFILE", str(folder))  # Windows
    monkeypatch.chdir(folder)
    return folder


@pytest.fixture(autouse=True)
def app_data_file(tmp_path, monkeypatch):
    """The app data file of each test. It does not exist yet."""
    file = tmp_path / "data" / "app_data.json"
    file.parent.mkdir()
    monkeypatch.setattr(app_data_operations, "APP_DATA_FILE", file)
    return file


class FakeClipboard:
    """What the tests use instead of the clipboard of the system."""

    text = ""
    is_broken = False

    def __init__(self) -> None:
        self.fail_next: list[str] = []
        """Names of the functions that fail, once for each time they are here."""

    def copy(self, text: str) -> None:
        self._check("copy")
        self.text = text

    def paste(self) -> str:
        self._check("paste")
        if not self.text:
            raise copykitten.CopykittenError
        return self.text

    def clear(self) -> None:
        self._check("clear")
        self.text = ""

    def _check(self, name: str) -> None:
        if name in self.fail_next:
            self.fail_next.remove(name)
            raise copykitten.CopykittenError
        if self.is_broken:
            raise copykitten.CopykittenError


@pytest.fixture(autouse=True)
def messages_stay(monkeypatch):
    """In a slow computer they were gone (after 5 seconds) before the test read them."""
    monkeypatch.setattr(Notification, "has_expired", False)


@pytest.fixture(autouse=True)
def the_speed_does_not_matter(monkeypatch):
    """Textual guesses when the app has finished, and in a slow computer it was wrong.

    The tests wait for the app instead. `q` waits half a second for another key: here
    that time only ends in a pause of half a second or more."""
    real_press, real_pause = HypnosApp._press_keys, Pilot.pause
    monkeypatch.setattr(HypnosApp, "SEQUENCE_TIMEOUT", 1000)
    monkeypatch.setattr(HypnosApp, "ANSWER_TIMEOUT", 30)

    async def press_keys(app, keys):
        for key in keys:
            await real_press(app, [key])
            await wait_for_app(app)

    async def pause(pilot, delay=None):
        await real_pause(pilot, delay)
        await wait_for_app(pilot.app)
        if delay is not None and delay >= 0.5:
            await end_wait(pilot.app, HypnosApp.SEQUENCE_TIMEOUT)

    monkeypatch.setattr(HypnosApp, "_press_keys", press_keys)
    monkeypatch.setattr(Pilot, "pause", pause)


@pytest.fixture(autouse=True)
def clipboard(monkeypatch):
    """The clipboard of each test. The real one is never used."""
    fake = FakeClipboard()
    for name in ("copy", "paste", "clear"):
        monkeypatch.setattr(copykitten, name, getattr(fake, name))
    return fake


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
    return HypnosApp()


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
