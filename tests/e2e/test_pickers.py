"""The windows to choose a file or a folder."""

from helpers import (
    is_on_unlock_screen,
    messages,
    needs_permissions,
    press_button,
    press_fast,
    wait,
    write,
)

from features.create_vault import CreateVaultScreen


async def open_file_picker(pilot, folder) -> None:
    await write(pilot, "#vault", str(folder))
    await press_button(pilot, "#choose")
    assert pilot.app.screen.is_modal


async def test_a_vault_is_chosen_with_the_keyboard(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await open_file_picker(pilot, empty_vault.parent)
        await pilot.press("G", "enter")
        await wait(pilot)
        assert is_on_unlock_screen(app)
        assert app.screen.query_one("#vault").value == "~/test.kdbx"


async def test_only_folders_and_vaults_are_listed(app, empty_vault):
    home = empty_vault.parent
    (home / "sub").mkdir()
    (home / ".hidden").mkdir()
    (home / "notes.txt").write_text("x")
    async with app.run_test(size=(140, 45)) as pilot:
        await open_file_picker(pilot, home)
        rows = [row.title for row in app.screen.query("ListRow")]
        assert rows == ["..", "sub/", "test.kdbx"]


async def test_the_folder_picker_writes_the_chosen_folder(app, home):
    (home / "sub").mkdir()
    async with app.run_test(size=(140, 45)) as pilot:
        await press_button(pilot, "#new-vault")
        await write(pilot, "#folder", "~/not/here")
        await press_button(pilot, "#choose")
        await pilot.press("j", "enter")
        await press_button(pilot, "#use")
        assert app.screen.query_one("#folder").value == "~/sub/"


async def test_cancel_keeps_the_old_path(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await open_file_picker(pilot, "~")
        await pilot.press("q")
        await wait(pilot, 0.7)
        assert is_on_unlock_screen(app)
        assert app.screen.query_one("#vault").value == "~"


async def test_enter_twice_on_a_file_closes_only_the_picker(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await open_file_picker(pilot, empty_vault.parent)
        await pilot.press("G")
        await press_fast(pilot, "enter")
        assert is_on_unlock_screen(app)


async def test_choose_works_when_the_folder_can_not_be_checked(app, home):
    locked = home / "locked"
    (locked / "inside").mkdir(parents=True)
    locked.chmod(0)
    try:
        async with app.run_test(size=(140, 45)) as pilot:
            await open_file_picker(pilot, locked / "inside" / "x.kdbx")
    finally:
        locked.chmod(0o700)


@needs_permissions
async def test_you_can_go_up_from_a_folder_without_permission(app, home):
    locked = home / "locked"
    locked.mkdir(mode=0)
    try:
        async with app.run_test(size=(140, 45)) as pilot:
            await press_button(pilot, "#new-vault")
            assert isinstance(app.screen, CreateVaultScreen)
            await write(pilot, "#folder", str(locked))
            await press_button(pilot, "#choose")
            assert messages(app) == ["Can't open ~/locked"]
            assert len(app.screen.query("ListRow")) > 0
    finally:
        locked.chmod(0o700)
