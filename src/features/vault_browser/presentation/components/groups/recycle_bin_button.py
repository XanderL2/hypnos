from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.widgets import Static


class RecycleBinButton(Horizontal, can_focus=True):
    """Dumb component: dashed box that opens the recycle bin, with how many entries it has.

    It has the `-open` class while the list shows the recycle bin.
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "open", "Open", key_display="enter")
    ]

    DEFAULT_CSS = """
    RecycleBinButton {
        height: 3;
        padding: 0 1;
        color: $fg-secondary;
        border: dashed $line-border;

        & > .button--icon { width: 2; color: $accent; }
        & > .button--text { width: 1fr; }
        & > .button--detail { width: auto; color: $fg-muted; }

        &:hover { background: $bg-surface; }
        &.-open {
            color: $fg;
            text-style: bold;
            background: $bg-selected;
            border: dashed $accent-dark;
        }
        &:focus {
            color: $accent;
            text-style: bold;
            background: transparent;
            border: solid $accent;
        }
    }
    """

    def __init__(self, count: int) -> None:
        super().__init__()
        self._count = count

    def compose(self) -> ComposeResult:
        yield Static("⌫", classes="button--icon")
        yield Static("Recycle bin", classes="button--text")
        yield Static(str(self._count), id="recycle-bin-count", classes="button--detail")

    def show_count(self, count: int) -> None:
        self.query_one("#recycle-bin-count", Static).update(str(count))

    async def on_click(self) -> None:
        await self.action_open()

    async def action_open(self) -> None:
        await self.run_action("app.feature('open_recycle_bin', 'Recycle bin')")
