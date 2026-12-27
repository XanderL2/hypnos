"""After locking, no password or entry may stay reachable from the app."""

import gc
from collections import deque
from types import CodeType, FrameType, FunctionType, ModuleType

from helpers import (
    PASSWORD,
    is_on_unlock_screen,
    press_button,
    unlock,
    wait,
    write,
)
from pykeepass import PyKeePass

from core.vault import Vault, VaultSession
from features.entries import Entry
from shared.components import TextInput

NOT_DATA = (ModuleType, type, CodeType, FrameType, FunctionType)


def reachable_from(root) -> list:
    """Every object you can get to from `root`."""
    found, waiting = {id(root): root}, deque([root])
    while waiting:
        for child in gc.get_referents(waiting.popleft()):
            if id(child) not in found and not isinstance(child, NOT_DATA):
                found[id(child)] = child
                waiting.append(child)
    return list(found.values())


def vault_data_in(app) -> list[str]:
    kinds = (VaultSession, Vault, Entry, PyKeePass)
    return [type(x).__name__ for x in reachable_from(app) if isinstance(x, kinds)]


async def test_vault_session_is_forgotten_after_locking(app, empty_vault):
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, empty_vault)
        assert "VaultSession" in vault_data_in(app)
        await pilot.press("ctrl+l")
        await wait(pilot)
        assert vault_data_in(app) == []


async def test_entries_are_forgotten_after_locking(app, empty_vault):
    kp = PyKeePass(str(empty_vault), PASSWORD)
    group = kp.add_group(kp.root_group, "Personal")
    kp.add_entry(group, "mail", "me", "made-up-entry-password")
    kp.save()
    async with app.run_test(size=(140, 45)) as pilot:
        await unlock(pilot, empty_vault)
        await pilot.press("ctrl+l")
        await wait(pilot)
        assert is_on_unlock_screen(app)
        assert vault_data_in(app) == []


async def test_master_password_is_forgotten_after_creating_a_vault(app, home):
    async with app.run_test(size=(140, 45)) as pilot:
        await press_button(pilot, "#new-vault")
        await write(pilot, "#name", "x")
        await write(pilot, "#folder", str(home))
        await write(pilot, "#password", PASSWORD)
        await write(pilot, "#repeat", PASSWORD)
        await pilot.press("enter")
        await wait(pilot)
        assert is_on_unlock_screen(app)
        boxes = [x for x in reachable_from(app) if isinstance(x, TextInput)]
        assert PASSWORD not in [box.value for box in boxes]
