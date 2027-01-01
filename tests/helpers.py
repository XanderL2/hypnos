"""What many tests use: test vaults, and actions of a user in the app."""

import asyncio
import base64
import hashlib
import os
import time
from contextlib import asynccontextmanager, contextmanager
from typing import Any
from unittest.mock import patch

import pytest
from construct import Container
from lxml.builder import E
from pykeepass import PyKeePass, create_database
from pykeepass.entry import Entry as KpEntry
from pykeepass.kdbx_parsing import KDBX
from textual import events
from textual.keys import _character_to_key
from textual.widgets import Input, Select

from core.vault import UnlockVault, VaultOperations, VaultSession
from features.create_vault import CreateVaultScreen
from features.groups import Group
from features.groups.presentation.create_group_screen import CreateGroupScreen
from features.unlock_vault import UnlockVaultScreen
from features.vault_browser import VaultBrowserScreen
from main import HypnosApp
from shared.components import AppFooter

PASSWORD = "made-up-password-1"
PASSWORD_BOX = "#password TextInput"

needs_permissions = pytest.mark.skipif(
    os.name == "nt", reason="chmod does not take permissions away in Windows"
)


@contextmanager
def nothing_can_be_saved():
    """Like a folder without permission, but it also works in Windows."""
    with patch("shared.utils.file_utils.tempfile.mkstemp", side_effect=PermissionError):
        yield


async def wait_until(condition, seconds: float = 30) -> None:
    """For what can be slow in the computers of GitHub. The test checks it later."""
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        await asyncio.sleep(0.05)


async def wait_for_app(app, seconds: float = 30) -> None:
    """Until the app has nothing else to do, in a fast computer or in a slow one."""
    end = time.monotonic() + seconds
    times_free = 0
    while times_free < 3:  # one message can send another one
        if app._exit or app._exception or not app._running:
            return
        times_free = 0 if _is_busy(app) else times_free + 1
        if time.monotonic() > end:
            raise TimeoutError("The app is still busy")
        await asyncio.sleep(0.001)


def _is_busy(app) -> bool:
    if app.animator._animations or app.animator._scheduled:  # like a scroll
        return True
    for pump in (app, *app._registry):
        queue = pump._message_queue
        is_waiting = queue.empty() and queue.ready_event._waiters
        if pump._running and not pump._closing and not is_waiting:
            return True
    if not app.screen_stack or app.size.area == 1:  # so small is never drawn completely
        return False
    screen = app.screen
    return bool(screen._callbacks or screen._dirty_widgets or screen._layout_required)


async def end_wait(app, seconds: float) -> None:
    """Run now what the app was going to do after these seconds. Nobody has to wait."""
    for timer in list(app._timers):
        if timer._interval == seconds:
            timer.stop()
            app.call_later(timer._callback)
    await wait_for_app(app)


# ── Test vaults ──────────────────────────────────────────


def make_vault(path, cipher="aes256", password=PASSWORD, keyfile=None) -> PyKeePass:
    """A KDBX 4 vault with one entry inside a group."""
    kp = create_database(str(path), password=password, keyfile=keyfile)
    make_it_quick(kp)
    header_of(kp).cipher_id.data = cipher
    group = kp.add_group(kp.root_group, "Mail")
    kp.add_entry(group, "Webmail", "ana", "s3cret-pässword")
    kp.save()
    return kp


def header_of(kp: PyKeePass) -> Any:
    kdbx: Any = kp.kdbx
    return kdbx.header.value.dynamic_header


def make_it_quick(kp: PyKeePass) -> None:
    kdf = header_of(kp).kdf_parameters.data.dict
    kdf["M"].value, kdf["I"].value, kdf["P"].value = 8 * 1024, 1, 1


def make_kdbx3_vault(path) -> None:
    """A KDBX 3.1 vault like the ones of KeePass 2, with the hash of its header inside."""
    kp = make_vault(path)
    items = {
        "cipher_id": "aes256",
        "compression_flags": Container(compression=True),
        "master_seed": b"m" * 32,
        "transform_seed": b"t" * 32,
        "transform_rounds": 10,
        "encryption_iv": b"i" * 16,
        "protected_stream_key": b"p" * 32,
        "stream_start_bytes": b"s" * 32,
        "protected_stream_id": "salsa20",
        "end": b"\r\n\r\n",
    }
    header = Container(
        sig1=b"\x03\xd9\xa2\x9a",
        sig2=b"\x67\xfb\x4b\xb5",
        minor_version=1,
        major_version=3,
        dynamic_header=Container(
            {name: Container(id=name, data=data) for name, data in items.items()}
        ),
    )
    credentials = {"password": PASSWORD, "keyfile": None, "transformed_key": None}

    def build() -> bytes:
        vault = Container(
            header=Container(value=header),
            body=Container(payload=Container(xml=kp.tree)),
        )
        return KDBX.build(vault, decrypt=True, **credentials)

    header_hash = hashlib.sha256(kdbx3_header(build())).digest()
    kp.tree.find("Meta").insert(1, E.HeaderHash(base64.b64encode(header_hash).decode()))
    path.write_bytes(build())


def kdbx3_header(data: bytes) -> bytes:
    vault: Any = KDBX.parse(
        data, password=None, keyfile=None, transformed_key=b"0" * 32, decrypt=False
    )
    return vault.header.data


def read_file(path) -> PyKeePass:
    return PyKeePass(str(path), password=PASSWORD)


