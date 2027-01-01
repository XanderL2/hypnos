"""The slow work is done once. The tests count it, because times depend on the computer."""

import pytest
from helpers import (
    PASSWORD,
    PASSWORD_BOX,
    is_on_unlock_screen,
    make_vault,
    open_browser,
    open_vault,
    press_together,
    wait_until,
    write,
)
from hypothesis import given, settings
from hypothesis import strategies as st
from pykeepass.kdbx_parsing import common, kdbx3
from test_after_lock import reachable_from
from textual.widgets import Button

from core.vault import UnlockVault, VaultOperations
from core.vault.data import aes_key
from features.vault_browser import VaultBrowserScreen
from features.vault_browser.presentation.components.entries.entry_list import EntryList
from features.vault_browser.presentation.components.entries.entry_row import EntryRow
from shared.components.data_display.tall_list import TallRow


@pytest.fixture
def count_calls(monkeypatch):
    """Count the calls to a method or function, that works as always."""

    def count(place, name: str) -> list:
        calls, real = [], getattr(place, name)

        def counted(*args, **kwargs):
            calls.append(name)
            return real(*args, **kwargs)

        monkeypatch.setattr(place, name, counted)
        return calls

    return count


@given(
    key=st.binary(min_size=32, max_size=32),
    password_key=st.binary(min_size=32, max_size=32),
    rounds=st.sampled_from([0, 1, 2, 4095, 4096, 4097, 9000]) | st.integers(0, 3000),
)
@settings(max_examples=100, deadline=None)
def test_the_fast_aes_key_is_the_same_as_the_one_of_pykeepass(
    key, password_key, rounds
):
    expected = common.aes_kdf(key, rounds, password_key)
    assert aes_key.aes_kdf(key, rounds, password_key) == expected


def test_an_old_vault_calculates_its_key_once_to_save(kdbx3_path, count_calls):
    session = open_vault(kdbx3_path)
    calls = count_calls(kdbx3, "aes_kdf")
    before = kdbx3_path.read_bytes()
    VaultOperations.save(session)
    assert len(calls) == 1
    assert kdbx3_path.read_bytes()[:200] != before[:200]  # other seeds
    assert open_vault(kdbx3_path).opened_vault == session.opened_vault


async def test_moving_fast_draws_only_the_last_group(tmp_path, count_calls):
    kp = make_vault(tmp_path / "v.kdbx")
    for number in range(8):
        group = kp.add_group(kp.root_group, f"Group {number}")
        kp.add_entry(group, f"Entry {number}", "", "")
    kp.save()
    async with open_browser(tmp_path / "v.kdbx") as (app, pilot):
        await pilot.press("escape")
        app.screen.query_one("GroupTree").focus()
        await pilot.press("enter", "g", "g")
        await pilot.pause()
        calls = count_calls(EntryList, "show")
        press_together(app, *"jjjjjjjjj")
        await pilot.pause(0.5)
        [row] = app.screen.query_one("#entries").query(EntryRow)
        assert row.entry.title == "Entry 7"
        assert len(calls) <= 3


async def test_only_the_first_row_is_taller(kp, empty_vault):
    for number in range(5):
        kp.add_entry(kp.root_group, f"Entry {number}", "", "")
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        rows = app.screen.query_one("#entries").query(TallRow)
        assert [row.size.height for row in rows] == [3, 2, 2, 2, 2]
        await pilot.press("slash", "3")
        await pilot.pause(0.3)
        rows = app.screen.query_one("#entries").query(TallRow)
        assert [row.size.height for row in rows] == [3]
        await pilot.press("backspace")
        await pilot.pause(0.3)
        rows = app.screen.query_one("#entries").query(TallRow)
        assert [row.size.height for row in rows] == [3, 2, 2, 2, 2]


async def test_it_says_wait_before_the_key_is_calculated(app, vault_path, monkeypatch):
    drawn, seen = [], []
    real_render, real_unlock = Button.render, VaultOperations.unlock_vault

    def render(button):
        drawn.append(str(button.label))
        return real_render(button)

    def unlock_vault(vault):
        seen.append(drawn[-1])
        return real_unlock(vault)

    monkeypatch.setattr(Button, "render", render)
    monkeypatch.setattr(VaultOperations, "unlock_vault", unlock_vault)
    async with app.run_test(size=(120, 40)) as pilot:
        await write(pilot, "#vault", str(vault_path))
        for password in ("wrong", PASSWORD):
            await write(pilot, PASSWORD_BOX, password)
            await pilot.press("enter")
            await pilot.pause(0.5)
            button = app.screen_stack[1].query_one("#unlock", Button)
            assert str(button.label) == "Unlock"
        assert seen == ["Wait…", "Wait…"]
        assert isinstance(app.screen, VaultBrowserScreen)
        assert app.screen_stack[1].query_one(PASSWORD_BOX).value == ""


async def test_a_key_pressed_while_it_says_wait_is_not_in_the_password(app, vault_path):
    async with app.run_test(size=(120, 40)) as pilot:
        await write(pilot, "#vault", str(vault_path))
        await write(pilot, PASSWORD_BOX, PASSWORD)
        screen = app.screen
        screen._start_unlocking(screen.query_one("#unlock", Button))
        screen.query_one(PASSWORD_BOX).value += "x"
        await pilot.pause(0.5)
        assert isinstance(app.screen, VaultBrowserScreen)
        assert screen.query_one(PASSWORD_BOX).value == ""


def passwords_in(app) -> list:
    return [
        x
        for x in reachable_from(app)
        if isinstance(x, UnlockVault) or (isinstance(x, str) and x == PASSWORD)
    ]


async def test_the_password_to_unlock_does_not_stay_in_memory(app, vault_path):
    async with app.run_test(size=(120, 40)) as pilot:
        await write(pilot, "#vault", str(vault_path))
        await write(pilot, PASSWORD_BOX, PASSWORD)
        await pilot.press("enter")
        await pilot.pause(0.5)
        await pilot.press("ctrl+l")
        await wait_until(lambda: not passwords_in(app))
        assert is_on_unlock_screen(app)
        assert passwords_in(app) == []
