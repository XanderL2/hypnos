"""The settings: the theme changes at once, and it is still there the next time."""

import json
from unittest.mock import Mock

import pytest
from helpers import (
    is_on_unlock_screen,
    messages,
    open_browser,
    press_together,
    read_file,
    session_of,
    text_of,
    unlock,
    wait,
)
from lxml.builder import E
from pykeepass import PyKeePass

from core.app_data import AppDataOperations, RecentVault, ThemeName
from features.settings import SettingsScreen
from features.settings.data.identity_operations import IdentityOperations
from features.settings.domain.settings_entities import Identity
from features.settings.presentation.components.theme_card import ThemeCard
from features.vault_browser import VaultBrowserScreen
from main import MyApp


async def open_settings(app, pilot) -> None:
    if app.is_editing():
        await pilot.press("escape")
    await pilot.press("colon", *"set", "enter")
    await pilot.pause()
    assert isinstance(app.screen, SettingsScreen)


def chosen(app) -> list[str]:
    return [c.theme_name for c in app.screen.query(ThemeCard) if c.has_class("-chosen")]


def saved_theme() -> str:
    return AppDataOperations.read_data_from_json().preferences.theme


def painted(app) -> list:
    """Everything on the screen: each text with its colors."""
    return [
        [(segment.text, str(segment.style)) for segment in strip]
        for strip in app.screen._compositor.render_strips()
    ]


