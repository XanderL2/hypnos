"""The normal life of a vault, and forms with wrong data."""

import pytest
from helpers import (
    PASSWORD,
    PASSWORD_BOX,
    create_vault,
    fill_new_vault,
    is_on_unlock_screen,
    messages,
    needs_permissions,
    press_fast,
    type_together,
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


@needs_permissions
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


@needs_permissions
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
        assert is_on_unlock_screen(app)
        assert app.is_typing()  # the password


async def test_a_new_vault_is_ready_to_be_unlocked(app, home, save_recent_vaults):
    (home / "old.kdbx").touch()
    save_recent_vaults(home / "old.kdbx")
    async with app.run_test(size=(140, 45)) as pilot:
        app.screen.query_one(PASSWORD_BOX, TextInput).value = "for the old one"
        await create_vault(pilot, "new", home)
        assert app.screen.query_one("#vault", TextInput).value == "~/new.kdbx"

        await pilot.press(*PASSWORD, "enter")
        await wait(pilot)
        assert isinstance(app.screen, VaultBrowserScreen)


@pytest.mark.parametrize("way", ["button", "key"])
async def test_canceling_a_new_vault_changes_nothing(app, home, vault_path, way):
    async with app.run_test(size=(140, 45)) as pilot:
        app.screen.query_one("#vault", TextInput).value = "~/test.kdbx"
        app.screen.query_one(PASSWORD_BOX, TextInput).value = "written"
        await fill_new_vault(pilot, "new", home)
        await pilot.press("escape")
        if way == "button":
            await pilot.click("#cancel")
        else:
            await pilot.press("q")
        await wait(pilot, 0.7)

        assert is_on_unlock_screen(app)
        assert app.screen.query_one("#vault", TextInput).value == "~/test.kdbx"
        assert app.screen.query_one(PASSWORD_BOX, TextInput).value == "written"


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


async def fill_and_go_to(way, pilot, home) -> None:
    """The next enter creates the vault, from the last box or from the button."""
    await fill_new_vault(pilot, "new", home)
    if way == "button":
        await pilot.press("escape")
        pilot.app.screen.query_one("#create").focus()
        await pilot.pause()


@pytest.mark.parametrize("way", ["box", "button"])
@pytest.mark.parametrize(
    "password", ["made-up-password-1", "a:quiet?horse", "jk-iguana-77", "q!Horse-77"]
)
async def test_the_password_typed_while_creating_is_complete(app, home, way, password):
    """The app does not answer for half a second: the keys wait, and none can be lost."""
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_and_go_to(way, pilot, home)
        type_together(app, "enter", *password)
        await wait(pilot, 1)
        assert app.screen.query_one("#vault", TextInput).value == "~/new.kdbx"
        assert app.screen.query_one(PASSWORD_BOX, TextInput).value == password


async def test_a_key_just_after_the_create_button_does_not_stop_it(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_and_go_to("button", pilot, home)
        type_together(app, "enter", "?")
        await wait(pilot, 1)
        assert (home / "new.kdbx").exists()


@pytest.mark.parametrize("way", ["box", "button"])
async def test_holding_enter_to_create_shows_no_error(app, home, way):
    async with app.run_test(size=(140, 45)) as pilot:
        await fill_and_go_to(way, pilot, home)
        type_together(app, *["enter"] * 6)
        await wait(pilot, 1)
        assert messages(app) == [f"Vault created: {home / 'new.kdbx'}"]


async def test_the_password_of_a_new_vault_is_hidden(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "v")
        assert not app.screen.query_one(PASSWORD_BOX, TextInput).password
        await create_vault(pilot, "new", home)
        assert app.screen.query_one(PASSWORD_BOX, TextInput).password


@pytest.mark.parametrize(
    ("folder", "name"), [("./~", "new"), ("./ work", "new"), (".", "~backup")]
)
async def test_a_relative_folder_keeps_its_exact_name(app, home, folder, name):
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, name, folder)
        file = home / folder / f"{name}.kdbx"
        assert file.is_file(), messages(app)
        await pilot.press(*PASSWORD, "enter")
        await wait(pilot)
        assert app.vault_session.opened_vault.path.samefile(file)


async def test_a_broken_link_used_as_folder_is_not_called_a_repeated_vault(app, home):
    (home / "vaults").symlink_to("/Volumes/NotConnected")
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, "new", home / "vaults")
        assert messages(app) == [
            "The vault could not be saved: the folder can't be used"
        ]
