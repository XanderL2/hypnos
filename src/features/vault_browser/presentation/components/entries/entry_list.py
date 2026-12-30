from textual import getters
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Label

from core.base_app.base_app import BaseApp
from features.entries import Entry
from features.entries.presentation.delete_entry_screen import DeleteEntryScreen
from features.recycle_bin import RecycleBinOperations
from shared.components import Panel, TallList

from .entry_row import EntryRow


class EntryList(Vertical):
    """Smart component, box in the middle: everything you can do with the entries.

    It shows the entries it is given (the ones of a group, or the results of a search).
    The shortcuts call these methods while the focus is on the entries:
    `action_delete` (dd), `action_copy_password` (y) and `action_copy_username` (Y).
    To create (o) and to edit (i) you also need the groups: they are in `VaultBrowserScreen`.
    """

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

    KEY_HINTS = (
        ("esc", "Leave"),
        ("j k", "Move row"),
        ("y", "Password"),
        ("Y", "User"),
        ("o", "New"),
        ("i", "Edit"),
        ("dd", "Delete"),
        ("?", "Help"),
    )
    """Keys that the footer shows while the focus is here."""

    app = getters.app(BaseApp)

    def compose(self) -> ComposeResult:
        with Panel():
            yield TallList(id="entries")
            yield Label("No entries here.", id="no-entries")

    @property
    def selected_entry(self) -> Entry | None:
        row = self.query_one("#entries", TallList).highlighted_child
        return row.entry if isinstance(row, EntryRow) else None

    def enter(self) -> None:
        """Put the focus on the list, ready to move with j/k."""
        self.app.start_editing(self.query_one("#entries", TallList))

    # ── Shortcuts ──────────────────────────────────────────────────────

    def action_copy_password(self) -> None:
        self._copy("password")

    def action_copy_username(self) -> None:
        self._copy("username")

    def _copy(self, field: str) -> None:
        """The text is never in a variable: if the app fails, the error shows them all."""
        entry = self._find_updated_entry()
        if entry is None:
            self.notify("Choose an entry to copy.", severity="warning")
        elif not getattr(entry, field):
            self.notify(f"This entry has no {field}.", severity="warning")
        else:
            self.app.copy_for_a_while(getattr(entry, field))
            self.notify(
                f"{field.capitalize()} copied! It will be removed from the clipboard "
                f"in {self.app.CLIPBOARD_SECONDS} seconds."
            )

    def action_delete(self) -> None:
        entry = self._find_updated_entry()
        if entry is None:
            self.notify("Choose an entry to delete.", severity="warning")
            return

        def on_close(_: object) -> None:
            self.call_later(self.enter)  # or `j` and `dd` would be for the groups

        self.app.push_screen(DeleteEntryScreen(entry), on_close)

    def _find_updated_entry(self) -> Entry | None:
        """The selected entry as it is in the vault, or None if it was deleted.

        Just after a change, the row is still the old one.
        """
        selected, session = self.selected_entry, self.app.vault_session
        if selected is None or session is None:
            return None
        root = session.opened_vault.root
        recycle_bin = RecycleBinOperations.get_recycle_bin(session.kp)
        if recycle_bin is not None:
            root = root.without(recycle_bin)
        return next(
            (entry for entry in root.all_entries() if entry.id == selected.id), None
        )

    # ── What it shows ──────────────────────────────────────────────────

    async def show(
        self, title: str, entries: list[Entry], keep_selected: bool = False
    ) -> None:
        """With `keep_selected` it stays in the same entry, or near it if it is gone."""
        self.query_one(Panel).set_title(title)
        self.set_class(not entries, "-empty")

        item_list = self.query_one("#entries", TallList)
        shown = [row.entry for row in item_list.query_children(EntryRow)]
        if shown == entries:
            return  # keep the selected entry, and don't draw the same again

        old_entry, old_index = self.selected_entry, item_list.index
        same_start = self._count_equal(shown, entries)
        same_end = self._count_equal(
            shown[same_start:][::-1], entries[same_start:][::-1]
        )
        await item_list.replace_rows(
            start=same_start,
            stop=len(shown) - same_end,
            rows=[
                EntryRow(entry)
                for entry in entries[same_start : len(entries) - same_end]
            ],
        )
        if entries:
            index = 0
            if keep_selected and old_entry is not None:
                ids = [entry.id for entry in entries]
                index = (
                    ids.index(old_entry.id)
                    if old_entry.id in ids
                    else min(old_index or 0, len(ids) - 1)
                )
            item_list.index = index

    @staticmethod
    def _count_equal(old: list[Entry], new: list[Entry]) -> int:
        """How many entries are the same at the start of both lists."""
        for count, (old_entry, new_entry) in enumerate(zip(old, new)):
            if old_entry != new_entry:
                return count
        return min(len(old), len(new))
