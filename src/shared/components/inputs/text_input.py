from typing import ClassVar

from textual import events
from textual.binding import Binding, BindingType
from textual.widgets import Input

from ..own_keys import run_own_key


class TextInput(Input):
    """Text box: dark background, thin border, accent border when focused.

    In an app with vim-style keys, you can only type after pressing enter on it.
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "submit", "Confirm", key_display="enter")
    ]

    SCOPED_CSS = False

    DEFAULT_CSS = """
    TextInput {
        background: $bg-deepest;
        border: solid $line-border;
        padding: 0 1;

        &:focus {
            border: solid $accent;
            background-tint: transparent;
        }
        &.-invalid {
            border: solid $error;
        }
        & > .input--cursor {
            background: transparent;
            color: $fg;
            text-style: none;
        }
    }

    .-inside TextInput > .input--cursor {
        background: $input-cursor-background;
        color: $input-cursor-foreground;
        text-style: $input-cursor-text-style;
    }
    """

    def _can_type(self) -> bool:
        is_editing = getattr(self.app, "is_editing", None)
        return is_editing is None or is_editing()

    def check_consume_key(self, key: str, character: str | None) -> bool:
        if key == "slash":
            character = "/"
        return self._can_type() and super().check_consume_key(key, character)

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action.startswith(("delete_", "cut", "paste")) and not self._can_type():
            return False
        if action in ("copy", "cut") and self.password:  # nobody would remove it later
            return False
        return super().check_action(action, parameters)

    def on_paste(self, event: events.Paste) -> None:
        if len(event.text.splitlines()) > 1:
            self.notify("Only the first line was pasted.", severity="warning")

    async def _on_key(self, event: events.Key) -> None:
        if event.is_printable and not self._can_type():
            event.prevent_default()
            return
        if not await run_own_key(self, event):
            await super()._on_key(event)
