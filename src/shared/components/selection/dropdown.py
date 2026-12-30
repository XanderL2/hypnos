from typing import ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.widgets import Select
from textual.widgets._select import SelectCurrent, SelectOverlay

from ..own_keys import run_own_key


class DropdownOptions(SelectOverlay):
    """The list of a `Dropdown`. It runs its keys at once, so fast ones are in order."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("j", "cursor_down", show=False),
        Binding("k", "cursor_up", show=False),
        Binding("g", "first", show=False),
        Binding("G", "last", show=False),
    ]

    async def on_key(self, event: events.Key) -> None:
        await run_own_key(self, event)


class Dropdown(Select):
    """Dropdown list that looks like `TextInput`. When open, j/k and gg/G move through the options."""

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("type_to_search", False)
        super().__init__(*args, **kwargs)

    def compose(self) -> ComposeResult:
        """Like in `Select`, but with our list of options."""
        yield SelectCurrent(self.prompt)
        yield DropdownOptions(type_to_search=self._type_to_search)

    DEFAULT_CSS = """
    Dropdown {
        background: transparent;

        & > SelectCurrent {
            background: $bg-deepest;
            border: solid $line-border;
            padding: 0 1;

            & > #label {
                text-wrap: nowrap;
                text-overflow: ellipsis;
            }
            & .arrow {
                color: $fg-muted;
            }
        }
        &:focus > SelectCurrent {
            border: solid $accent;
            background-tint: transparent;
        }
        & > SelectOverlay {
            background: $bg-modal;
            border: solid $accent;
        }
    }
    """