async def test_a_theme_is_chosen_with_the_keyboard(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        assert chosen(app) == ["hush"]
        assert app.focused.theme_name == "hush"

        await pilot.press("j")
        assert chosen(app) == ["hush"]  # moving does not choose
        await pilot.press("enter")
        await pilot.pause()
        assert (app.theme, chosen(app), saved_theme()) == ("nord", ["nord"], "nord")

    assert MyApp().theme == "nord"


async def test_a_theme_is_chosen_with_the_mouse(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        await pilot.click(app.screen.query(ThemeCard).last())
        await pilot.pause()
        assert (app.theme, chosen(app)) == ("hush-light", ["hush-light"])


async def test_t_goes_around_all_the_themes(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        for name in ("nord", "dracula", "hush-light", "hush"):
            await pilot.press("t")
            await pilot.pause()
            assert (app.theme, app.focused.theme_name) == (name, name)
            assert saved_theme() == name


@pytest.mark.parametrize("theme", ["nord", "hush-light"])
async def test_the_screens_behind_change_completely(app_data_file, vault_path, theme):
    """They look the same as if the app had started with that theme."""
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        app.change_theme(ThemeName(theme))
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        app.screen.query_one("EntryList").enter()
        await pilot.pause(0.3)
        changed = painted(app)

    assert saved_theme() == theme
    async with open_browser(vault_path) as (app, pilot):
        await pilot.pause(0.3)
        assert app.theme == theme
        assert painted(app) == changed


async def test_the_recent_vaults_are_kept(app, app_data_file, vault_path):
    async with app.run_test(size=(120, 40)) as pilot:
        await unlock(pilot, vault_path)
        app.change_theme(ThemeName.DRACULA)
    data = json.loads(app_data_file.read_text())
    assert data["preferences"] == {"theme": "dracula"}
    assert [vault["path"] for vault in data["recent_vaults"]] == [str(vault_path)]


async def test_the_theme_changes_even_if_it_can_not_be_saved(app, monkeypatch):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        monkeypatch.setattr(AppDataOperations, "save", Mock(side_effect=OSError))
        await pilot.press("t")
        await pilot.pause()
        assert app.theme == "nord"
        assert messages(app) == ["The theme could not be saved."]


async def test_without_a_vault_there_is_only_the_theme(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        assert not app.screen.query("IdentityFields")
        await pilot.press("q")
        await wait(pilot, 0.7)
        assert is_on_unlock_screen(app)


@pytest.mark.parametrize("key", ["q", "escape"])
async def test_it_goes_back_to_the_vault(vault_path, key):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await pilot.press(key)
        await wait(pilot, 0.7)
        assert isinstance(app.screen, VaultBrowserScreen)
        assert app.vault_session is not None


async def test_it_says_that_q_goes_back(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        await pilot.pause()
        assert text_of(app, "Panel > .panel--subtitle") == "q back"
        assert "q Back" in text_of(app, "#pinned-keys")


async def test_it_opens_only_once(app):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        await open_settings(app, pilot)
        assert len([s for s in app.screen_stack if isinstance(s, SettingsScreen)]) == 1


async def test_the_vault_can_be_locked_from_here(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await pilot.press("ctrl+l")
        await pilot.pause()
        assert is_on_unlock_screen(app)
        assert app.vault_session is None


@pytest.mark.parametrize("size", [(1, 1), (40, 12), (80, 24)])
async def test_it_opens_in_a_small_terminal(vault_path, size):
    async with open_browser(vault_path, size=size) as (app, pilot):
        app.action_open_settings()
        await pilot.pause()
        await pilot.press("t")
        await pilot.pause()
        assert app.theme == "nord"
        if size == (80, 24):
            region = app.screen.region
            assert all(
                region.contains_region(c.region) for c in app.screen.query(ThemeCard)
            )


# ── The identity ───────────────────────────────────────────────────

ANA = Identity("Ana", "ana@example.com")
SAVED = "◆ Encrypted inside the vault"


def identity_in(path) -> Identity:
    return IdentityOperations.get_identity(read_file(path))


def note(app) -> str:
    return text_of(app, "#identity-note")


async def write_identity(app, pilot, identity) -> None:
    app.screen.query_one("#name").value = identity.name
    app.screen.query_one("#email").value = identity.email
    await pilot.pause()


async def test_it_is_written_with_the_keyboard_and_saved(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await pilot.press("j", "j", "j", "j")  # after the four themes
        assert app.focused.id == "name"
        assert note(app) == SAVED

        await pilot.press("enter", *"Ana t", "escape", "j", "enter", *"ana@b.c")
        await pilot.pause()
        assert "Not saved yet" in note(app)
        assert app.theme == "hush"  # the `t` was text

        await pilot.press("enter")
        await pilot.pause()
        assert messages(app) == ["Identity saved!"]
        assert note(app) == SAVED
    assert identity_in(vault_path) == Identity("Ana t", "ana@b.c")

    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        assert app.screen.query_one("#name").value == "Ana t"


@pytest.mark.parametrize("keys", [["ctrl+s"], ["colon", "w", "enter"]])
async def test_the_ways_to_save_it(kdbx3_path, keys):
    """Also in an old vault, without a place for the data of the programs."""
    async with open_browser(kdbx3_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, ANA)
        await pilot.press(*keys)
        await pilot.pause()
        assert messages(app) == ["Identity saved!"]
    assert identity_in(kdbx3_path) == ANA
    assert [e.title for e in read_file(kdbx3_path).entries] == ["Webmail"]


async def test_without_changes_the_file_is_not_written(vault_path):
    before = vault_path.read_bytes()
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, Identity("  ", ""))
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert messages(app) == []
    assert vault_path.read_bytes() == before


@pytest.mark.parametrize("email", ["ana", "ana@", "@b.c", "a b@c.d", "a@b@c"])
async def test_a_wrong_email_is_not_saved(vault_path, email):
    before = vault_path.read_bytes()
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, Identity("Ana", email))
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert messages(app) == ["Write a complete email, like ana@example.com."]
    assert vault_path.read_bytes() == before


async def test_the_identity_goes_back_if_it_can_not_be_saved(vault_path, monkeypatch):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, ANA)
        with monkeypatch.context() as patch:
            patch.setattr(PyKeePass, "save", Mock(side_effect=OSError))
            await pilot.press("ctrl+s")
            await pilot.pause()
        assert "could not be saved" in messages(app)[0]
        assert "Not saved yet" in note(app)
        assert IdentityOperations.get_identity(session_of(app).kp) == Identity()

        await pilot.press("ctrl+s")
        await pilot.pause()
        assert note(app) == SAVED
    assert identity_in(vault_path) == ANA


async def test_changes_of_another_program_are_not_lost(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        other = read_file(vault_path)
        other.add_group(other.root_group, "From KeePass")
        other.save()
        await write_identity(app, pilot, ANA)
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert messages(app)[0].startswith("Another program changed this vault.")
    assert read_file(vault_path).find_groups(name="From KeePass")


def test_the_data_of_other_programs_is_kept(kp):
    custom_data = kp.tree.find("Meta/CustomData")
    old_values = [item.findtext("Value") for item in custom_data]
    custom_data.append(E.Item(E.Key("Other.Plugin"), E.Value("its data")))
    IdentityOperations.change_identity(ANA, kp)
    IdentityOperations.change_identity(Identity("Eva", ""), kp)
    assert IdentityOperations.get_identity(kp) == Identity("Eva", "")
    values = [item.findtext("Value") for item in custom_data]
    assert values == [*old_values, "its data", "Eva"]


async def test_the_text_is_not_readable_in_the_file(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, ANA)
        await pilot.press("ctrl+s")
        await pilot.pause()
    assert b"ana@example.com" not in vault_path.read_bytes()


async def test_spaces_of_another_program_are_not_a_change(kp, empty_vault):
    IdentityOperations.change_identity(Identity(" Ana ", ""), kp)
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await open_settings(app, pilot)
        assert app.screen.query_one("#name").value == "Ana"
        assert note(app) == SAVED


async def test_invisible_letters_are_not_saved_in_the_email(vault_path):
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        await write_identity(app, pilot, Identity("", "ana\u200b@example.com"))
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert messages(app) == ["There are characters that can't be used."]


@pytest.mark.parametrize(
    "keys",
    [
        ["ctrl+s", "ctrl+l"],
        ["ctrl+s", "escape", "q"],
        ["escape", "ctrl+s"],
        ["escape", "j", "ctrl+s", "q"],
        ["enter", "ctrl+l"],
        ["escape", "colon", "w", "enter", "ctrl+l"],
    ],
)
async def test_fast_keys_do_not_lose_the_text(vault_path, keys):
    """All of them wait together, as when the computer is slow."""
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        app.start_editing(app.screen.query_one("#name"))
        await pilot.pause()
        press_together(app, *"Ana", *keys)
        await pilot.pause(0.8)
    assert identity_in(vault_path).name == "Ana"


async def test_settings_opened_from_its_own_help_is_the_same_one(vault_path):
    """With two of them, the old one deleted what was saved in the new one."""
    async with open_browser(vault_path) as (app, pilot):
        await open_settings(app, pilot)
        first = app.screen
        await pilot.press("question_mark")
        await pilot.pause()
        await open_settings(app, pilot)
        assert app.screen is first
        assert sum(isinstance(s, SettingsScreen) for s in app.screen_stack) == 1


async def test_the_note_is_seen_in_the_usual_terminal(vault_path):
    async with open_browser(vault_path, size=(80, 24)) as (app, pilot):
        await open_settings(app, pilot)
        app.screen.query_one("#name").focus()
        await wait(pilot, 0.5)
        region = app.screen.query_one("#identity-note").region
        assert app.screen.query_one("#scroll").region.contains_region(region)


# ── The file of the theme ──────────────────────────────────────────


async def test_another_window_of_the_app_does_not_lose_its_changes(
    app, home, vault_path
):
    other_vault = home / "other.kdbx"
    other_vault.touch()
    async with app.run_test(size=(120, 40)) as pilot:
        AppDataOperations.add_recent_vault(RecentVault(other_vault))
        app.change_theme(ThemeName.NORD)
        AppDataOperations.change_theme(ThemeName.DRACULA)
        await unlock(pilot, vault_path)
    data = AppDataOperations.read_data_from_json()
    assert data.preferences.theme == "dracula"
    assert [v.path for v in data.recent_vaults] == [vault_path, other_vault]


async def test_the_theme_does_not_forget_the_vaults_of_a_disconnected_drive(
    app_data_file, home, save_recent_vaults
):
    save_recent_vaults(home / "usb" / "v.kdbx")
    AppDataOperations.change_theme(ThemeName.DRACULA)
    data = json.loads(app_data_file.read_text())
    assert [v["path"] for v in data["recent_vaults"]] == [str(home / "usb/v.kdbx")]


async def test_a_theme_that_was_not_saved_can_be_chosen_again(app, monkeypatch):
    async with app.run_test(size=(120, 40)) as pilot:
        await open_settings(app, pilot)
        with monkeypatch.context() as patch:
            patch.setattr(AppDataOperations, "save", Mock(side_effect=OSError))
            await pilot.press("t")
            await pilot.pause()
        assert saved_theme() == "hush"
        await pilot.press("enter")
        await pilot.pause()
        assert saved_theme() == "nord"


async def test_the_windows_behind_change_too(vault_path):
    """A window over the vault, and the settings over both."""
    pictures = []
    for theme_at_start in (False, True):
        async with open_browser(vault_path) as (app, pilot):
            if theme_at_start:
                assert app.theme == "nord"
            await pilot.press("d", "d")
            await pilot.pause()
            if not theme_at_start:
                app.action_open_settings()
                await pilot.pause()
                await pilot.press("t", "q")
            await wait(pilot, 0.8)
            app.screen.query_one("#cancel").focus()
            await wait(pilot, 0.3)
            pictures.append(painted(app))
    assert pictures[0] == pictures[1]
