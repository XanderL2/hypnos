from typing import ClassVar

from textual.binding import Binding, BindingType
from textual.widgets import Select
from textual.widgets._select import SelectOverlay


class Dropdown(Select):
    """Dropdown list that looks like `TextInput`. When open, j/k and gg/G move through the options."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("j", "option_down", show=False),
        Binding("k", "option_up", show=False),
        Binding("g", "first_option", show=False),
        Binding("G", "last_option", show=False),
    ]

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("type_to_search", False)
        super().__init__(*args, **kwargs)

    def action_option_down(self) -> None:
        if self.expanded:
            self.query_one(SelectOverlay).action_cursor_down()

    def action_option_up(self) -> None:
        if self.expanded:
            self.query_one(SelectOverlay).action_cursor_up()

    def action_first_option(self) -> None:
        if self.expanded:
            self.query_one(SelectOverlay).action_first()

    def action_last_option(self) -> None:
        if self.expanded:
            self.query_one(SelectOverlay).action_last()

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
