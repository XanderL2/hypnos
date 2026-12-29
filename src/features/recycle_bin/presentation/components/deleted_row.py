from textual.widget import Widget
from textual.widgets import Label

from features.groups import Group
from shared.components import TallRow
from shared.utils import time_ago

from ...domain.recycle_bin_entities import DeletedItem


def title_of(item: DeletedItem) -> str:
    if isinstance(item.content, Group):
        return item.content.name or "(no name)"
    return item.content.title or "(no title)"


def summary_of(item: DeletedItem) -> str:
    """For a group, how many entries it has: "group · 21 entries". For an entry, its username."""
    if isinstance(item.content, Group):
        count = len(item.content.all_entries())
        return f"group · {count} {'entry' if count == 1 else 'entries'}"
    return item.content.username


class DeletedRow(TallRow):
    """Dumb component, one deleted group or entry: its title, a summary and when it was deleted."""

    def __init__(self, item: DeletedItem) -> None:
        super().__init__()
        self.item = item

    def cells(self) -> list[Widget]:
        icon = "▸" if isinstance(self.item.content, Group) else "●"
        return [
            Label(icon, classes="deleted--icon"),
            Label(title_of(self.item), classes="deleted--title", markup=False),
            Label(summary_of(self.item), classes="deleted--summary", markup=False),
            Label(time_ago(self.item.deleted_at), classes="deleted--date"),
        ]
