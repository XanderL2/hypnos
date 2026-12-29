from typing import ClassVar

from textual.binding import Binding, BindingType
from textual.content import Content
from textual.widgets import ListItem, ListView, Static


class ListRow(ListItem):
    """One row of an `ItemList`: a bold title and a gray detail line below."""

    def __init__(self, title: str, detail: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self.title = title
        self.detail = detail

    def compose(self):
        text = Content.styled(self.title, "bold")
        if self.detail:
            text = Content.assemble(text, "\n", (self.detail, "$fg-muted"))
        yield Static(text)


class ItemList(ListView):
    """List you can move through with j/k (or the arrows) and pick with enter."""

    # With `priority`, fast keys run in order: `jdd` moves first, and then deletes
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "select_cursor", "Select", key_display="enter"),
        Binding("j", "cursor_down", "Move row", key_display="j k", priority=True),
        Binding("k", "cursor_up", "Move row", show=False, priority=True),
        Binding("down", "cursor_down", "Move row", show=False, priority=True),
        Binding("up", "cursor_up", "Move row", show=False, priority=True),
    ]

    SCOPED_CSS = False

    DEFAULT_CSS = """
    ItemList {
        height: auto;
        background: transparent;

        & > ListItem {
            padding: 0 1;
            margin-bottom: 1;
            border-left: outer transparent;
            background: transparent;

            &.-hovered {
                background: $bg-surface;
            }

            &.-highlight {
                color: $fg;
                background: $bg-selected;
                text-style: none;
            }
        }

        &:focus {
            background-tint: transparent;

            & > ListItem.-highlight {
                color: $fg;
                background: $bg-selected;
                text-style: none;
            }
        }
    }

    .-inside ItemList:focus > ListItem.-highlight {
        border-left: outer $accent;
    }
    """
