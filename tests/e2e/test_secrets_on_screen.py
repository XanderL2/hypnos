"""The passwords are seen complete, and they don't end where nobody removes them."""

import pytest
from helpers import PASSWORD, PASSWORD_BOX, messages, open_browser, write
from rich.cells import cached_cell_len
from textual import events
from textual.widgets import Input
from textual.widgets.input import Selection

from shared.components import PasswordText

LONG = "Aa1-" * 25


def drawn(app, widget) -> str:
    """What is seen of the widget, without the ends of the lines."""
    region = widget.region
    rows = app.screen._compositor.render_strips()[region.y : region.bottom]
    return "".join(
        row.crop(region.x, region.right).text.rstrip() for row in rows
    ).strip()


@pytest.mark.parametrize("size", [(80, 24), (120, 40), (200, 60)])
async def test_a_long_password_is_seen_complete(kp, empty_vault, size):
    """Only the first line was seen, as if it was the whole password."""
    kp.add_entry(kp.root_group, "Webmail", "ana", LONG)
    kp.save()
    async with open_browser(empty_vault, size=size) as (app, pilot):
        await pilot.press("V")
        await pilot.pause()
        assert drawn(app, app.screen.query_one("#password", PasswordText)) == LONG
        await pilot.press("V")
        await pilot.pause()
        assert app.screen.query_one("#password", PasswordText).region.height == 1


@pytest.mark.parametrize("key", ["ctrl+c", "ctrl+x", "super+c"])
async def test_a_hidden_password_is_not_copied(app, clipboard, key):
    """It is easy to press ctrl+c to close the app, and the text stayed selected."""
    async with app.run_test(size=(120, 40)) as pilot:
        box = app.screen.query_one(PASSWORD_BOX, Input)
        await write(pilot, PASSWORD_BOX, PASSWORD)
        await pilot.press("tab", "shift+tab", "enter")
        box.selection = Selection(0, len(PASSWORD))
        await pilot.press(key)
        await pilot.pause()
        assert app.clipboard == ""
        assert clipboard.text == ""
        assert box.value == PASSWORD

        box.password = False  # it is seen: now it is a normal text
        box.selection = Selection(0, len(PASSWORD))
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert app.clipboard == PASSWORD


@pytest.mark.parametrize(
    ("text", "warnings"),
    [("one", 0), ("one\n", 0), ("one\r\n", 0), ("one\ntwo", 1)],
)
async def test_it_says_if_a_paste_is_not_complete(app, text, warnings):
    async with app.run_test(size=(120, 40)) as pilot:
        app.post_message(events.Paste(text))
        await pilot.pause()
        assert app.screen.query_one(PASSWORD_BOX, Input).value == "one"
        assert messages(app) == ["Only the first line was pasted."] * warnings


async def test_the_texts_that_were_drawn_do_not_stay_in_memory(kp, empty_vault):
    kp.add_entry(kp.root_group, "Webmail", "ana", LONG)
    kp.save()
    async with open_browser(empty_vault) as (app, pilot):
        await pilot.press("V")
        await pilot.pause()
        cached_cell_len(LONG)
        app.close_vault_session()
        assert cached_cell_len.cache_info().currsize == 0