def entries_of(kp: PyKeePass) -> list[KpEntry]:
    return kp.entries or []


def open_vault(path, password=PASSWORD):
    return VaultOperations.unlock_vault(UnlockVault(str(path), password))


def root_of(path) -> Group:
    """The groups that the app reads from the file."""
    return open_vault(path).opened_vault.root


def names(groups: list[Group]) -> list[str]:
    return [group.name for group in groups]


@asynccontextmanager
async def open_browser(path, size=(120, 40)):
    """The real app with the vault open, as the unlock screen leaves it."""
    app = HypnosApp()
    async with asyncio.timeout(120), app.run_test(size=size) as pilot:
        await pilot.pause()
        app.vault_session = open_vault(path)
        await app.push_screen(VaultBrowserScreen())
        await pilot.pause()
        yield app, pilot
        # Like the real app: first it stops reading the keys, and then it closes the screens
        HypnosApp.exit(app)  # some tests change `app.exit`
        assert app._task is not None
        await app._task


async def open_new_group_window(app, pilot) -> CreateGroupScreen:
    app.screen.action_new_group()
    await pilot.pause()
    assert isinstance(app.screen, CreateGroupScreen)
    return app.screen


async def write_group(app, pilot, name, parent_id=None) -> None:
    window = await open_new_group_window(app, pilot)
    window.query_one("#name", Input).value = name
    if parent_id is not None:
        window.query_one("#parent", Select).value = parent_id
    await pilot.pause()


async def create_group(app, pilot, name, parent_id=None) -> None:
    await write_group(app, pilot, name, parent_id)
    await pilot.press("enter")
    await pilot.pause()


def row_titles(app) -> list[str]:
    return [row.title for row in app.screen.query("SidebarRow")]


def entry_titles(app) -> list[str]:
    return [row.entry.title for row in app.screen.query("EntryRow")]


def text_of(app, selector: str) -> str:
    return str(app.screen.query_one(selector).render())


def session_of(app) -> VaultSession:
    """The vault that is open now. The test fails if there is none."""
    assert app.vault_session is not None
    return app.vault_session


def messages(app) -> list[str]:
    return [notice.message for notice in app._notifications]


def press_together(app, *keys: str) -> None:
    """Keys that arrive at the same time, before the app answers the first one."""
    for key in keys:
        event = events.Key(key, None)
        event.set_sender(app)
        app.post_message(event)


SAVE = ("escape", ":", "w", "enter")
"""The keys to save while you are writing in a box."""


async def save(pilot) -> None:
    """With `:w`, from inside a box or not."""
    await pilot.press(*SAVE[0 if pilot.app.is_editing() else 1 :])
    await pilot.pause()


def type_together(app, *keys: str) -> None:
    """Like `press_together`, but the letters are also written in the text boxes."""
    for key in keys:
        if len(key) == 1:
            event = events.Key(_character_to_key(key), key)
        else:
            event = events.Key(key, "\r" if key == "enter" else None)
        event.set_sender(app)
        app.post_message(event)


def click(app, x: int, y: int) -> None:
    """Like a terminal does it, so the app sees the double clicks."""
    for kind in (events.MouseDown, events.MouseUp):
        event = kind(None, x, y, 0, 0, 1, False, False, False, screen_x=x, screen_y=y)
        event.set_sender(app)
        app.post_message(event)


# ── Actions of a user ──────────────────────────────────────────


async def wait(pilot, seconds: float = 0.2) -> None:
    await pilot.pause(seconds)


async def write(pilot, selector: str, text: str) -> None:
    """Go inside a text box and paste the text over the old one, like in a terminal."""
    box = pilot.app.screen.query_one(selector)
    pilot.app.start_editing(box)
    box.action_select_all()
    await pilot.pause()
    box.post_message(events.Paste(text))
    await pilot.pause()


async def press_button(pilot, selector: str) -> None:
    """Leave the text box, move the focus to the button and press enter."""
    await pilot.press("escape")
    pilot.app.screen.query_one(selector).focus()
    await pilot.press("enter")
    await wait(pilot)


async def unlock(pilot, path, password: str = PASSWORD) -> None:
    await write(pilot, "#vault", str(path))
    await write(pilot, PASSWORD_BOX, password)
    await pilot.press("enter")
    await wait(pilot)


async def fill_new_vault(pilot, name: str, folder, password: str = PASSWORD) -> None:
    await press_button(pilot, "#new-vault")
    assert isinstance(pilot.app.screen, CreateVaultScreen)
    await write(pilot, "#name", name)
    await write(pilot, "#folder", str(folder))
    await write(pilot, "#password", password)
    await write(pilot, "#repeat", password)


async def create_vault(pilot, name: str, folder) -> None:
    await fill_new_vault(pilot, name, folder)
    await pilot.press("enter")
    await wait(pilot)


async def press_fast(pilot, key: str, times: int = 2) -> None:
    """Keys that arrive before the app answers to the first one."""
    character = "\r" if key == "enter" else None
    for _ in range(times):
        pilot.app.post_message(events.Key(key, character))
    await wait(pilot, 0.5)


def footer_mode(app) -> str:
    return str(app.screen.query_one("#mode").render())


def prompt_is_open(app) -> bool:
    return app.screen.query_one(AppFooter).prompt_is_open


def is_on_unlock_screen(app) -> bool:
    return isinstance(app.screen, UnlockVaultScreen)
