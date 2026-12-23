from pathlib import Path

from textual import getters
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Input, ListView

from core.base_app.base_app import BaseApp
from features.entries import Entry
from features.groups import Group
from features.groups.presentation.create_group_screen import CreateGroupScreen
from shared.components import AppFooter, ItemList, TextInput

from .components.entry_details import EntryDetails
from .components.entry_list import EntryList, EntryRow
from .components.group_sidebar import GroupSidebar, SidebarRow
from .components.top_bar import TopBar


class VaultBrowserScreen(Screen):
    """Main screen of an open vault: groups, entries and the details of one entry."""

    AUTO_FOCUS = ""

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

    ENTRY_HINTS = (
        ("esc", "Leave"),
        ("j k", "Move row"),
        ("y", "Password"),
        ("Y", "User"),
        ("o", "New"),
        ("i", "Edit"),
        ("dd", "Delete"),
        ("?", "Help"),
    )

    GROUP_HINTS = (
        ("esc", "Leave"),
        ("j k", "Move row"),
        ("h l", "Close / open"),
        ("O", "New"),
        ("r", "Rename"),
        ("dd", "Delete"),
        ("?", "Help"),
    )

    app = getters.app(BaseApp)

    def compose(self) -> ComposeResult:
        self._load_vault()

        with Vertical(id="content"):
            yield TopBar(app_name="MyApp", file_name=Path(self._vault.path).name)

            with Horizontal(id="columns"):
                yield GroupSidebar(self._vault.root.sub_groups, self._all_entries)
                yield EntryList()
                yield EntryDetails(classes="-empty")

        yield AppFooter(hints=self.ENTRY_HINTS)

    def on_mount(self) -> None:
        self._go_to_entries()
        self.watch(self.app, "vault_session", self._on_session_changed, init=False)

    async def _on_session_changed(self) -> None:
        self._load_vault()
        await self.query_one(GroupSidebar).show(self._vault.root.sub_groups, self._all_entries)

    def _load_vault(self) -> None:
        """Take the vault from the open session."""
        session = self.app.vault_session
        if session is None:
            return

        self._vault = session.opened_vault
        self._all_entries = self._entries_inside(self._vault.root)

    def on_descendant_focus(self) -> None:
        in_groups = self.query_one("#groups").has_focus
        self.query_one(AppFooter).hints = self.GROUP_HINTS if in_groups else self.ENTRY_HINTS

    # ── Groups and entries ─────────────────────────────────────────────

    async def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if isinstance(event.item, SidebarRow):
            with self.prevent(Input.Changed):
                self.search_input().value = ""
            await self.query_one(EntryList).show(event.item.title, event.item.entries)
        elif event.list_view.id == "entries":
            entry = event.item.entry if isinstance(event.item, EntryRow) else None
            self.query_one(EntryDetails).show(entry)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, SidebarRow):
            self._go_to_entries()

    def _go_to_entries(self) -> None:
        self.app.start_editing(self.query_one("#entries", ItemList))  # pyright: ignore[reportAttributeAccessIssue]

    # ── Search ─────────────────────────────────────────────────────────

    def search_input(self) -> TextInput:
        """The box that the `/` key opens."""
        return self.query_one("#search", TextInput)

    async def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "search":
            return

        text = event.value.strip().lower()
        if text:
            await self.query_one(EntryList).show("Results", self._find_entries(text))
        else:
            row = self.query_one("#groups", ItemList).highlighted_child
            if isinstance(row, SidebarRow):
                await self.query_one(EntryList).show(row.title, row.entries)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "search":
            return

        event.stop()
        self.app.action_leave_item()  # pyright: ignore[reportAttributeAccessIssue]
        self._go_to_entries()

    def _find_entries(self, text: str) -> list[Entry]:
        """Entries of the whole vault with the text in the title, the username or the URL."""
        return [
            entry
            for entry in self._all_entries
            if text in f"{entry.title}\n{entry.username}\n{entry.url}".lower()
        ]

    def _entries_inside(self, group: Group) -> list[Entry]:
        """Entries of a group and of all the groups inside it."""
        entries = list(group.entries)
        for sub_group in group.sub_groups:
            entries.extend(self._entries_inside(sub_group))
        return entries

    # ── Shortcuts ──────────────────────────────────────────────────────

    def action_toggle_visibility(self) -> None:
        self.query_one(EntryDetails).toggle_password_visibility()

    def action_new_group(self) -> None:
        selected_group = self.query_one(GroupSidebar).selected_group
        self.app.push_screen(CreateGroupScreen(self._vault.root, selected_group))

    def action_lock(self) -> None:
        self.app.pop_screen()
