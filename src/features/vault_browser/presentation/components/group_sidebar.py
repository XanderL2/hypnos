from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Label, Static

from features.entries import Entry
from features.groups import Group

from .tall_list import TallList, TallRow


class SidebarRow(TallRow):
    """One row of the sidebar: a title and how many entries it has."""

    HAS_BAR = True

    def __init__(self, title: str, entries: list[Entry]) -> None:
        super().__init__()
        self.title = title
        self.entries = entries

    def cells(self) -> list[Widget]:
        return [
            Label(self.title, classes="group--name", markup=False),
            Label(str(len(self.entries)), classes="group--count"),
        ]


class GroupRow(SidebarRow):
    """Row of a `Group`. If it has groups inside, an arrow says if they are visible."""

    def __init__(self, group: Group, depth: int = 0) -> None:
        super().__init__(group.name, group.entries)
        self.group = group
        self.depth = depth
        self.is_open = False

    def cells(self) -> list[Widget]:
        return [Label(self._prefix(), classes="group--prefix"), *super().cells()]

    def set_open(self, is_open: bool) -> None:
        self.is_open = is_open
        self.query_one(".group--prefix", Label).update(self._prefix())

    def _prefix(self) -> str:
        branch = "  " * self.depth + "└ " if self.depth else ""
        if not self.group.sub_groups:
            return branch
        return branch + ("▼ " if self.is_open else "▶ ")


class GroupTree(TallList):
    """List of groups. The groups inside another one appear below it when you open it."""

    BINDINGS = [
        Binding("l", "open_group", "Open", show=False),
        Binding("h", "close_group", "Close", show=False),
        Binding("r", "app.feature('rename_group', 'Rename group')", "Rename", show=False),
    ]

    async def action_open_group(self) -> None:
        row = self.highlighted_child
        if not isinstance(row, GroupRow) or row.is_open or not row.group.sub_groups:
            return

        row.set_open(True)
        sub_rows = [GroupRow(group, row.depth + 1) for group in row.group.sub_groups]
        await self.mount(*sub_rows, after=row)
        self._paint_edges()

    async def action_close_group(self) -> None:
        row = self.highlighted_child
        if not isinstance(row, GroupRow) or not row.is_open:
            return

        row.set_open(False)
        await self.remove_children(self._rows_inside(row))
        self._paint_edges()

    def _rows_inside(self, row: GroupRow) -> list[GroupRow]:
        """The rows below a group that belong to it: the ones with more depth."""
        rows = []
        for other in list(self.query(SidebarRow))[self.children.index(row) + 1:]:
            if not isinstance(other, GroupRow) or other.depth <= row.depth:
                break
            rows.append(other)
        return rows


class NewGroupButton(Horizontal):
    """Dashed box at the bottom of the sidebar. It does the same as the `O` key."""

    DEFAULT_CSS = """
    NewGroupButton {
        height: 3;
        padding: 0 1;
        border: dashed $line-border;
        color: $fg-muted;

        &:hover { color: $fg; background: $bg-surface; }

        & > #new-group-text { width: 1fr; }
        & > #new-group-key { width: auto; color: $fg-dim; }
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("[b $accent]+[/] New group", id="new-group-text")
        yield Static("O", id="new-group-key")

    async def on_click(self) -> None:
        await self.run_action("app.feature('new_group', 'New group')")


class GroupSidebar(Vertical):
    """Column on the left: all the entries, the groups of the vault and the group shortcuts."""

    DEFAULT_CSS = """
    GroupSidebar {
        width: 23;
        height: 100%;
    }

    GroupSidebar #groups {
        height: 1fr;
    }

    GroupSidebar SidebarRow {
        color: $fg-secondary;

        & > .row--line { border-left: outer transparent; }
        &.-highlight > .row--line { border-left: outer $accent; }
        &.-highlight .group--name { text-style: bold; }
    }

    GroupSidebar .group--prefix {
        width: auto;
        color: $fg-dim;
    }

    GroupSidebar .group--name {
        width: 1fr;
        height: 1;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    GroupSidebar .group--count {
        color: $fg-muted;
        margin-left: 1;
    }

    GroupSidebar #group-keys {
        height: auto;
        padding: 0 1;
        color: $fg-muted;
    }
    """

    def __init__(self, groups: list[Group], all_entries: list[Entry], **kwargs) -> None:
        super().__init__(**kwargs)
        self._groups = groups
        self._all_entries = all_entries

    @property
    def selected_group(self) -> Group | None:
        """The chosen group, or None if the chosen row is "All"."""
        row = self.query_one(GroupTree).highlighted_child
        return row.group if isinstance(row, GroupRow) else None

    def compose(self) -> ComposeResult:
        rows = [
            SidebarRow("All", self._all_entries),
            *(GroupRow(group) for group in self._groups),
        ]
        first_group = min(1, len(rows) - 1)
        yield GroupTree(*rows, initial_index=first_group, id="groups")
        yield NewGroupButton()
        yield Static(
            "[b $accent]r[/] rename · [b $accent]dd[/] delete group", id="group-keys"
        )

    async def on_mount(self) -> None:
        await self.query_one(GroupTree).action_open_group()
