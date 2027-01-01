"""The vault locks itself when nobody uses the app."""

import asyncio
import subprocess
import sys
import time

import pytest
from helpers import (
    entries_of,
    messages,
    open_browser,
    read_file,
    text_of,
    type_together,
    wait_until,
)
from test_after_lock import reachable_from, vault_data_in
from textual import events
from textual.widgets import Input

from features.unlock_vault import UnlockVaultScreen
from features.vault_browser import VaultBrowserScreen
from shared.components import TextBox

FIVE_MINUTES = 5 * 60


class Clock:
    """The time of the tests is not real."""

    now = 1000.0

    def wait(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr("main.HypnosApp._clock", staticmethod(lambda: clock.now))
    return clock


@pytest.fixture
def vault(kp, empty_vault):
    kp.add_entry(kp.root_group, "Webmail", "ana", "made-up-secret")
    kp.save()
    return empty_vault


def password_of(app) -> str:
    return app.screen.query_one("#password TextInput", Input).value


def has_text_box(app) -> bool:
    return any(isinstance(x, TextBox) for x in reachable_from(app))


def is_locked(app) -> bool:
    return isinstance(app.screen, UnlockVaultScreen) and app.vault_session is None


async def test_it_locks_by_itself(vault, clock):
    async with open_browser(vault) as (app, pilot):
        clock.wait(FIVE_MINUTES - 1)
        await pilot.pause(1.2)
        assert not is_locked(app)

        clock.wait(1)
        await pilot.pause(1.2)
        assert is_locked(app)
        assert messages(app) == []  # it waits until you are back

        await pilot.press("x")
        assert messages(app) == ["Locked after 5 minutes of inactivity."]


@pytest.mark.parametrize(
    "event",
    [
        events.Key("j", "j"),
        events.Paste("text"),
        events.MouseMove(None, 5, 5, 1, 0, 0, False, False, False),
        events.MouseScrollDown(None, 5, 5, 0, 0, 0, False, False, False),
    ],
    ids=lambda event: type(event).__name__,
)
async def test_using_the_app_starts_the_time_again(vault, clock, event):
    async with open_browser(vault) as (app, pilot):
        clock.wait(FIVE_MINUTES - 1)
        app.post_message(event)
        await pilot.pause()
        clock.wait(FIVE_MINUTES - 1)
        assert not await app._lock_if_not_used()
        clock.wait(1)
        assert await app._lock_if_not_used()


async def test_after_sleeping_the_first_key_does_nothing_in_the_vault(
    vault, clock, clipboard
):
    """The key can come before the timer."""
    async with open_browser(vault) as (app, pilot):
        clock.wait(FIVE_MINUTES)
        await pilot.press("y")
        await pilot.pause()
        assert is_locked(app)
        assert clipboard.text == ""
        assert password_of(app) == ""


@pytest.mark.parametrize(
    "keys",
    [
        ["question_mark"],
        ["colon", *"set", "enter"],
        ["colon", "w"],
        ["slash", "w"],
        ["o"],
        ["O"],
        ["d", "d"],
        ["0"],
        ["i", "X", "escape", "escape"],  # the question before losing the changes
        ["i", "X", "ctrl+l"],
        ["i", "X", "escape", "question_mark"],
    ],
    ids=" ".join,
)
async def test_it_locks_with_any_window_open(vault, clock, keys):
    async with open_browser(vault) as (app, pilot):
        await pilot.press(*keys)
        await pilot.pause()
        clock.wait(FIVE_MINUTES)
        assert await app._lock_if_not_used()
        await pilot.pause()
        assert is_locked(app)
        assert not any(isinstance(s, VaultBrowserScreen) for s in app.screen_stack)

        await pilot.press("x")
        [message] = messages(app)
        assert ("not saved" in message) == ("X" in keys)
    assert [e.title for e in entries_of(read_file(vault))] == ["Webmail"]


async def test_without_a_vault_nothing_happens(app, clock):
    async with app.run_test() as pilot:
        await pilot.press("a", "b")
        clock.wait(10 * FIVE_MINUTES)
        await pilot.press("c")
        await pilot.pause()
        assert password_of(app) == "abc"
        assert messages(app) == []
        assert "5 min" in text_of(app, "#security-info")


def test_the_clock_is_real(app):
    before = app._clock()
    time.sleep(0.05)
    assert 0.04 < app._clock() - before < 5


@pytest.mark.skipif(sys.platform != "darwin", reason="it asks macOS when it started")
def test_the_clock_counts_while_the_computer_sleeps(app):
    answer = subprocess.check_output(["sysctl", "-n", "kern.boottime"], text=True)
    started = int(answer.split("sec = ")[1].split(",")[0])
    assert abs(app._clock() - (time.time() - started)) < 60


async def test_it_locks_only_once(vault, clock):
    async with open_browser(vault) as (app, pilot):
        clock.wait(FIVE_MINUTES)
        locked = await asyncio.gather(*(app._lock_if_not_used() for _ in range(3)))
        await pilot.press("x")
        assert locked == [True, False, False]
        assert len(messages(app)) == 1


async def test_the_message_is_right_when_the_timer_and_a_key_come_together(
    vault, clock
):
    """Like when the computer wakes up."""
    async with open_browser(vault) as (app, pilot):
        await pilot.press("i", "X")
        clock.wait(FIVE_MINUTES)
        time.sleep(1.1)  # noqa: ASYNC251 - the app is stopped, and the timer has to run too
        await pilot.press("y")
        await pilot.pause(0.3)
        [message] = messages(app)
        assert "not saved" in message


@pytest.mark.parametrize("keys", [[], ["0"], ["colon", *"set", "enter", "t"]])
async def test_nothing_stays_in_memory_while_you_are_away(vault, clock, keys):
    async with open_browser(vault) as (app, pilot):
        await pilot.press(*keys)
        await pilot.pause()
        clock.wait(FIVE_MINUTES)
        # Not `pilot.pause()`: it sends messages, and nobody does it when you are away
        await wait_until(lambda: is_locked(app) and not vault_data_in(app))
        assert is_locked(app)
        assert vault_data_in(app) == []


@pytest.mark.parametrize("is_automatic", [True, False])
async def test_the_notes_do_not_stay_in_memory(kp, vault, clock, is_automatic):
    kp.entries[0].notes = "made-up recovery code"
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await pilot.press("i")
        await pilot.pause()
        assert has_text_box(app)
        if is_automatic:
            clock.wait(FIVE_MINUTES)
        else:
            await pilot.press("ctrl+l")
        await wait_until(lambda: is_locked(app) and not has_text_box(app))
        assert is_locked(app)
        assert not has_text_box(app)


@pytest.mark.parametrize("is_automatic", [True, False])
async def test_after_locking_you_can_type_the_password(vault, clock, is_automatic):
    """`:` opened the prompt, and the rest was seen there."""
    async with open_browser(vault) as (app, pilot):
        if is_automatic:
            clock.wait(FIVE_MINUTES)
            await app._lock_if_not_used()
        else:
            await pilot.press("ctrl+l")
        await pilot.press(*"ab:c/d")
        assert password_of(app) == "ab:c/d"


async def test_the_copied_password_is_removed(vault, clock, clipboard):
    async with open_browser(vault) as (app, pilot):
        await pilot.press("y")
        await pilot.pause()
        assert clipboard.text == "made-up-secret"
        clock.wait(FIVE_MINUTES)
        await app._lock_if_not_used()
        assert clipboard.text == ""


async def test_the_message_waits_for_a_key_or_a_click(vault, clock):
    async with open_browser(vault) as (app, pilot):
        clock.wait(FIVE_MINUTES)
        app.post_message(events.MouseMove(None, 5, 5, 1, 0, 0, False, False, False))
        await pilot.pause()
        assert is_locked(app)
        assert messages(app) == []
        await pilot.press("x")
        assert messages(app) == ["Locked after 5 minutes of inactivity."]
        assert password_of(app) == "x"


async def test_a_big_vault_locks_only_once(kp, vault, clock):
    """It takes a while to close, and a key can come before it finishes."""
    for number in range(300):
        kp.add_entry(kp.root_group, f"Entry {number}", "", "")
    kp.save()
    async with open_browser(vault) as (app, pilot):
        await pilot.press("o", "a")
        clock.wait(FIVE_MINUTES)
        app.call_later(app._lock_if_not_used)
        type_together(app, "a", "b")
        await pilot.pause(0.5)
        [message] = messages(app)
        assert "not saved" in message
        assert password_of(app) == "ab"
