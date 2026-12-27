from textual.widget import Widget
from textual.widgets import Label

from features.entries import Entry
from shared.utils import password_strength

from ..tall_list import TallRow

STRENGTH_CLASSES = ["-empty", "-weak", "-weak", "-fair", "-strong", "-strong"]


class EntryRow(TallRow):
    """Dumb component, one entry: a dot with the color of its password strength, the title and the username."""

    def __init__(self, entry: Entry) -> None:
        super().__init__()
        self.entry = entry

    def cells(self) -> list[Widget]:
        strength_class = STRENGTH_CLASSES[password_strength(self.entry.password)]
        return [
            Label("●", classes=f"entry--dot {strength_class}"),
            Label(
                self.entry.title or "(no title)", classes="entry--title", markup=False
            ),
            Label(self.entry.username, classes="entry--username", markup=False),
        ]
