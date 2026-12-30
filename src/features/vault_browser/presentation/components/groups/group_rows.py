from textual.widget import Widget
from textual.widgets import Label

from features.entries import Entry
from features.groups import Group
from shared.components import TallRow


class SidebarRow(TallRow):
    """One row of the sidebar: a title and how many entries it has. "All" is one of these."""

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

    def __init__(self, group: Group, depth: int = 0, is_open: bool = False) -> None:
        super().__init__(group.name, group.entries)
        self.group = group
        self.depth = depth
        self.is_open = is_open
        self._arrow = Label(self._prefix(), classes="group--prefix")

    def cells(self) -> list[Widget]:
        return [self._arrow, *super().cells()]

    def set_open(self, is_open: bool) -> None:
        self.is_open = is_open
        self._arrow.update(self._prefix())

    def _prefix(self) -> str:
        branch = "  " * self.depth + "└ " if self.depth else ""
        if not self.group.sub_groups:
            return branch
        return branch + ("▾ " if self.is_open else "▸ ")
