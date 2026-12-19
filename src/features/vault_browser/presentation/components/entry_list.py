from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Label

from features.entries import Entry
from shared.components import Panel
from shared.utils import password_strength

from .tall_list import TallList, TallRow

STRENGTH_CLASSES = ["-empty", "-weak", "-weak", "-fair", "-strong", "-strong"]


class EntryRow(TallRow):
    """One entry: a dot with the color of its password strength, the title and the username."""

    def __init__(self, entry: Entry) -> None:
        super().__init__()
        self.entry = entry

    def cells(self) -> list[Widget]:
        strength_class = STRENGTH_CLASSES[password_strength(self.entry.password)]
        return [
            Label("●", classes=f"entry--dot {strength_class}"),
            Label(self.entry.title or "(no title)", classes="entry--title", markup=False),
            Label(self.entry.username, classes="entry--username", markup=False),
        ]


class EntryList(Vertical):
    """Box in the middle with the entries of the chosen group."""

    DEFAULT_CSS = """
    EntryList {
        width: 1fr;
        height: 100%;
    }

    EntryList > Panel {
        height: 100%;
    }

    EntryList > Panel > .panel--body {
        height: 100%;
        padding: 0;
    }

    EntryList #entries {
        height: 1fr;
    }

    EntryList TallList > EntryRow > .row--line {
        padding: 0 1 0 2;
    }

    EntryList .entry--dot {
        width: 2;
        color: $fg-faint;

        &.-weak { color: $strength-weak; }
        &.-fair { color: $strength-fair; }
        &.-strong { color: $strength-strong; }
    }

    EntryList .entry--title {
        width: 20;
        height: 1;
        margin-right: 1;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    EntryList .entry--username {
        width: 1fr;
        height: 1;
        color: $fg-muted;
        text-wrap: nowrap;
        text-overflow: ellipsis;
    }

    EntryList EntryRow.-highlight .entry--title {
        text-style: bold;
    }

    EntryList #no-entries {
        display: none;
        width: 100%;
        margin-top: 1;
        content-align: center middle;
        color: $fg-muted;
    }

    EntryList.-empty #entries {
        height: 0;
    }

    EntryList.-empty #no-entries {
        display: block;
    }
    """

    def compose(self) -> ComposeResult:
        with Panel():
            yield TallList(id="entries")
            yield Label("No entries here.", id="no-entries")

    async def show(self, title: str, entries: list[Entry]) -> None:
        self.query_one(Panel).set_title(title)
        self.set_class(not entries, "-empty")

        item_list = self.query_one("#entries", TallList)
        await item_list.clear()
        await item_list.extend(EntryRow(entry) for entry in entries)
        if entries:
            item_list.index = 0
