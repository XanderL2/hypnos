from collections.abc import Callable
from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.content import Content
from textual.theme import Theme
from textual.widgets import Static


class ThemeCard(Vertical, can_focus=True):
    """Dumb component: a small drawing with the colors of a theme, and its name below."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("enter", "choose", "Choose", key_display="enter")
    ]

    DEFAULT_CSS = """
    ThemeCard {
        height: auto;
        padding: 0 1;
        border: solid $line-border;
        color: $fg-secondary;

        & > .theme--drawing { height: 6; padding: 0 1; }
        & > .theme--name { height: 1; text-wrap: nowrap; text-overflow: ellipsis; }
        &:hover { background: $bg-surface; }
        &.-chosen { color: $fg; text-style: bold; }
        &:focus { color: $accent; border: solid $accent; }
    }
    """

    def __init__(self, theme: Theme, label: str, when_chosen: Callable[[], None]):
        super().__init__()
        self.theme_name = theme.name
        self._colors = theme.variables
        self._label = label
        self._when_chosen = when_chosen

    def compose(self) -> ComposeResult:
        drawing = Static(self._drawing(), classes="theme--drawing")
        # Its own colors, not the ones of the theme that the app has now
        drawing.styles.background = self._colors["bg"]
        drawing.styles.border = ("solid", self._colors["line-border"])
        yield drawing
        yield Static(classes="theme--name")

    def _drawing(self) -> Content:
        lines = [("accent", 8), ("fg-faint", 12), ("fg-faint", 10), ("warning", 6)]
        return Content("\n").join(
            Content.styled("━" * width, self._colors[color]) for color, width in lines
        )

    def show_chosen(self, is_chosen: bool) -> None:
        self.set_class(is_chosen, "-chosen")
        dot = "◉" if is_chosen else "○"
        self.query_one(".theme--name", Static).update(f"{dot} {self._label}")

    def on_click(self) -> None:
        self.action_choose()

    def action_choose(self) -> None:
        self._when_chosen()
