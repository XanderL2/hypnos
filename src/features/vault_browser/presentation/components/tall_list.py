from textual.app import ComposeResult, RenderResult
from textual.containers import Horizontal
from textual.content import Content
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import ListItem

from shared.components import ItemList

ABOVE = "▄"
BELOW = "▀"
CORNERS = {ABOVE: "▖", BELOW: "▘"}


class _Edge(Widget):
    """Empty line between two rows. It paints the half that touches the selected row."""

    half: reactive[str] = reactive("")

    def __init__(self, has_bar: bool, **kwargs) -> None:
        super().__init__(**kwargs)
        self._has_bar = has_bar

    def render(self) -> RenderResult:
        if not self.half:
            return ""
        if self._has_bar and not self.has_class("-focus"):
            return Content.assemble(
                (CORNERS[self.half], "$accent"), self.half * (self.size.width - 1)
            )
        return self.half * self.size.width


class TallRow(ListItem):
    """One line of text with an empty line around it. Subclasses say what goes in the line."""

    HAS_BAR = False
    """Thin accent bar on the left while the row is selected but the list doesn't have the focus."""

    def cells(self) -> list[Widget]:
        raise NotImplementedError

    def compose(self) -> ComposeResult:
        yield _Edge(self.HAS_BAR, classes="-top")
        yield Horizontal(*self.cells(), classes="row--line")
        yield _Edge(self.HAS_BAR, classes="-bottom")


class TallList(ItemList):
    """List where the selected row is 2 lines tall: the text plus half a line above and below.

    The half above is painted on the empty line of the previous row.
    """

    SCOPED_CSS = False

    DEFAULT_CSS = """
    TallList {
        scrollbar-size-vertical: 1;
    }

    TallList > TallRow {
        height: auto;
        margin: 0;
        padding: 0;
        border-left: none;

        &.-hovered, &.-highlight { background: transparent; }

        & > .row--line { height: 1; padding: 0 1; }
        & > _Edge { height: 1; color: $bg-selected; }
        & > _Edge.-top { display: none; }
        &:first-child > _Edge.-top { display: block; }

        &.-hovered > .row--line { background: $bg-surface; }
        &.-highlight > .row--line { background: $bg-selected; }
    }

    TallList:focus > TallRow.-highlight { background: transparent; }
    TallList:focus > TallRow > _Edge { color: $accent; }
    TallList:focus > TallRow.-highlight > .row--line { background: $accent; }
    TallList:focus > TallRow.-highlight > .row--line Label { color: $bg; }

    .-inside TallList:focus > TallRow.-highlight { border-left: none; background: transparent; }
    """

    def on_mount(self) -> None:
        self._paint_edges()

    def watch_index(self, old_index: int | None, new_index: int | None) -> None:
        super().watch_index(old_index, new_index)
        self._paint_edges()

    def watch_has_focus(self, has_focus: bool) -> None:
        super().watch_has_focus(has_focus)
        self._paint_edges()

    def _paint_edges(self) -> None:
        """Paint the half line above and the half line below the selected row."""
        for position, row in enumerate(self.query(TallRow)):
            is_selected = position == self.index
            is_previous = self.index is not None and position == self.index - 1

            top = row.query_one("_Edge.-top", _Edge)
            bottom = row.query_one("_Edge.-bottom", _Edge)
            top.half = ABOVE if is_selected else ""
            bottom.half = BELOW if is_selected else ABOVE if is_previous else ""
            top.set_class(self.has_focus, "-focus")
            bottom.set_class(self.has_focus, "-focus")
