from textual.app import ComposeResult, RenderResult
from textual.containers import Horizontal
from textual.content import Content
from textual.reactive import reactive
from textual.widget import AwaitMount, Widget
from textual.widgets import ListItem

from .item_list import ItemList

ROW_HEIGHT = 2
DEFAULT_PAGE = 40
"""Lines to fill while the list doesn't know its height yet."""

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
    """One line of text with an empty line around it. Subclasses say what goes in the line.

    It is empty until `fill` is called: in a long list most of the rows are never seen.
    """

    HAS_BAR = False
    """Thin accent bar on the left while the row is selected but the list doesn't have the focus."""

    def __init__(self) -> None:
        super().__init__()
        self._edges: list[_Edge] = []
        self._is_filled = False
        self._is_composed = False

    def cells(self) -> list[Widget]:
        raise NotImplementedError

    def compose(self) -> ComposeResult:
        self._is_composed = True
        if self._is_filled:
            yield from self._parts()

    def fill(self) -> None:
        """Create what is inside, if it was not done before."""
        if self._is_filled:
            return
        self._is_filled = True
        if self._is_composed:
            self.mount(*self._parts())

    def _parts(self) -> list[Widget]:
        line = Horizontal(*self.cells(), classes="row--line")
        top = _Edge(self.HAS_BAR, classes="-top")
        bottom = _Edge(self.HAS_BAR, classes="-bottom")
        self._edges = [top, bottom]
        return [top, line, bottom]

    def paint_edges(self, top: str, bottom: str, has_focus: bool) -> None:
        for edge, half in zip(self._edges, (top, bottom)):  # none if it is not filled
            edge.half = half
            edge.set_class(has_focus, "-focus")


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
        height: 2;
        margin: 0;
        padding: 0;
        border-left: none;

        &.-hovered, &.-highlight { background: transparent; }

        & > .row--line { height: 1; padding: 0 1; }
        & > _Edge { height: 1; color: $bg-selected; }
        & > _Edge.-top { display: none; }
        /* Not `:first-child`: Textual would calculate the styles of each row alone */
        &.-first { height: 3; }
        &.-first > _Edge.-top { display: block; }

        &.-hovered > .row--line { background: $bg-surface; }
        &.-highlight > .row--line { background: $bg-selected; }
    }

    TallList:focus > TallRow.-highlight { background: transparent; }
    TallList:focus > TallRow > _Edge { color: $accent; }
    TallList:focus > TallRow.-highlight > .row--line { background: $accent; }
    TallList:focus > TallRow.-highlight > .row--line Label { color: $bg; }

    .-inside TallList:focus > TallRow.-highlight { border-left: none; background: transparent; }
    """

    def __init__(self, *children: ListItem, **kwargs) -> None:
        super().__init__(*children, **kwargs)
        self._painted_rows: list[TallRow] = []
        self._first_row: Widget | None = None

    def on_mount(self) -> None:
        self.watch(self, "virtual_size", self._fill_visible_rows, init=False)
        self._fill_visible_rows()
        self._paint_edges()

    def on_resize(self) -> None:
        self._fill_visible_rows()

    def watch_scroll_y(self, old_value: float, new_value: float) -> None:
        super().watch_scroll_y(old_value, new_value)
        self._fill_visible_rows()

    def mount(self, *widgets: Widget, **kwargs) -> AwaitMount:
        """All the ways to add rows end here."""
        await_mount = super().mount(*widgets, **kwargs)
        self._fill_visible_rows()
        return await_mount

    async def replace_rows(self, start: int, stop: int, rows: list[TallRow]) -> None:
        """Change only the rows from `start` to `stop` (not included). No row is selected after it."""
        self.index = None
        await self.remove_children(list(self.children[start:stop]))
        if rows and self.is_attached:  # not if the app is closing
            before = start if start < len(self.children) else None
            await self.mount(*rows, before=before)

    def watch_index(self, old_index: int | None, new_index: int | None) -> None:
        super().watch_index(old_index, new_index)
        self._fill_visible_rows()
        self._paint_edges()

    def watch_has_focus(self, has_focus: bool) -> None:
        super().watch_has_focus(has_focus)
        self._paint_edges()

    def _fill_visible_rows(self) -> None:
        """Also the ones of the page before and the page after, to not see them empty."""
        self._mark_first_row()
        page = (self.size.height or DEFAULT_PAGE) // ROW_HEIGHT + 1
        first = int(self.scroll_y) // ROW_HEIGHT
        rows = list(self.children[max(first - page, 0) : first + 2 * page])
        if self.highlighted_child is not None:
            rows.append(self.highlighted_child)
        for row in rows:
            if isinstance(row, TallRow):
                row.fill()

    def _mark_first_row(self) -> None:
        first_row = self.children[0] if self.children else None
        if first_row is self._first_row:
            return
        if self._first_row is not None:
            self._first_row.remove_class("-first")
        if first_row is not None:
            first_row.add_class("-first")
        self._first_row = first_row

    def _paint_edges(self) -> None:
        """Paint the half line above and the half line below the selected row."""
        for row in self._painted_rows:
            row.paint_edges("", "", self.has_focus)
        self._painted_rows = []

        selected = self.highlighted_child
        if self.index is None or not isinstance(selected, TallRow):
            return
        selected.paint_edges(ABOVE, BELOW, self.has_focus)
        self._painted_rows.append(selected)

        previous = self.children[self.index - 1] if self.index > 0 else None
        if isinstance(previous, TallRow):
            previous.paint_edges("", ABOVE, self.has_focus)
            self._painted_rows.append(previous)
