"""The list of recent vaults, in the app and in app_data.json."""

import pytest
from helpers import PASSWORD, create_vault, messages, unlock, wait
from textual.widgets import Static
from textual.widgets._toast import Toast

from core.app_data import AppDataOperations
from features.vault_browser import VaultBrowserScreen
from main import MyApp
from shared.components import ListRow, TextInput


def saved_paths():
    data = AppDataOperations.read_data_from_json()
    return [vault.path for vault in data.recent_vaults]


async def test_a_message_is_shown_only_while_there_are_no_recent_vaults(
    app, vault_path
):
    async with app.run_test(size=(140, 45)) as pilot:
        await wait(pilot)
        assert "No recent vaults" in str(app.screen.query_one("#no-recent").render())

        await unlock(pilot, vault_path)
        await pilot.press("ctrl+l")
        await wait(pilot)
        assert not app.screen.query("#no-recent")
        assert len(app.screen.query("#recent ListRow")) == 1


async def test_opened_vault_is_offered_the_next_time(vault_path):
    async with MyApp().run_test() as pilot:
        await unlock(pilot, vault_path)
        assert isinstance(pilot.app.screen, VaultBrowserScreen)

    async with MyApp().run_test() as pilot:
        assert pilot.app.screen.query_one("#vault", TextInput).value == "~/test.kdbx"


async def test_master_password_is_never_saved(app, vault_path, app_data_file):
    async with app.run_test() as pilot:
        await unlock(pilot, vault_path)

    assert str(vault_path) in app_data_file.read_text()
    assert PASSWORD not in app_data_file.read_text()


async def test_vault_opens_when_the_recent_list_can_not_be_saved(
    app, vault_path, app_data_file
):
    app_data_file.mkdir()

    async with app.run_test() as pilot:
        await unlock(pilot, vault_path)
        assert isinstance(app.screen, VaultBrowserScreen)


async def test_vault_deleted_while_the_app_is_open_shows_an_error(
    app, vault_path, save_recent_vaults
):
    save_recent_vaults(vault_path)

    async with app.run_test() as pilot:
        vault_path.unlink()
        await unlock(pilot, vault_path)
        assert messages(app) == ["That vault file doesn't exist."]


async def test_vault_opened_with_a_relative_path_is_found_from_other_folders(
    app, vault_path, monkeypatch
):
    async with app.run_test() as pilot:
        await unlock(pilot, "test.kdbx")

    monkeypatch.chdir("/")
    assert saved_paths() == [vault_path]


@pytest.mark.parametrize("other_way", ["relative", "parent folder", "symlink"])
async def test_same_vault_is_not_repeated(app, home, vault_path, other_way):
    link = home / "link.kdbx"
    link.symlink_to(vault_path)
    other_paths = {
        "relative": "test.kdbx",
        "parent folder": home / ".." / "home" / "test.kdbx",
        "symlink": link,
    }

    async with app.run_test() as pilot:
        await unlock(pilot, vault_path)
        await pilot.press("ctrl+l")
        await wait(pilot)
        await unlock(pilot, other_paths[other_way])

    assert len(saved_paths()) == 1


@pytest.mark.parametrize("name", ["my [work].kdbx", "my [a=b.kdbx", "[red]x.kdbx"])
async def test_recent_vault_shows_its_full_name(home, save_recent_vaults, name):
    (home / name).touch()
    save_recent_vaults(home / name)

    async with MyApp().run_test() as pilot:
        await pilot.pause()
        text = str(pilot.app.screen.query_one(ListRow).query_one(Static).render())

    assert text.splitlines()[0] == name


async def test_message_after_creating_a_vault_shows_its_full_name(app, home):
    async with app.run_test(size=(140, 45), notifications=True) as pilot:
        await create_vault(pilot, "my [work]", home)
        toast = str(app.screen.query_one(Toast).render())

    assert toast.endswith("my [work].kdbx")
