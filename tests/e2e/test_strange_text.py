"""Strange text in any box must never close the app."""

import pytest
from helpers import (
    PASSWORD_BOX,
    create_vault,
    messages,
    press_button,
    unlock,
    wait,
    wait_until,
    write,
)

LONG_PATH = "/" + "a" * 300 + "/x.kdbx"


@pytest.mark.parametrize("name", ["..", ".", "x.kdbx", "ñ 日本 🔑", "-rf", "a/b"])
async def test_strange_vault_names_can_be_created_and_opened(app, home, name):
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, name, home)
        await unlock(pilot, home / f"{name}.kdbx")
        assert app.vault_session.opened_vault.name == name


@pytest.mark.parametrize("text", ["   ", "wq", "Q", "q !", "[red]", "\\", "a" * 500])
async def test_unknown_commands_only_show_a_message(app, text):
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("escape", "colon")
        await write(pilot, "#prompt", text)
        await pilot.press("enter")
        await wait(pilot)
        expected = [f"Unknown command: {text}"] if text.strip() else []
        assert messages(app) == expected


@pytest.mark.parametrize("key", ["colon", "slash"])
async def test_brackets_in_the_prompt_do_not_close_the_app(app, key):
    async with app.run_test(size=(140, 45), notifications=True) as pilot:
        await pilot.press("escape", key)
        await write(pilot, "#prompt", "[/b]")
        await pilot.press("enter")
        await wait(pilot)


async def test_control_characters_in_the_vault_name_do_not_close_the_app(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, "a\x01b", home)
        assert messages(app)


async def test_creating_in_the_folder_of_an_unknown_user_does_not_close_the_app(app):
    async with app.run_test(size=(140, 45)) as pilot:
        await create_vault(pilot, "x", "~Documents")
        assert messages(app)


@pytest.mark.parametrize("path", ["~Documents/x.kdbx", LONG_PATH])
async def test_unlocking_a_strange_path_does_not_close_the_app(app, path):
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, path)
        await wait_until(lambda: messages(app))
        assert messages(app)
        assert app.screen.query_one(PASSWORD_BOX)


@pytest.mark.parametrize("path", ["~Documents/x.kdbx", LONG_PATH])
async def test_choosing_from_a_strange_path_does_not_close_the_app(app, path):
    async with app.run_test(size=(140, 45)) as pilot:
        await write(pilot, "#vault", path)
        await press_button(pilot, "#choose")
        assert app.screen.is_modal
