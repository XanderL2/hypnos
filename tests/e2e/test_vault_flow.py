"""The normal life of a vault, and forms with wrong data."""

import pytest
from helpers import (
    PASSWORD,
    PASSWORD_BOX,
    create_vault,
    fill_new_vault,
    is_on_unlock_screen,
    messages,
    press_fast,
    unlock,
    wait,
    write,
)

from features.create_vault import CreateVaultScreen
from features.vault_browser import VaultBrowserScreen
from shared.components import TextInput


async def test_create_unlock_lock_and_unlock_again_with_real_keys(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "j", "j", "j", "enter")  # New vault
        await pilot.press("ctrl+u", *"mine", "escape", "j", "enter", "ctrl+u")
        await pilot.press("tilde", "slash", *"safe", "escape", "j", "j")
        await pilot.press("enter", *PASSWORD, "escape", "j", "enter", *PASSWORD)
        await pilot.press("enter")
        await wait(pilot)
        assert (home / "safe" / "mine.kdbx").is_file()

        for _ in range(2):
            await unlock(pilot, "~/safe/mine.kdbx")
            assert isinstance(app.screen, VaultBrowserScreen)

            await pilot.press("ctrl+l")
            await wait(pilot)
            assert is_on_unlock_screen(app)
            assert app.vault_session is None
            assert app.screen.query_one(PASSWORD_BOX, TextInput).value == ""


@pytest.mark.parametrize(
    ("path", "password", "message"),
    [
        ("   ", PASSWORD, "Choose a vault."),
        ("~/nothing.kdbx", PASSWORD, "That vault file doesn't exist."),
        ("~", PASSWORD, "That vault file doesn't exist."),
        ("~/test.kdbx", "", "Write the master password."),
        ("~/test.kdbx", "wrong-password", "Wrong master password."),
    ],
)
async def test_unlock_explains_what_is_wrong(app, empty_vault, path, password, message):
    async with app.run_test(size=(140, 45)) as pilot:
        await write(pilot, "#vault", path)
        app.screen.query_one(PASSWORD_BOX, TextInput).value = password
        await pilot.press("enter")
        await wait(pilot)
        assert messages(app) == [message]
        assert is_on_unlock_screen(app)


async def test_a_vault_without_read_permission_is_explained(app, empty_vault):
    empty_vault.chmod(0)
    try:
        async with app.run_test(size=(140, 45)) as pilot:
            await unlock(pilot, empty_vault)
            assert messages(app) == ["You don't have permission to read this vault."]
    finally:
        empty_vault.chmod(0o600)


@pytest.mark.parametrize(
    ("name", "password", "repeat", "message"),
    [
        ("   ", PASSWORD, PASSWORD, "Write a name for the vault."),
        ("x", "short", "short", "The master password needs at least 8 characters."),
        ("x", PASSWORD, "other-password", "The two passwords don't match."),
        ("test", PASSWORD, PASSWORD, "A vault with that name already exists"),
        ("a" * 300, PASSWORD, PASSWORD, "The vault could not be saved"),
    ],
)
async def test_create_explains_what_is_wrong(
    app, empty_vault, name, password, repeat, message
):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_new_vault(pilot, name, empty_vault.parent, password)
        app.screen.query_one("#repeat", TextInput).value = repeat
        await pilot.press("enter")
        await wait(pilot)
        assert messages(app)[0].startswith(message)
        assert isinstance(app.screen, CreateVaultScreen)


async def test_create_in_a_folder_without_permission_is_explained(app, home):
    locked = home / "locked"
    locked.mkdir(mode=0o500)
    try:
        async with app.run_test(size=(140, 45)) as pilot:
            await create_vault(pilot, "x", locked)
            assert messages(app)[0].startswith("The vault could not be saved")
    finally:
        locked.chmod(0o700)


@pytest.mark.parametrize("button", ["#cancel", "#create"])
async def test_pressing_a_button_twice_closes_only_one_screen(app, home, button):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_new_vault(pilot, "x", home)
        await pilot.press("escape")
        app.screen.query_one(button).focus()
        await press_fast(pilot, "enter")
        assert is_on_unlock_screen(app)


async def test_creating_with_enter_twice_does_not_show_an_error(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_new_vault(pilot, "x", home)
        await press_fast(pilot, "enter")
        assert messages(app) == [f"Vault created: {home / 'x.kdbx'}"]


async def test_unlocking_with_enter_twice_does_not_show_an_error(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await write(pilot, "#vault", str(empty_vault))
        await write(pilot, PASSWORD_BOX, PASSWORD)
        await press_fast(pilot, "enter")
        assert isinstance(app.screen, VaultBrowserScreen)
        assert messages(app) == []


async def test_a_file_used_as_folder_is_not_called_a_repeated_vault(app, home):
    file = home / "notes.txt"
    file.write_text("x")
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, "x", file)
        assert "already exists in this folder" not in messages(app)[0]


async def test_the_root_folder_is_not_changed_to_the_current_folder(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_new_vault(pilot, "x", "/")
        shown = str(app.screen.query_one("#save-path").render())
        assert shown == "will be saved as /x.kdbx"
