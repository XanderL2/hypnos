from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Label

from features.entries import Entry
from features.groups import Group

from .tall_list import TallList, TallRow


class GroupRow(TallRow):
    """One group: its name and how many entries it has."""

    HAS_BAR = True

    def __init__(self, group_name: str, entries: list[Entry], depth: int = 0) -> None:
        super().__init__()
        self.group_name = group_name
        self.entries = entries
        self._depth = depth

    def cells(self) -> list[Widget]:
        return [
            Label("  " * self._depth + self.group_name, classes="group--name", markup=False),
            Label(str(len(self.entries)), classes="group--count"),
        ]


class GroupSidebar(Vertical):
    """List on the left: all the entries, the favorites and the groups of the vault."""

    DEFAULT_CSS = """
    GroupSidebar {
        width: 23;
        height: 100%;
    }

    GroupSidebar #groups {
        height: 100%;
    }

    GroupSidebar GroupRow {
        color: $fg-secondary;

        & > .row--line { border-left: outer transparent; }
        &.-highlight > .row--line { border-left: outer $accent; }
        &.-highlight .group--name { text-style: bold; }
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
    """

    def __init__(self, groups: list[Group], all_entries: list[Entry], favorites: list[Entry], **kwargs) -> None:
        super().__init__(**kwargs)
        self._groups = groups
        self._all_entries = all_entries
        self._favorites = favorites

    def compose(self) -> ComposeResult:
        rows = [
            GroupRow("All", self._all_entries),
            GroupRow("Favorites", self._favorites),
            *self._group_rows(self._groups),
        ]
        first_group = min(2, len(rows) - 1)
        yield TallList(*rows, initial_index=first_group, id="groups")

    def _group_rows(self, groups: list[Group], depth: int = 0) -> list[GroupRow]:
        """One row per group, with the groups inside it below and indented."""
        rows = []
        for group in groups:
            rows.append(GroupRow(group.name, group.entries, depth))
            rows.extend(self._group_rows(group.sub_groups, depth + 1))
        return rows
