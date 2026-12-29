from textual.widget import Widget
from textual.widgets import Collapsible


class Section(Collapsible):
    """Part of a form that starts closed, for the options most people don't need."""

    DEFAULT_CSS = """
    Section {
        background: transparent;
        border: none;
        padding: 0;
        margin: 0 0 1 0;

        & > CollapsibleTitle {
            padding: 0;
            color: $fg-secondary;
            background: transparent;

            &:hover {
                background: transparent;
                color: $fg;
            }
            &:focus {
                background: transparent;
                color: $accent;
                text-style: underline;
            }
        }
        & > Contents {
            margin: 1 0 0 1;
            padding: 0 0 0 2;
            border-left: solid $line-border;
        }
    }
    """

    def __init__(self, *children: Widget, title: str, **kwargs) -> None:
        super().__init__(
            *children,
            title=title,
            collapsed=True,
            collapsed_symbol="▸",
            expanded_symbol="▾",
            **kwargs,
        )
