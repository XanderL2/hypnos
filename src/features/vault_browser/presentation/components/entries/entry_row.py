from textual.widget import Widget
from textual.widgets import Label

from features.entries import Entry
from shared.components import TallRow
from shared.utils import password_strength, printable

STRENGTH_CLASSES = ["-empty", "-weak", "-weak", "-fair", "-strong", "-strong"]


class EntryRow(TallRow):
    """Dumb component, one entry: a dot with the color of its password strength, the title and the username.

    The loose ones, that are not in any group, have a "no group" tag.
    """

    def __init__(self, entry: Entry, is_loose: bool = False) -> None:
        super().__init__()
        self.entry = entry
        self.is_loose = is_loose

    def cells(self) -> list[Widget]:
        strength_class = STRENGTH_CLASSES[password_strength(self.entry.password)]
        cells = [
            Label("●", classes=f"entry--dot {strength_class}"),
            Label(
                printable(self.entry.title) or "(no title)",
                classes="entry--title",
                markup=False,
            ),
            Label(
                printable(self.entry.username), classes="entry--username", markup=False
            ),
        ]
        if self.is_loose:
            cells.append(Label("no group", classes="entry--no-group"))
        return cells
