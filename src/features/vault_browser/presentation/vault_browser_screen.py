from pathlib import Path
from typing import ClassVar
from uuid import UUID

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Input, ListView

from core.base_app.base_app import BaseApp
from core.vault import Vault
from features.entries import Entry
from features.entries.presentation.create_entry_screen import CreateEntryScreen
from features.entries.presentation.edit_entry_screen import EditEntryScreen
from features.recycle_bin.presentation.recycle_bin_view import RecycleBinView
from shared.components import AppFooter, TextInput

from .components.entries.entry_details import EntryDetails
from .components.entries.entry_list import EntryList
from .components.entries.entry_row import EntryRow
from .components.groups.group_rows import GroupRow, SidebarRow
from .components.groups.group_sidebar import GroupSidebar
from .components.top_bar import TopBar


class VaultBrowserScreen(Screen):
    """Main screen of an open vault. Save the session in the app before opening it.

    It only puts the parts together and connects them:

        GroupSidebar  ->  EntryList  ->  EntryDetails
        (smart)           (smart)        (dumb)

    `RecycleBinView` takes the place of the last two while the recycle bin is open.
    What you can do with groups goes in `GroupSidebar`, and with entries in `EntryList`.
    Only the shortcuts that need several parts, or none of them, go here.
    """

    AUTO_FOCUS = ""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+d", "scroll_details(1)", "Scroll the details", show=False),
        Binding("ctrl+u", "scroll_details(-1)", "Scroll the details", show=False),
    ]

    DEFAULT_CSS = """
    VaultBrowserScreen #content {
        padding: 1 2;
    }

    VaultBrowserScreen #columns {
        height: 1fr;
        margin-top: 1;
    }

    VaultBrowserScreen EntryList {
        margin: 0 1;
    }
    """

    app = getters.app(BaseApp)

    _shown_group: UUID | None = None
    """Id of the chosen group. None for "All"."""

    def compose(self) -> ComposeResult:
        with Vertical(id="content"):
            yield TopBar(app_name=self.app.title, file_name=Path(self._vault.path).name)

            with Horizontal(id="columns"):
                yield GroupSidebar()
                yield EntryList()
                yield EntryDetails(classes="-empty")
                yield RecycleBinView()

        yield AppFooter(hints=EntryList.KEY_HINTS)

    def on_mount(self) -> None:
        """Start inside the entries. If there are none, start on the groups in normal mode."""
        self._show_part(recycle_bin=False)
        sidebar = self.query_one(GroupSidebar)
        if sidebar.selected_row and sidebar.selected_row.entries:
            self.query_one(EntryList).enter()
        else:
            sidebar.query_one("#groups").focus()
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)

    def _on_unmount(self) -> None:
        self.app.close_vault_session()

    @property
    def _vault(self) -> Vault:
        return self.app.vault_session.opened_vault  # pyright: ignore[reportOptionalMemberAccess]

    # ── Connections between the parts ──────────────────────────────────

    def on_descendant_focus(self) -> None:
        """The footer shows the keys of the part that has the focus."""
        hints = EntryList.KEY_HINTS
        for part in (GroupSidebar, RecycleBinView):
            if self.query_one(part).has_focus_within:
                hints = part.KEY_HINTS
        self.query_one(AppFooter).hints = hints

    async def _on_session_changed(self) -> None:
        """The sidebar draws the chosen group again, but a search can have no group chosen."""
        if self.app.vault_session is not None and self.search_input().value.strip():
            await self._show_results(keep_selected=True)

    async def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Another group: show its entries. Another entry: show its details."""
        if isinstance(event.item, SidebarRow):
            if event.item is not self.query_one(GroupSidebar).selected_row:
                return  # another row, or the recycle bin, was chosen just after this one
            group = event.item.group.id if isinstance(event.item, GroupRow) else None
            vault_changed = group == self._shown_group
            if vault_changed and self.search_input().value:
                await self._show_results(keep_selected=True)
            else:
                await self._show_group(event.item, keep_selected=vault_changed)
            self._shown_group = group
        elif event.list_view.id == "entries":
            details = self.query_one(EntryDetails)
            if isinstance(event.item, EntryRow):
                details.show(event.item.entry, event.item.is_loose)
            else:
                details.show(None)

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Enter on a group: go to its entries."""
        if isinstance(event.item, SidebarRow):
            if self.search_input().value:  # the list has the results of a search
                await self._show_group(event.item)
            self.query_one(EntryList).enter()

    async def _show_group(self, row: SidebarRow, keep_selected: bool = False) -> None:
        with self.prevent(Input.Changed):
            self.search_input().value = ""
        await self._show_entries(row.title, row.entries, keep_selected)

    async def _show_entries(
        self, title: str, entries: list[Entry], keep_selected: bool = False
    ) -> None:
        self._show_part(recycle_bin=False)
        await self.query_one(EntryList).show(title, entries, keep_selected)

    async def _show_recycle_bin(self) -> None:
        recycle_bin = self.query_one(GroupSidebar).recycle_bin
        self._shown_group = recycle_bin.id if recycle_bin else None
        with self.prevent(Input.Changed):
            self.search_input().value = ""
        self._show_part(recycle_bin=True)
        await self.query_one(RecycleBinView).show_items()

    def _show_part(self, recycle_bin: bool) -> None:
        """Show the recycle bin, or the entries with their details."""
        self.query_one(RecycleBinView).display = recycle_bin
        self.query_one(EntryList).display = not recycle_bin
        self.query_one(EntryDetails).display = not recycle_bin
        self.query_one(EntryDetails).hide_password_and_notes()

    # ── Search ─────────────────────────────────────────────────────────

    def search_input(self) -> TextInput:
        """The box that the `/` key opens."""
        return self.query_one("#search", TextInput)

    async def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "search":
            return

        row = self.query_one(GroupSidebar).selected_row
        if event.value.strip():
            await self._show_results()
        elif row is not None:
            await self._show_entries(row.title, row.entries)
        else:
            await self._show_recycle_bin()

    async def _show_results(self, keep_selected: bool = False) -> None:
        text = self.search_input().value.strip().lower()
        await self._show_entries("Results", self._find_entries(text), keep_selected)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "search":
            return

        event.stop()
        self.app.action_leave_item()
        recycle_bin = self.query_one(RecycleBinView)
        if recycle_bin.display:
            recycle_bin.enter()
        else:
            self.query_one(EntryList).enter()

    def _find_entries(self, text: str) -> list[Entry]:
        """Entries with the text in the title, the username or the URL. Not the deleted ones."""
        return [
            entry
            for entry in self.query_one(GroupSidebar).root_group.all_entries()
            if text in f"{entry.title}\n{entry.username}\n{entry.url}".lower()
        ]

    # ── Shortcuts ──────────────────────────────────────────────────────

    def action_new_entry(self) -> None:
        """`o` works on the whole screen: the entry starts in the chosen group."""
        sidebar = self.query_one(GroupSidebar)
        self.app.push_screen(
            CreateEntryScreen(sidebar.root_group, sidebar.selected_group)
        )

    def action_edit(self) -> None:
        entry_list = self.query_one(EntryList)
        entry = entry_list.find_updated_entry() if entry_list.display else None
        if entry is None:
            self.notify("Choose an entry to edit.", severity="warning")
            return

        root_group = self.query_one(GroupSidebar).root_group
        self.app.push_screen(
            EditEntryScreen(entry, root_group, root_group.group_of(entry))
        )

    def action_new_group(self) -> None:
        """`O` works on the whole screen, not only on the groups."""
        self.query_one(GroupSidebar).action_new_group()

    def action_rename_group(self) -> None:
        """`r` works on the whole screen, not only on the groups."""
        self.query_one(GroupSidebar).action_rename_group()

    async def action_open_recycle_bin(self) -> None:
        self.query_one(GroupSidebar).choose_recycle_bin()
        await self._show_recycle_bin()
        self.query_one(RecycleBinView).enter()

    def action_scroll_details(self, direction: int) -> None:
        """`^d` and `^u` move half a page, like in vim. The details never have the focus."""
        details = self.query_one(EntryDetails)
        half_page = max(1, details.size.height // 2)
        details.scroll_relative(y=direction * half_page, animate=False)

    def action_toggle_password(self) -> None:
        details = self.query_one(EntryDetails)
        if details.display:  # not while the recycle bin is open
            details.toggle_password()

    def action_toggle_notes(self) -> None:
        details = self.query_one(EntryDetails)
        if details.display:
            details.toggle_notes()

    def action_lock(self) -> None:
        self.app.pop_screen()
