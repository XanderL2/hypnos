from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.widgets import Static


class NewGroupButton(Horizontal, can_focus=True):
    """Dumb component: button that does the same as the `O` key."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "press", "New group", key_display="enter")
    ]

    DEFAULT_CSS = """
    NewGroupButton {
        height: 3;
        padding: 0 1;
        color: $bg;
        text-style: bold;
        background: $accent;
        border: inner $accent;  /* half a line above and below */

        & > .button--icon { width: 2; }
        & > .button--text { width: 1fr; }
        & > .button--detail { width: auto; }

        &:hover { background: $accent-hover; border: inner $accent-hover; }
        &:focus { color: $accent; background: transparent; border: solid $accent; }
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("+", classes="button--icon")
        yield Static("New group", classes="button--text")
        yield Static("O", classes="button--detail")

    async def on_click(self) -> None:
        await self.action_press()

    async def action_press(self) -> None:
        await self.run_action("app.feature('new_group', 'New group')")
